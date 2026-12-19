#!/usr/bin/env python3
"""Self-test of validate_registry.py: each case starts from a clean copy of this registry (in a temp folder) and
each bad change must fail with the expected rule. Works in the skeleton and in any registry made from it (Mesh A, B
or C, with the pairs' own products, access files and minutes): the clean copy drops them and puts mesh.yaml back in
skeleton mode, so the cases test the CI code, not the registry content. Never touches the real files.

    python tools/selftest.py        # exit 1 if a case does not behave as expected
"""
import importlib.util, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
# The registry ships with an empty products/ (no teacher contracts: the fallback is the
# contract-first mock). Each case installs two PAIR products from tools/selftest_fixtures/ into a temp copy:
# a domain pair's product (GOOD) and the governance pair's reference product `zones` (target of the GP-3 shared key).
# FIXTURE_MESH retargets them to the pairs of Mesh B or C when a case needs another mesh.
FIXTURES = ROOT / "tools" / "selftest_fixtures"
FIXTURE_MESH = {"a": ("a_energy", "a_governance"), "b": ("b_energy", "b_governance"), "c": ("c_water", "c_governance")}
GOOD = "products/a_energy/weather_hourly.odcs.yaml"


def install_fixtures(tmp, mesh="a"):
    """Copy the two fixture contracts into products/<pair>/ of the temp registry; returns the GOOD path (relative)."""
    dom, gov = FIXTURE_MESH[mesh]
    for name, grp in (("weather_hourly", dom), ("zones", gov)):
        text = (FIXTURES / f"{name}.odcs.yaml").read_text(encoding="utf-8")
        text = text.replace("a_governance", gov).replace("a_energy", dom)
        d = tmp / "products" / grp
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{name}.odcs.yaml").write_text(text, encoding="utf-8")
    return f"products/{dom}/weather_hourly.odcs.yaml"


SKELETON_MESH = ('mesh: ""\ncross_mesh_reads: false\ngroups: []\n')


def clean_copy(dst):
    """Copy the registry to dst without its content: mesh.yaml in skeleton mode, no products, no access file except
    access/_example.yaml, no council minutes, no ADR except the template. The CI code, schema, fixtures, templates and
    READMEs stay as they are."""
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    if (yaml.safe_load((dst / "mesh.yaml").read_text(encoding="utf-8")) or {}).get("mesh"):
        (dst / "mesh.yaml").write_text(SKELETON_MESH, encoding="utf-8")
    for d in (dst / "products").iterdir():
        if d.is_dir() and not d.name.startswith("_"):     # keep products/_template/ (CHARTER.md template)
            shutil.rmtree(d)
    for f in (dst / "access").glob("*.yaml"):
        if f.name != "_example.yaml":
            f.unlink()
    for f in (dst / "councils").glob("*.md"):
        if f.name != "README.md" and not f.name.startswith("_"):
            f.unlink()
    for f in (dst / "decisions").glob("ADR-*.md"):
        if f.name != "ADR-000-template.md":
            f.unlink()
    return dst


def run(tmp):
    r = subprocess.run([sys.executable, "-I", str(tmp / "tools" / "validate_registry.py")], capture_output=True, text=True)
    return r.returncode, r.stdout


def mutate(tmp, fn, good=GOOD):
    p = tmp / good
    c = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(c, tmp)
    p.write_text(yaml.safe_dump(c, sort_keys=False, allow_unicode=True), encoding="utf-8")


MESH_A = ("mesh: A\ncross_mesh_reads: {cross}\ngroups:\n  - {{id: a_platform, track: platform}}\n"
          "  - {{id: a_governance, track: governance}}\n  - {{id: a_energy, track: domain}}\n"
          "  - {{id: a_sport, track: domain}}\n  - {{id: a_health, track: domain}}\n")


MESH_C = ("mesh: C\ncross_mesh_reads: false\ngroups:\n  - {id: c_platform, track: platform}\n"
          "  - {id: c_governance, track: governance}\n  - {id: c_water, track: domain}\n"
          "  - {id: c_music, track: domain}\n  - {id: c_tourism, track: domain}\n")


def set_mesh(t, cross="false", text=None):
    (t / "mesh.yaml").write_text(text if text is not None else MESH_A.format(cross=cross), encoding="utf-8")


def add_product(t, group, name=None):
    """Copy the good contract into products/<group>/ as that group's product (new id, team.name = group)."""
    good = next((t / "products").glob("*/weather_hourly.odcs.yaml"))
    c = yaml.safe_load(good.read_text(encoding="utf-8"))
    c["team"]["name"], c["id"] = group, "00000000-0000-4000-8000-0000000000" + str(sum(map(ord, group + (name or ""))) % 90 + 10)
    if name:
        c["name"] = name
    d = t / "products" / group
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{c['name']}.odcs.yaml").write_text(yaml.safe_dump(c, sort_keys=False, allow_unicode=True), encoding="utf-8")


def set_size(c, value):
    """GP-9: set (value) or remove (None) the top-level customProperties size_mb of the good contract."""
    cps = [p for p in c["customProperties"] if p["property"] != "size_mb"]
    c["customProperties"] = cps + ([{"property": "size_mb", "value": value}] if value is not None else [])


def read_good(t):
    """a_sport asks to read the good contract: must give no error, even when that contract has the wrong shape."""
    (t / "access" / "a_sport.yaml").write_text("reads:\n  - product: a_energy/weather_hourly\n    use_case: test\n")


def conflict(ours, theirs):
    """The text git leaves in a file when two pull requests changed the same lines."""
    return f"<<<<<<< HEAD\n{ours}=======\n{theirs}>>>>>>> a_sport-charter\n"


CASES = [
    ("empty registry as shipped (no product)", "EMPTY", 0, "0 contract(s)"),
    ("unchanged registry", None, 0, "OK"),
    ("unknown top-level field", lambda c, t: c.update(access_policy="x"), 1, "R1/GP-1"),
    ("missing apiVersion", lambda c, t: c.pop("apiVersion"), 1, "R1/GP-1"),
    ("team is another group", lambda c, t: c["team"].update(name="bike-sharing"), 1, "R2"),
    ("version not semver", lambda c, t: c.update(version="v1"), 1, "GP-4"),
    ("licence removed", lambda c, t: c.update(customProperties=[p for p in c["customProperties"] if p["property"] != "licence"]), 1, "GP-6"),
    # GP-6: each contract names its exact source and licence; ODbL is share-alike
    ("source removed", lambda c, t: c.update(customProperties=[p for p in c["customProperties"] if p["property"] != "source"]), 1, "property 'source'"),
    # the legacy plural key `sources` is not accepted any more: only `source` counts
    ("only the legacy 'sources' key", lambda c, t: c.update(customProperties=[
        {"property": "sources", "value": p["value"]} if p["property"] == "source" else p
        for p in c["customProperties"]]), 1, "property 'source'"),
    ("derived from an ODbL product, licence says ODbL", lambda c, t: c.update(customProperties=[
        {"property": "licence", "value": "ODbL 1.0 (derived from a_governance/zones)"},
        {"property": "source", "value": "registry:a_governance/zones, registry:a_energy/weather_hourly"},
        {"property": "size_mb", "value": 0.1}]), 0, "OK"),
    ("derived from an ODbL product, licence not ODbL", lambda c, t: c.update(customProperties=[
        {"property": "licence", "value": "CC BY 4.0"},
        {"property": "source", "value": "registry:a_governance/zones"}]), 1, "share-alike"),
    ("source names an unknown product", lambda c, t: c.update(customProperties=[
        {"property": "licence", "value": "ODbL 1.0"},
        {"property": "source", "value": "registry:a_governance/nope"}]), 1, "does not exist in products/"),
    ("one quality rule left", lambda c, t: [o.update(quality=[]) for o in c["schema"]] and None or
     [p.pop("quality", None) for p in c["schema"][0]["properties"][3:]], 1, "GP-5"),
    # GP-3 is domain-neutral: a column tagged shared-key must name a reference product of the registry or an official id
    ("shared key with a reference product", lambda c, t: c["schema"][0]["properties"][0].update(
        tags=["shared-key"], authoritativeDefinitions=[{"type": "referenceData", "url": "registry:a_governance/zones"}]), 0, "OK"),
    ("shared key with an official identifier", lambda c, t: c["schema"][0]["properties"][0].update(
        tags=["shared-key"], authoritativeDefinitions=[{"type": "canonicalUrl", "url": "https://example.org/official-identifier-spec"}]), 0, "OK"),
    ("shared key without source", lambda c, t: c["schema"][0]["properties"][0].update(tags=["shared-key"]), 1, "GP-3"),
    ("shared key to unknown product", lambda c, t: c["schema"][0]["properties"][0].update(
        tags=["shared-key"], authoritativeDefinitions=[{"type": "referenceData", "url": "registry:governance/nope"}]), 1, "GP-3"),
    ("shared key with a bad reference url", lambda c, t: c["schema"][0]["properties"][0].update(
        tags=["shared-key"], authoritativeDefinitions=[{"type": "referenceData", "url": "a_governance/zones"}]), 1, "GP-3"),
    ("personal data column", lambda c, t: c["schema"][0]["properties"][0].update(classification="restricted"), 1, "GP-7"),
    # GP-9 size: every output port table declares size_mb <= 100 (shared BigQuery budget); > 10 MB => partitioned
    ("size_mb removed", lambda c, t: set_size(c, None), 1, "GP-9"),
    ("size_mb above 100 MB", lambda c, t: set_size(c, 250), 1, "must be > 0 and <= 100"),
    ("size_mb not a number", lambda c, t: set_size(c, "about 50"), 1, "must be a number of MB"),
    ("size_mb 50 MB, not partitioned", lambda c, t: set_size(c, 50), 1, "partition it by date"),
    ("size_mb 50 MB, partitioned on its date column", lambda c, t: (set_size(c, 50),
     c["schema"][0]["properties"][0].update(partitioned=True, partitionKeyPosition=1)), 0, "OK"),
    ("size_mb on the schema object wins over the top level", lambda c, t: (set_size(c, 500),
     c["schema"][0].update(customProperties=[{"property": "size_mb", "value": 2}])), 0, "OK"),
    # A contract with only the 4 required ODCS fields is schema-valid: the CI must report policy errors, not crash
    # on the missing optional fields (description, team, schema ...).
    ("minimal contract (required fields only)", lambda c, t: (t / "products" / "a_energy" / "minimal.odcs.yaml").write_text(
        "apiVersion: v3.2.0\nkind: DataContract\nid: 00000000-0000-4000-8000-000000000122\nversion: 1.0.0\n"), 1, "GP-5"),
    ("access to unknown product", lambda c, t: (t / "access" / "grp-a.yaml").write_text(
        "reads:\n  - product: a_energy/nope\n    use_case: test\n"), 1, "R4"),
    ("access to own product", lambda c, t: (t / "access" / "a_governance.yaml").write_text(
        "reads:\n  - product: a_governance/zones\n    use_case: test\n"), 1, "R4"),
    # R5: three meshes in parallel (Mesh A, B, C of 5 pairs): one registry per mesh, mesh.yaml names it
    ("mesh.yaml missing", lambda c, t: (t / "mesh.yaml").unlink(), 1, "R5"),
    ("mesh A with its 5 pairs and a pair product", lambda c, t: (set_mesh(t), add_product(t, "a_energy"),
     (t / "access" / "a_sport.yaml").write_text("reads:\n  - product: a_energy/weather_hourly\n    use_case: test\n")), 0, "mesh A"),
    # access/_example.yaml (the format students copy, M0 sheet C4) must pass the CI as a real access file of Mesh A
    ("access/_example.yaml used as a_sport's access file", lambda c, t: (set_mesh(t), add_product(t, "a_energy", "energy_hourly"),
     shutil.copy(t / "access" / "_example.yaml", t / "access" / "a_sport.yaml")), 0, "mesh A"),
    ("mesh is not one letter", lambda c, t: set_mesh(t, text="mesh: AB\ngroups: []\n"), 1, "R5"),
    ("group id without the mesh prefix", lambda c, t: set_mesh(t, text=MESH_A.format(cross="false").replace("a_health", "health")), 1, "R5"),
    ("product folder of the other mesh", lambda c, t: (set_mesh(t), add_product(t, "b_energy")), 1, "belongs to mesh B"),
    ("product folder not listed in mesh.yaml", lambda c, t: (set_mesh(t), add_product(t, "a_music")), 1, "not a group of mesh A"),
    ("access file of an unlisted group", lambda c, t: (set_mesh(t), (t / "access" / "a_music.yaml").write_text(
        "reads:\n  - product: a_governance/zones\n    use_case: test\n")), 1, "R5"),
    ("cross-mesh read refused by default", lambda c, t: (set_mesh(t), (t / "access" / "a_energy.yaml").write_text(
        "reads:\n  - product: b_sport/match_results\n    mesh: B\n    use_case: test\n")), 1, "cross-mesh consumption is not allowed"),
    ("cross-mesh read allowed when decided", lambda c, t: (set_mesh(t, cross="true"), (t / "access" / "a_energy.yaml").write_text(
        "reads:\n  - product: b_sport/match_results\n    mesh: B\n    use_case: test\n")), 0, "WARN"),
    ("mesh letter outside A, B, C", lambda c, t: set_mesh(t, text=MESH_A.format(cross="false").replace(
        "mesh: A", "mesh: D").replace("a_", "d_")), 1, "must be one of A, B, C"),
    # Unreadable YAML: one line with the file and the line number, never a Python trace
    ("git conflict markers left in mesh.yaml", lambda c, t: set_mesh(t, text="mesh: A\ngroups:\n" + conflict(
        "  - id: a_energy\n    track: domain\n", "  - id: a_sport\n    track: domain\n")),
     1, "ERROR mesh.yaml: line 3: git conflict markers left: keep both entries"),
    ("entries added under `groups: []` in mesh.yaml", lambda c, t: set_mesh(
        t, text="mesh: A\ngroups: []\n  - id: a_energy\n    track: domain\n"), 1, "ERROR mesh.yaml: line 3: not valid YAML"),
    ("git conflict markers left in an access file", lambda c, t: (t / "access" / "a_sport.yaml").write_text("reads:\n" + conflict(
        "  - product: a_energy/weather_hourly\n    use_case: x\n", "  - product: a_governance/zones\n    use_case: y\n")),
     1, "ERROR access/a_sport.yaml: line 2: git conflict markers left"),
    ("git conflict markers left in a contract", lambda c, t: (t / "products" / "a_energy" / "broken.odcs.yaml").write_text(
        "kind: DataContract\n" + conflict("version: 1.0.0\n", "version: 1.1.0\n")),
     1, "ERROR products/a_energy/broken.odcs.yaml: line 2: git conflict markers left"),
    # Right YAML, wrong shape: one line that says what to write, never a Python trace
    ("groups entry of mesh.yaml is plain text (`- a_energy`)", lambda c, t: set_mesh(t, text=MESH_A.format(cross="false").replace(
        "{id: a_energy, track: domain}", "a_energy")), 1, "ERROR mesh.yaml: R5 groups[2] 'a_energy': must be \"id: ...\" + \"track: ...\""),
    ("empty groups entry in mesh.yaml (`-`)", lambda c, t: set_mesh(t, text=MESH_A.format(cross="false").replace(
        "{id: a_energy, track: domain}", "")), 1, "ERROR mesh.yaml: R5 groups[2] is empty: must be"),
    ("groups of mesh.yaml without `- `", lambda c, t: set_mesh(t, text="mesh: A\ngroups:\n  id: a_energy\n  track: domain\n"),
     1, "ERROR mesh.yaml: R5 `groups` must be a list"),
    ("mesh.yaml is only a list", lambda c, t: set_mesh(t, text="- id: a_energy\n  track: domain\n"),
     1, "ERROR mesh.yaml: R5 the file must contain `mesh:`"),
    ("mesh.yaml is only plain text", lambda c, t: set_mesh(t, text="mesh A\n"), 1, "ERROR mesh.yaml: R5 the file must contain `mesh:`"),
    ("reads entry is plain text", lambda c, t: (t / "access" / "a_sport.yaml").write_text("reads:\n  - a_energy/weather_hourly\n"),
     1, "ERROR access/a_sport.yaml: R4 reads[0] 'a_energy/weather_hourly': must be \"product: <group>/<name>\""),
    ("reads without `- `", lambda c, t: (t / "access" / "a_sport.yaml").write_text(
        "reads:\n  product: a_energy/weather_hourly\n  use_case: test\n"), 1, "ERROR access/a_sport.yaml: R4 `reads` must be a list"),
    ("product of a reads entry is a list", lambda c, t: (t / "access" / "a_sport.yaml").write_text(
        "reads:\n  - product: [a_energy/weather_hourly]\n    use_case: test\n"), 1, "ERROR access/a_sport.yaml: R4 reads[0] product"),
    ("access file without `reads:`", lambda c, t: (t / "access" / "a_sport.yaml").write_text(
        "- product: a_energy/weather_hourly\n  use_case: test\n"), 1, "ERROR access/a_sport.yaml: R4 the file must start with `reads:`"),
    # Contract of the wrong shape: the R1 line stays, no trace, and the access file that reads it gets no error
    ("team of a contract is plain text (`team: a_energy`)", lambda c, t: c.update(team="a_energy"),
     1, "R2 `team` must be a block: `team:`, then `name: a_energy`"),
    ("team of a contract is the old ODCS list of members", lambda c, t: c.update(team=[{"username": "a_energy"}]),
     1, "R2 `team` must be a block"),
    ("schema of a contract is plain text", lambda c, t: (c.update(schema="weather_hourly"), read_good(t)),
     1, f"WARN {GOOD}: wrong shape", "a", f"ERROR {GOOD}: R1/GP-1 ODCS v3.2.0: schema: 'weather_hourly' is not of type 'array'\n1 error(s)"),
    ("properties of a contract is plain text", lambda c, t: (c["schema"][0].update(properties="hour_utc"), read_good(t)),
     1, f"WARN {GOOD}: wrong shape", "a", f"ERROR {GOOD}: R1/GP-1 ODCS v3.2.0: schema/0/properties: 'hour_utc' is not of type 'array'\n1 error(s)"),
    ("id of a contract is a list", lambda c, t: (c.update(id=["x"]), read_good(t)),
     1, f"WARN {GOOD}: wrong shape", "a", f"ERROR {GOOD}: R1/GP-1 ODCS v3.2.0: id: ['x'] is not of type 'string'\n1 error(s)"),
    ("version without quotes (1.0): the other checks still run", lambda c, t: c.update(version=1.0), 1, "GP-4 version 1.0"),
    # Mesh C (third mesh, 2026-11-30): its own pairs, products and access files; other meshes refused
    ("mesh C with its 5 pairs and a pair product", lambda c, t: (set_mesh(t, text=MESH_C), add_product(t, "c_tourism", "visits_daily"),
     (t / "access" / "c_music.yaml").write_text("reads:\n  - product: c_water/weather_hourly\n    use_case: test\n")),
     0, "mesh C", "c"),
    ("product folder of mesh A in the mesh C registry", lambda c, t: (set_mesh(t, text=MESH_C), add_product(t, "a_energy", "energy_hourly")),
     1, "belongs to mesh A, this registry is mesh C", "c"),
    ("mesh C pair reads mesh A: refused by default", lambda c, t: (set_mesh(t, text=MESH_C), (t / "access" / "c_water.yaml").write_text(
        "reads:\n  - product: a_energy/energy_hourly\n    mesh: A\n    use_case: test\n")), 1, "cross-mesh consumption is not allowed", "c"),
    # No teacher products in the registries any more: the shared reference data (zones) is a product of
    # the mesh's own governance pair, and every pair of the mesh reads it like any other pair product
    ("mesh B pair reads a pair product of its mesh", lambda c, t: (set_mesh(t, text=MESH_A.format(cross="false").replace(
        "mesh: A", "mesh: B").replace("a_", "b_")), (t / "access" / "b_sport.yaml").write_text(
        "reads:\n  - product: b_energy/weather_hourly\n    use_case: test\n")), 0, "mesh B", "b"),
    ("mesh C pair reads its governance pair's reference product", lambda c, t: (set_mesh(t, text=MESH_C), (t / "access" / "c_music.yaml").write_text(
        "reads:\n  - product: c_governance/zones\n    use_case: test\n")), 0, "mesh C", "c"),
    ("a products/teacher/ folder is refused in a mesh registry", lambda c, t: (set_mesh(t), add_product(t, "teacher", "geo_zones")),
     1, "'teacher' is not a group of mesh A"),
    # R6 council minutes (weekly council chaired by the governance pair, no teacher check-in)
    ("council minutes from the template", lambda c, t: (t / "councils" / "2027-02-02.md").write_text(
        (t / "councils" / "_TEMPLATE.md").read_text(encoding="utf-8")), 0, "1 council minutes"),
    ("council minutes with a bad file name", lambda c, t: (t / "councils" / "council-week-5.md").write_text(
        "## Attendance\n## Round\n## Decisions\n"), 1, "R6 council minutes must be named"),
    ("council minutes without a Decisions heading", lambda c, t: (t / "councils" / "2027-02-09.md").write_text(
        "## Attendance\n## Round\n"), 1, "## Decisions"),
    ("council minutes cite a missing ADR", lambda c, t: (t / "councils" / "2027-02-16.md").write_text(
        "## Attendance\n## Round\n## Decisions\n- GP-2 UTC adopted, ADR-007\n"), 1, "ADR-007 is cited"),
    ("mesh with 2 domain pairs only: warning, not an error", lambda c, t: set_mesh(
        t, text=MESH_A.format(cross="false").replace("  - {id: a_health, track: domain}\n", "")), 0, "the plan is 1 platform"),
]


def load_new_mesh(root):
    """tools/new_mesh.py as a module (groups_example, add_example)."""
    spec = importlib.util.spec_from_file_location("new_mesh", root / "tools" / "new_mesh.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def uncomment_groups(text):
    """What a student gets with the commented example of mesh.yaml: `groups: []` removed, the "# " of the block too."""
    block = re.search(r"^# groups:\n(?:#  .*\n)+", text, flags=re.M).group(0)
    return re.sub(r"^groups:.*\Z", "", text, flags=re.M | re.S) + re.sub(r"^# ", "", block, flags=re.M)


def uncomment_md(text):
    """Markdown template with its <!-- EXAMPLE ... --> comments opened."""
    return re.sub(r"<!-- EXAMPLE[^\n]*\n(.*?)\n-->", r"\1", text, flags=re.S)


def example_checks(base):
    """House rule: every blank structure shows a complete example, and the example is accepted. Yields (name, ok, detail)."""
    nm = load_new_mesh(base)
    py = [sys.executable, "-I"]
    for mesh in ("A", "B", "C"):
        x = mesh.lower()
        with tempfile.TemporaryDirectory() as d:
            reg = Path(d) / "reg"
            subprocess.run([*py, str(base / "tools" / "new_mesh.py"), "--mesh", mesh, "--out", str(reg)], check=True, capture_output=True)
            my = reg / "mesh.yaml"
            made = my.read_text(encoding="utf-8")
            shown = made.count(nm.groups_example(mesh)) == 1 and yaml.safe_load(made)["groups"] == []
            my.write_text(uncomment_groups(made), encoding="utf-8")
            groups = yaml.safe_load(my.read_text(encoding="utf-8"))["groups"]
            rc, out = run(reg)
            ok = (shown and rc == 0 and "WARN" not in out and len(groups) == 5 and all(g["id"].startswith(x + "_") for g in groups)
                  and all(bool(g.get("domain")) == (g["track"] == "domain") for g in groups))
            yield f"mesh.yaml of mesh {mesh}: commented `groups` example, uncommented = 5 pairs, CI green without warning", ok, out
            # the same registry with every other example in place: contract, access file, council minutes, ADR
            fixture = install_fixtures(reg, x)
            (reg / fixture).unlink()
            swap = lambda s: re.sub(r"\ba_(?=[a-z])", x + "_", s)
            put = lambda src, dst, fn=swap: ((reg / dst).parent.mkdir(parents=True, exist_ok=True),
                                             (reg / dst).write_text(fn((base / src).read_text(encoding="utf-8")), encoding="utf-8"))
            put("products/_template/energy_hourly.example.yaml", f"products/{x}_energy/energy_hourly.odcs.yaml")
            put("access/_example.yaml", f"access/{x}_air.yaml")
            put("councils/_TEMPLATE.md", "councils/2027-02-02.md", lambda s: swap(uncomment_md(s)))
            rc1, out1 = run(reg)                       # the example minutes cite ADR-004: refused while it does not exist
            put("decisions/ADR-000-template.md", "decisions/ADR-004-deprecation-14-days.md")
            rc2, out2 = run(reg)
            ok = rc1 == 1 and "ADR-004 is cited" in out1 and out1.count("ERROR") == 1 and rc2 == 0 and "WARN" not in out2
            yield f"mesh {mesh}: example contract + access file + minutes + ADR together, CI green", ok, out1 + out2
            # policies/README.md: the example rule accepts the example contract and refuses its bad example
            if "gp10_support_channel.py" not in (base / "policies" / "README.md").read_text(encoding="utf-8"):
                continue                               # the governance pair replaced the example by its own rules
            blocks = re.findall(r"```(\w+)\n(.*?)```", (base / "policies" / "README.md").read_text(encoding="utf-8"), flags=re.S)
            script, badyaml = next(c for k, c in blocks if k == "python"), next(c for k, c in blocks if k == "yaml")
            chk, ko = reg / "policies" / "gp10_support_channel.py", reg / "policies" / "bad_examples" / "gp10_no_support.yaml"
            ko.parent.mkdir(exist_ok=True)
            chk.write_text(script, encoding="utf-8")
            ko.write_text(badyaml, encoding="utf-8")
            r_ok = subprocess.run([*py, str(chk)], capture_output=True, text=True)
            r_ko = subprocess.run([*py, str(chk), str(ko)], capture_output=True, text=True)
            ok = r_ok.returncode == 0 and "2 contract(s) checked, 0 error" in r_ok.stdout and r_ko.returncode == 1 and "GP-10" in r_ko.stdout
            yield f"mesh {mesh}: example rule of policies/README.md green on the contracts, red on its bad example", ok, r_ok.stdout + r_ok.stderr + r_ko.stdout + r_ko.stderr
    # --add-example on a registry that already has pairs: only comments change, twice = once
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "mesh.yaml"
        f.write_text("# kept comment\n" + MESH_C, encoding="utf-8")
        cmd = [*py, str(base / "tools" / "new_mesh.py"), "--add-example", str(f)]
        subprocess.run(cmd, check=True, capture_output=True)
        once = f.read_text(encoding="utf-8")
        subprocess.run(cmd, check=True, capture_output=True)
        ok = (once == f.read_text(encoding="utf-8") and once.replace(nm.groups_example("C"), "") == "# kept comment\n" + MESH_C
              and nm.groups_example("C") in once)
        yield "new_mesh.py --add-example: existing groups and comments kept, idempotent", ok, once
    # every Markdown form shows an example; the charter has one for each section the pair writes
    n = (base / "products" / "_template" / "CHARTER.md").read_text(encoding="utf-8").count("<!-- EXAMPLE")
    miss = [str(f.relative_to(base)) for f in [base / "decisions" / "ADR-000-template.md", base / "councils" / "_TEMPLATE.md",
            *sorted((base / ".github" / "ISSUE_TEMPLATE").glob("*.md"))] if "<!-- EXAMPLE" not in f.read_text(encoding="utf-8")]
    yield "charter (5 sections), ADR, minutes and issue templates carry a filled example", n == 5 and not miss, f"{n} {miss}"
    if yaml.safe_load((ROOT / "mesh.yaml").read_text(encoding="utf-8")).get("mesh") == "":       # skeleton of the teacher kit only
        ok = nm.groups_example("A") in (ROOT / "mesh.yaml").read_text(encoding="utf-8")
        yield "mesh.yaml of the skeleton shows the example of new_mesh.py", ok, "run: python tools/new_mesh.py --add-example mesh.yaml"


def main():
    bad = 0
    base_dir = tempfile.TemporaryDirectory()
    base = clean_copy(Path(base_dir.name) / "base")
    for name, fn, want_rc, want_text, *opt in CASES:     # opt: mesh of the fixtures, second expected text
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "reg"
            shutil.copytree(base, tmp)
            if fn != "EMPTY":
                good = install_fixtures(tmp, *(opt[:1] or ["a"]))
                if fn:
                    mutate(tmp, fn, good)
            rc, out = run(tmp)
            ok = rc == want_rc and all(text in out for text in (want_text, *opt[1:]))
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {name}: exit {rc}, expects {want_rc} with '{want_text}'")
            if not ok:
                print(out)
    # One run per mesh: tools/new_mesh.py makes the registries of Mesh A, B and C, each must pass the CI as made
    for mesh, groups in (("A", "a_platform:platform,a_governance:governance,a_energy:domain,a_sport:domain,a_health:domain"),
                         ("B", "b_platform:platform,b_governance:governance,b_food:domain,b_housing:domain,b_culture:domain"),
                         ("C", "c_platform:platform,c_governance:governance,c_water:domain,c_music:domain,c_tourism:domain")):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / f"mesh-registry-{mesh.lower()}"
            subprocess.run([sys.executable, "-I", str(base / "tools" / "new_mesh.py"), "--mesh", mesh, "--out", str(out),
                            "--groups", groups], check=True, capture_output=True)
            r = subprocess.run([sys.executable, "-I", str(out / "tools" / "validate_registry.py")], capture_output=True, text=True)
            ok = (r.returncode == 0 and f"mesh {mesh}: 0 contract(s)" in r.stdout and (out / "councils" / "_TEMPLATE.md").is_file()
                  and (out / "councils" / "README.md").is_file() and not (out / "products" / "teacher").exists()
                  and (out / "products" / "_template" / "CHARTER.md").is_file())
            bad += not ok
            print(f"{'PASS' if ok else 'FAIL'}  new_mesh.py --mesh {mesh}: registry made with councils/, products/_template/CHARTER.md, no products/teacher/, CI green (exit {r.returncode})")
            if not ok:
                print(r.stdout)
    # A fourth mesh is refused by new_mesh.py (three meshes only)
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, "-I", str(base / "tools" / "new_mesh.py"), "--mesh", "D", "--out",
                            str(Path(d) / "mesh-registry-d")], capture_output=True, text=True)
        ok = r.returncode != 0 and "must be one of A, B, C" in r.stderr and not (Path(d) / "mesh-registry-d").exists()
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  new_mesh.py --mesh D: refused (exit {r.returncode})")
    for name, ok, detail in example_checks(base):
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print(detail)
    base_dir.cleanup()
    print("SELFTEST OK" if not bad else f"SELFTEST: {bad} case(s) wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
