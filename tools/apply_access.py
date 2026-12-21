#!/usr/bin/env python3
"""Give the read rights written in access/*.yaml: a pair listed there can read the output dataset of each producer.

    python tools/apply_access.py              # DRY RUN (default, no network): who reads what, from the files
    python tools/apply_access.py --check      # reads BigQuery, says what would change, changes nothing
    python tools/apply_access.py --apply      # makes BigQuery match the files (needs LH_CONFIRM_PROJECT=<project>)
    python tools/apply_access.py --selftest   # offline tests, fake BigQuery

After each merge the workflow .github/workflows/grant-access.yml runs --apply. You never need to run it yourself: the dry
run is there to read. To stop reading a product, remove its entry in access/<pair>.yaml: the next run removes the right.

Rules
- Only the datasets grp_<pair>_out of the pairs listed in mesh.yaml are read or changed. The right covers the whole output
  dataset of the producer, not one table.
- The members of a pair are the users who can WRITE to its own dataset grp_<pair>_out (set up by the teacher). So no
  e-mail is ever written in this repository, and none is printed in the logs: pair ids and numbers only.
- Only user entries with the role READER are added or removed. Owners, writers, groups, views and service accounts stay.
- One unreadable or wrong file = exit 1 and NO change at all: a typing error never removes anybody's right.
- A dataset that does not exist yet = "waiting", not an error; run the workflow again later (Actions > grant-access > Run).
Token: BQ_ACCESS_TOKEN (set by the workflow), else `gcloud auth print-access-token` (the teacher's laptop).
"""
import argparse, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PROJECT = "grooptown-dbt-tp"
API = "https://bigquery.googleapis.com/bigquery/v2/projects/{p}/datasets/{d}"
READ = ("READER", "roles/bigquery.dataViewer")        # the API returns the short names; the long ones are accepted too
WRITE = ("WRITER", "roles/bigquery.dataEditor")
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+")


class Stop(Exception):
    """A clear message for the reader, exit 1, nothing (more) changed."""


def dataset(pair):
    return f"grp_{pair}_out"


def load(path, root):
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        raise Stop(f"{path.relative_to(root)}: cannot be read ({type(e).__name__}): run tools/validate_registry.py") from None
    if doc is not None and not isinstance(doc, dict):
        raise Stop(f"{path.relative_to(root)}: wrong content: run tools/validate_registry.py")
    return doc or {}


def wanted(root):
    """The files -> (mesh letter, [pairs], {producer pair: {consumer pairs}}, [notes])."""
    doc = load(root / "mesh.yaml", root)
    mesh = str(doc.get("mesh") or "").strip().lower()
    if not mesh:
        return "", [], {}, ["mesh.yaml: no mesh letter (skeleton): nothing to grant"]
    groups = doc.get("groups") or []
    ok = re.compile(rf"^{re.escape(mesh)}_[a-z0-9_]{{1,60}}$")
    if mesh not in ("a", "b", "c") or not isinstance(groups, list) or not all(
            isinstance(g, dict) and ok.match(str(g.get("id", ""))) for g in groups):
        raise Stop("mesh.yaml: wrong mesh letter or pair id: run tools/validate_registry.py")
    pairs, readers, notes = [g["id"] for g in groups], {}, []
    for f in sorted((root / "access").glob("*.yaml")):
        consumer = f.stem
        if consumer.startswith("_"):
            continue
        if consumer not in pairs:
            raise Stop(f"access/{f.name}: {consumer} is not a pair of mesh.yaml")
        reads = load(f, root).get("reads") or []
        if not isinstance(reads, list) or not all(isinstance(e, dict) for e in reads):
            raise Stop(f"access/{f.name}: `reads` must be a list of entries: run tools/validate_registry.py")
        for e in reads:
            other = str(e.get("mesh") or mesh).strip().lower()
            if other != mesh:
                notes.append(f"access/{f.name}: {e.get('product')} is in mesh {other.upper()}: not granted from here")
                continue
            m = re.fullmatch(r"([a-z0-9_]+)/[A-Za-z0-9_]+", str(e.get("product") or ""))
            if not m or m[1] not in pairs or m[1] == consumer:
                raise Stop(f"access/{f.name}: product {e.get('product')!r} is not a product of another pair of this mesh")
            readers.setdefault(m[1], set()).add(consumer)
    return mesh, pairs, readers, notes


class BigQuery:
    """The two calls we need: datasets.get and datasets.patch (access list only, refused if somebody changed it meanwhile)."""

    def __init__(self, project, token):
        self.project, self.token = project, token

    def call(self, method, ds, query, body=None, etag=None):
        url = API.format(p=self.project, d=ds) + "?" + urllib.parse.urlencode(query)
        head = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        if etag:
            head["If-Match"] = etag
        req = urllib.request.Request(url, method=method, headers=head, data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, {"error": EMAIL.sub("<e-mail>", e.read().decode("utf-8", "replace"))[:300]}
        except urllib.error.URLError as e:
            return 0, {"error": f"no answer from BigQuery ({e.reason})"}

    def get(self, ds):
        return self.call("GET", ds, {"datasetView": "FULL", "accessPolicyVersion": 3})

    def patch(self, ds, access, etag):
        return self.call("PATCH", ds, {"updateMode": "UPDATE_ACL", "accessPolicyVersion": 3}, {"access": access}, etag)


def people(access, roles):
    return {a["userByEmail"].lower() for a in access
            if a.get("role") in roles and a.get("userByEmail") and not a.get("condition")
            and not a["userByEmail"].lower().endswith(".gserviceaccount.com")}


def new_access(access, want, remove):
    """The same list with READER for `want`, without the other READER users when `remove`. -> (list, added, removed)."""
    have, strong = people(access, READ), people(access, WRITE + ("OWNER", "roles/bigquery.dataOwner"))
    gone = have - want if remove else set()
    out = [a for a in access if not (a.get("role") in READ and not a.get("condition") and a.get("userByEmail", "").lower() in gone)]
    add = sorted(want - have - strong)
    return out + [{"role": "READER", "userByEmail": e} for e in add], len(add), len(gone)


def reconcile(bq, pairs, readers, apply, say=print):
    """Make (or show) the change of every output dataset. -> number of failures."""
    info, failed, waiting = {}, 0, 0
    for p in pairs:                                      # everything is read before the first change
        status, doc = bq.get(dataset(p))
        if status == 404:
            say(f"waiting  {dataset(p)}: this dataset does not exist yet")
            waiting += 1
        elif status != 200:
            raise Stop(f"{dataset(p)}: BigQuery answered {status}, nothing changed: {doc.get('error')}")
        else:
            info[p] = doc
    for p in pairs:
        if p not in info:
            continue
        consumers = sorted(readers.get(p, ()))
        members = {c: people(info[c].get("access", []), WRITE) if c in info else set() for c in consumers}
        unknown = [c for c in consumers if not members[c]]
        if unknown:
            say(f"waiting  {', '.join(unknown)}: no member known yet; nobody is removed from {dataset(p)} in this run")
        want = set().union(*members.values()) if members else set()
        for attempt in range(3):
            access, add, gone = new_access(info[p].get("access", []), want, not unknown)
            what = f"{dataset(p)}: read by {', '.join(consumers) or 'nobody'}"
            if not add and not gone:
                say(f"ok       {what}")
                break
            if not apply:
                say(f"change   {what}: +{add} / -{gone} person(s)")
                break
            status, doc = bq.patch(dataset(p), access, info[p].get("etag"))
            if status == 200:
                say(f"done     {what}: +{add} / -{gone} person(s)")
                break
            if status == 412 and attempt < 2:            # somebody changed the dataset meanwhile: read it again
                status, doc = bq.get(dataset(p))
                if status == 200:
                    info[p] = doc
                    continue
            say(f"FAILED   {what}: BigQuery answered {status}: {doc.get('error')}")
            failed += 1
            break
    if waiting:
        say("Datasets still missing: after their creation, run this workflow again (Actions > grant-access > Run workflow).")
    return failed


def token():
    t = os.environ.get("BQ_ACCESS_TOKEN", "").strip()
    if t:
        return t
    try:
        return subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise Stop("no BQ_ACCESS_TOKEN and `gcloud auth print-access-token` failed: run `gcloud auth login`") from None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    for name, text in (("check", "read BigQuery, show the differences"), ("apply", "change BigQuery"), ("selftest", "offline tests")):
        g.add_argument(f"--{name}", action="store_true", help=text)
    ap.add_argument("--project", default=PROJECT)
    ap.add_argument("--root", type=Path, default=ROOT, help="folder of the registry (default: this one)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        mesh, pairs, readers, notes = wanted(a.root.resolve())
        for n in notes:
            print(f"note     {n}")
        if not mesh:
            return 0
        if not (a.check or a.apply):
            for p in pairs:
                print(f"plan     {dataset(p)}: read by {', '.join(sorted(readers.get(p, ()))) or 'nobody'}")
            print(f"DRY RUN: {sum(map(len, readers.values()))} read right(s) in the files; BigQuery was not called")
            return 0
        if a.apply and os.environ.get("LH_CONFIRM_PROJECT") != a.project:
            raise Stop(f"--apply needs LH_CONFIRM_PROJECT={a.project} in the environment")
        return 1 if reconcile(BigQuery(a.project, token()), pairs, readers, a.apply) else 0
    except Stop as e:
        print(f"STOP     {e}")
        return 1


# ---------------------------------------------------------------- offline tests (fake BigQuery, no network)
def selftest():
    import contextlib, copy, io, tempfile
    from unittest import mock
    bad = 0

    def case(name, ok, got=""):
        nonlocal bad
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n      got: {got}"))

    def user(name, role):
        return {"role": role, "userByEmail": f"{name}@example.com"}

    OWNER, VIEW = user("teacher", "OWNER"), {"view": {"projectId": "p", "datasetId": "d", "tableId": "v"}}
    ROBOT = {"role": "READER", "userByEmail": "robot@p.iam.gserviceaccount.com"}
    GROUP = {"role": "READER", "specialGroup": "projectReaders"}
    COND = {**user("guest", "READER"), "condition": {"expression": "true"}}

    class Fake:
        def __init__(self):
            self.calls, self.race, self.deny = [], 0, set()
            base = [OWNER, VIEW, ROBOT, GROUP, COND]
            self.ds = {dataset(p): {"etag": "e1", "access": base + [user(f"{p}{i}", "WRITER") for i in (1, 2)]}
                       for p in ("a_energy", "a_air", "a_health")}

        def get(self, ds):
            return (403, {"error": "denied"}) if ds in self.deny else (200, copy.deepcopy(self.ds[ds])) if ds in self.ds else (404, {})

        def patch(self, ds, access, etag):
            self.calls.append(ds)
            if self.race:
                self.race -= 1
                self.ds[ds]["etag"] += "x"
                return 412, {"error": "changed"}
            if etag != self.ds[ds]["etag"]:
                return 412, {"error": "changed"}
            self.ds[ds] = {"etag": etag + "+", "access": access}
            return 200, {}

        def readers(self, pair):
            return sorted(e.split("@")[0] for e in people(self.ds[dataset(pair)]["access"], READ))

    def registry(files, mesh='mesh: "A"\ngroups:\n  - {id: a_energy, track: domain}\n  - {id: a_air, track: domain}\n  - {id: a_health, track: domain}\n'):
        t = Path(tempfile.mkdtemp(prefix="apply-access-"))
        (t / "access").mkdir()
        (t / "mesh.yaml").write_text(mesh, encoding="utf-8")
        for n, text in files.items():
            (t / "access" / n).write_text(text, encoding="utf-8")
        return t

    def go(bq, files, apply=True):
        _, pairs, readers, _ = wanted(registry(files))
        out = []
        return reconcile(bq, pairs, readers, apply, out.append), "\n".join(out)

    air = {"a_air.yaml": "reads:\n  - product: a_energy/energy_hourly\n    use_case: x\n", "_example.yaml": "reads: [broken"}
    bq = Fake()
    rc, out = go(bq, air, apply=False)
    case("--check shows the change, changes nothing", rc == 0 and "+2 / -0" in out and not bq.calls, out)
    rc, out = go(bq, air)
    case("merge of access/a_air.yaml: the two members of a_air read grp_a_energy_out",
         rc == 0 and bq.readers("a_energy") == ["a_air1", "a_air2"] and bq.calls == ["grp_a_energy_out"], (out, bq.calls))
    case("owner, writers, view, service account, group and conditional entry are kept as they were",
         all(x in bq.ds["grp_a_energy_out"]["access"] for x in (OWNER, VIEW, ROBOT, GROUP, COND, user("a_energy1", "WRITER"))))
    case("no e-mail in the output", "@" not in out, out)
    n = len(bq.calls)
    rc, out = go(bq, air)
    case("second run: nothing to do", rc == 0 and len(bq.calls) == n, out)
    rc, out = go(bq, {})
    case("entry removed from the file: the right is removed", rc == 0 and bq.readers("a_energy") == [] and "+0 / -2" in out, out)
    bq = Fake(); bq.ds["grp_a_air_out"]["access"].append(user("a_air3", "WRITER"))        # a_air is the trio of an odd class
    rc, out = go(bq, air)
    case("consumer is a trio: its three members read grp_a_energy_out",
         rc == 0 and bq.readers("a_energy") == ["a_air1", "a_air2", "a_air3"] and "+3 / -0" in out, out)
    bq.ds["grp_a_air_out"]["access"].remove(user("a_air3", "WRITER"))                       # one member leaves the trio
    rc, out = go(bq, air)
    case("a trio member no longer writes its dataset: their read right is removed at the next run",
         rc == 0 and bq.readers("a_energy") == ["a_air1", "a_air2"] and "+0 / -1" in out, out)
    bq = Fake(); bq.race = 1
    rc, out = go(bq, air)
    case("dataset changed by somebody meanwhile (412): read again, then done", rc == 0 and bq.readers("a_energy") == ["a_air1", "a_air2"], out)
    bq = Fake(); bq.race = 9
    rc, out = go(bq, air)
    case("three refusals: FAILED, exit 1", rc == 1 and "FAILED" in out, out)
    bq = Fake(); del bq.ds["grp_a_air_out"]; bq.ds["grp_a_energy_out"]["access"].append(user("old", "READER"))
    rc, out = go(bq, air)
    case("consumer dataset missing: waiting, nobody removed, exit 0", rc == 0 and "waiting" in out and bq.readers("a_energy") == ["old"], out)
    bq = Fake(); bq.deny = {"grp_a_health_out"}
    try:
        go(bq, air); ok = False
    except Stop:
        ok = not bq.calls
    case("one dataset cannot be read: stop before the first change", ok, bq.calls)
    for name, files in (("broken YAML", {**air, "a_health.yaml": "reads:\n  - product: [\n"}),
                        ("`reads` is plain text", {"a_air.yaml": "reads: a_energy/energy_hourly\n"}),
                        ("a product of nobody", {"a_air.yaml": "reads:\n  - product: a_nobody/x\n"}),
                        ("a dataset name instead of a product", {"a_air.yaml": "reads:\n  - product: ../velib_landing\n"}),
                        ("its own product", {"a_air.yaml": "reads:\n  - product: a_air/x\n"}),
                        ("an access file of no pair", {"a_ghost.yaml": "reads: []\n"})):
        try:
            wanted(registry(files)); ok = False
        except Stop:
            ok = True
        case(f"refused, no change: {name}", ok)
    for name, mesh in (("pair of another mesh", 'mesh: "A"\ngroups: [{id: b_energy}]\n'), ("strange id", 'mesh: "A"\ngroups: [{id: "a_x/../y"}]\n'),
                       ("strange mesh", 'mesh: "ab"\ngroups: []\n')):
        try:
            wanted(registry({}, mesh)); ok = False
        except Stop:
            ok = True
        case(f"refused, no change: {name} in mesh.yaml", ok)
    _, _, readers, notes = wanted(registry({"a_air.yaml": "reads:\n  - {product: b_food/x, mesh: B, use_case: x}\n"}))
    case("product of another mesh: not granted, said in a note", readers == {} and len(notes) == 1, notes)
    case("skeleton (no mesh letter): nothing to grant", wanted(registry({}, 'mesh: ""\ngroups: []\n'))[0] == "")

    def cli(*args, env=None):
        buf = io.StringIO()
        clean = {k: v for k, v in os.environ.items() if k not in ("LH_CONFIRM_PROJECT", "BQ_ACCESS_TOKEN")}
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network used")), \
                mock.patch.dict(os.environ, {**clean, **(env or {})}, clear=True), contextlib.redirect_stdout(buf):
            return main([*args, "--root", str(registry(air))]), buf.getvalue()

    rc, out = cli()
    case("default = dry run, no network", rc == 0 and "grp_a_energy_out: read by a_air" in out and "DRY RUN: 1 read right" in out, out)
    rc, out = cli("--apply", env={"BQ_ACCESS_TOKEN": "t"})
    case("--apply without LH_CONFIRM_PROJECT is refused", rc == 1 and "LH_CONFIRM_PROJECT" in out, out)
    # the real HTTP layer: address, ETag, access list only, e-mail hidden in an error
    seen = {}

    def opened(req, timeout):
        seen.update(url=req.full_url, method=req.get_method(), etag=req.get_header("If-match"), body=json.loads(req.data))
        raise urllib.error.HTTPError(req.full_url, 400, "", {}, io.BytesIO(b"user ada@example.com is unknown"))
    with mock.patch("urllib.request.urlopen", opened):
        status, doc = BigQuery("proj", "t").patch("grp_a_energy_out", [OWNER], "e1")
    case("HTTP: PATCH of the access list only, with the ETag", seen["method"] == "PATCH" and seen["etag"] == "e1"
         and "/projects/proj/datasets/grp_a_energy_out?updateMode=UPDATE_ACL" in seen["url"] and list(seen["body"]) == ["access"], seen)
    case("HTTP: an e-mail in an error message is hidden", status == 400 and "@" not in doc["error"], doc)
    print("ACCESS SELFTEST OK" if not bad else f"ACCESS SELFTEST: {bad} case(s) wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
