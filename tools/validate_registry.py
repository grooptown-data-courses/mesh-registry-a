#!/usr/bin/env python3
"""CI of the mesh registry: contracts + access files + the automated global policies.

    python tools/validate_registry.py            # from the repository root; exit 1 on any error

Checks
  R1  every products/<group>/<name>.odcs.yaml is valid against the official ODCS v3.2.0 JSON schema (tools/)
  R2  file name = contract name; folder = team.name (a group only publishes in its own folder)
  R3  contract ids are unique in the registry
  R4  every access/<group>.yaml entry points to an existing product, and a group does not request its own product
  R5  mesh.yaml (three meshes in parallel, Telecom 2027: Mesh A, B, C of 5 pairs each): the registry names its mesh
      (A, B or C). When the mesh is set, group (pair) ids start with "<mesh letter>_", product folders and access
      files belong to a listed group of this mesh (no exception), and an access entry with `mesh: <other>`
      (cross-mesh read) is refused unless cross_mesh_reads is true. A mesh that is not 1 platform + 1 governance +
      3 domain pairs only gets a WARN.
      Empty `mesh` = skeleton mode (R5 skipped).
      A YAML file that cannot be read (mesh.yaml, contract, access file; often git conflict markers left after a merge)
      gives one ERROR line with the file and the line number; the other files are still checked. Same for a mesh.yaml
      or access file whose content has the wrong shape (e.g. `- a_energy` instead of `- id: a_energy`).
      A contract of the wrong shape (e.g. plain text in `schema` or `properties`) keeps its R1 lines, its other checks
      are skipped with one WARN line, and it still counts as a product (no error in the access files that read it).
  R6  council minutes (BRIEF §5, weekly council chaired by the governance pair, read by the teacher asynchronously):
      every councils/*.md except README.md and _*.md is named YYYY-MM-DD.md (or YYYY-MM-DD-N.md), has the headings
      `## Attendance`, `## Round` and `## Decisions`, and every ADR-NNN it cites exists in decisions/. HTML comments
      (the filled examples of _TEMPLATE.md) are not read.
Proposed global policies (BRIEF §5; the governance group owns this list and adds its own checks in policies/):
  GP-1  every output port has a valid contract                          -> R1
  GP-3  a column tagged `shared-key` (a key other groups join on) names its source in its authoritativeDefinitions:
        type `referenceData` + url `registry:<group>/<product>` (a governance reference product, which must exist
        in products/), or any other type + an http(s) URL of an official public identifier. Domain-neutral: the
        geo_zones of the mobility example is only one possible reference product.
  GP-4  semantic version (MAJOR.MINOR.PATCH)
  GP-5  >= 1 SLA property and >= 2 executable (sql) quality rules
  GP-6  the source and its licence are in customProperties: `licence` (the licence) and `source` (the exact source
        file, dataset or API endpoint; for a derived product, the upstream products as registry:<group>/<product>).
        A product derived from an ODbL product of the registry (named in `source`) must itself say ODbL in `licence`
        (share-alike: a derived database made public stays under ODbL).
  GP-7  no column classified as personal data (classification: restricted / personal / pii)
  GP-9  size (protects the shared BigQuery budget, BRIEF §4.4): every output port table (schema object) declares its
        expected size in customProperties `size_mb` (a number of MB, > 0 and <= 100). ODCS v3.2.0 has no size field,
        so it is a custom property; it may sit on the schema object or, for every object without its own, once at the
        top level of the contract. A table declared > 10 MB must be partitioned: one of its properties has
        `partitioned: true` (ODCS field; partition by date).
Not automated here (need the data or the platform): GP-2 UTC timestamps, the data side of GP-3 (referential SQL check:
every key value exists in the reference product), GP-8 only output ports consumed across groups (IAM grants).
"""
import json, re, sys
from pathlib import Path

import jsonschema, yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = ROOT / "tools" / "odcs-json-schema-v3.2.0.json"
SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
PERSONAL = {"restricted", "personal", "pii"}
SHARED_KEY_TAG = "shared-key"
REF_PREFIX = "registry:"
MESH_FILE = ROOT / "mesh.yaml"
EXPECTED_TRACKS = {"platform": 1, "governance": 1, "domain": 3}   # per mesh, one pair each (domain: 3 pairs)
MESHES = ("A", "B", "C")                                           # Telecom 2027: three meshes in parallel
GROUP_ID = re.compile(r"^[a-z][a-z0-9_]*$")
SIZE_KEY = "size_mb"          # GP-9: expected size of each output port table, in MB
MAX_SIZE_MB = 100             # GP-9: BigQuery holds only aggregated output ports
PARTITION_FROM_MB = 10        # GP-9: above this size the table is partitioned (by date)


CONFLICT = re.compile(r"^(<{7}|\|{7}|={7}|>{7})( |$)")   # lines git writes in a file it could not merge


def load_yaml(path, errors):
    """Read a YAML file. Returns (document, True), or (None, False) with ONE error line (file, line, what to do)."""
    rel, text = path.relative_to(ROOT), path.read_text(encoding="utf-8")
    is_mesh = path == MESH_FILE
    for n, line in enumerate(text.splitlines(), 1):
        if CONFLICT.match(line):
            keep = "keep both entries" if is_mesh else "keep the right lines of both sides"
            errors.append(f"{rel}: line {n}: git conflict markers left: {keep}, then delete the <<<<<<<, ======= and >>>>>>> lines")
            return None, False
    try:
        return yaml.safe_load(text), True
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = f"line {mark.line + 1}: " if mark else ""
        why = " ".join(str(getattr(e, "problem", None) or e).split())
        hint = ("check the indentation, and write `groups:` without [] above the entries" if is_mesh
                else "check the indentation on this line and the one above")
        errors.append(f"{rel}: {where}not valid YAML ({why}): {hint}")
        return None, False


def entries(errors, rel, rule, doc, key, want):
    """doc[key] as a list of (index, mapping). Anything else (plain text, no "- ") gives one error line per mistake."""
    value = doc.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        errors.append(f"{rel}: {rule} `{key}` must be a list: start each entry with \"- \" and write {want}")
        return []
    for k, entry in enumerate(value):
        if not isinstance(entry, dict):
            errors.append(f"{rel}: {rule} {key}[{k}] {'is empty' if entry is None else repr(entry)}: must be {want}")
    return [(k, entry) for k, entry in enumerate(value) if isinstance(entry, dict)]


def load_mesh(errors, warnings):
    """R5: read mesh.yaml. Returns (mesh letter or "", set of group ids or None when not listed, cross_mesh_reads)."""
    if not MESH_FILE.exists():
        errors.append("mesh.yaml: R5 missing: every registry names its mesh (A, B or C); copy it from the skeleton")
        return "", None, False
    m, readable = load_yaml(MESH_FILE, errors)
    if not readable:
        return "", None, False            # R5 cannot run; the other files are still checked
    m = {} if m is None else m
    if not isinstance(m, dict):
        errors.append("mesh.yaml: R5 the file must contain `mesh:`, `cross_mesh_reads:` and `groups:`, each at the start of a line")
        return "", None, False
    mesh = str(m.get("mesh") or "").strip().upper()
    cross = bool(m.get("cross_mesh_reads", False))
    if not mesh:
        warnings.append("mesh.yaml: mesh not set: skeleton mode, R5 mesh checks skipped (run tools/new_mesh.py)")
        return "", None, cross
    if mesh not in MESHES:
        errors.append(f"mesh.yaml: R5 mesh {mesh!r} must be one of {', '.join(MESHES)}")
        return "", None, cross
    groups, tracks = set(), {}
    before = len(errors)
    listed = entries(errors, "mesh.yaml", "R5", m, "groups", '"id: ..." + "track: ..."')
    misshapen = len(errors) > before      # the list of pairs is incomplete: no plan WARN, no "not a group" errors
    for k, g in listed:
        gid, track = str(g.get("id", "")), str(g.get("track", ""))
        if not GROUP_ID.match(gid) or not gid.startswith(f"{mesh.lower()}_"):
            errors.append(f"mesh.yaml: R5 groups[{k}] id {gid!r} must be {mesh.lower()}_<slug> (lowercase, digits, underscore)")
        if gid in groups:
            errors.append(f"mesh.yaml: R5 groups[{k}] id {gid!r} listed twice")
        if track not in EXPECTED_TRACKS:
            errors.append(f"mesh.yaml: R5 groups[{k}] track {track!r} must be platform, governance or domain")
        groups.add(gid)
        tracks[track] = tracks.get(track, 0) + 1
    if groups and not misshapen and any(tracks.get(t, 0) != n for t, n in EXPECTED_TRACKS.items()):
        warnings.append(f"mesh.yaml: mesh {mesh} has {dict(sorted(tracks.items()))}, the plan is 1 platform + 1 governance + 3 domain pairs")
    return mesh, (None if misshapen else groups or None), cross


def check_group(errors, rel, gid, mesh, groups, what):
    """R5: a folder or access file must belong to this mesh."""
    if not mesh:
        return
    if re.match(r"^[a-z]_", gid) and not gid.startswith(f"{mesh.lower()}_"):
        errors.append(f"{rel}: R5 {what} {gid!r} belongs to mesh {gid[0].upper()}, this registry is mesh {mesh}")
    elif groups is not None and gid not in groups:
        errors.append(f"{rel}: R5 {what} {gid!r} is not a group of mesh {mesh} (mesh.yaml groups)")


def custom(c, *keys):
    """Value of the first customProperties[property in keys] as a string ('' if absent)."""
    cps = c.get("customProperties")
    return next((str(cp.get("value") or "").strip() for cp in (cps if isinstance(cps, list) else [])
                 if isinstance(cp, dict) and cp.get("property") in keys), "")


def wrong_shape(e):
    """Schema error where a list or a block of fields is expected or found at the wrong place: the policy checks would
    crash on it. A wrong simple value (version: 1.0 without quotes) is not one: the other checks still run."""
    want = e.validator_value if isinstance(e.validator_value, list) else [e.validator_value]
    return e.validator == "type" and ("array" in want or "object" in want or isinstance(e.instance, (list, dict)))


def check_size(errors, rel, c):
    """GP-9: every schema object (output port table) declares size_mb <= MAX_SIZE_MB; > PARTITION_FROM_MB => partitioned."""
    objs = [o for o in (c.get("schema") or []) if isinstance(o, dict)]
    top = custom(c, SIZE_KEY)
    if not objs:
        errors.append(f"{rel}: GP-9 no schema object: declare each output port table with customProperties "
                      f"'{SIZE_KEY}' (expected size in MB, <= {MAX_SIZE_MB})")
        return
    for o in objs:
        raw = custom(o, SIZE_KEY) or top
        name = o.get("name")
        if not raw:
            errors.append(f"{rel}: GP-9 table {name}: customProperties must contain '{SIZE_KEY}' (expected size in MB, "
                          f"<= {MAX_SIZE_MB}; on the schema object or at the top level of the contract)")
            continue
        try:
            mb = float(raw)
        except ValueError:
            errors.append(f"{rel}: GP-9 table {name}: {SIZE_KEY} {raw!r} must be a number of MB")
            continue
        if not 0 < mb <= MAX_SIZE_MB:
            errors.append(f"{rel}: GP-9 table {name}: {SIZE_KEY} {raw} must be > 0 and <= {MAX_SIZE_MB}: BigQuery holds "
                          f"only aggregated output ports (shared budget, BRIEF §4.4); aggregate more or keep it on DuckDB")
        elif mb > PARTITION_FROM_MB and not any(p.get("partitioned") is True for p in (o.get("properties") or [])):
            errors.append(f"{rel}: GP-9 table {name}: {SIZE_KEY} {raw} > {PARTITION_FROM_MB}: partition it by date "
                          f"(set `partitioned: true` on its date column)")


def main() -> int:
    errors, warnings, ids, products, shared_refs = [], [], {}, set(), []
    licences, upstreams = {}, []
    mesh, groups, cross_mesh = load_mesh(errors, warnings)
    label = f"mesh {mesh}" if mesh else "mesh.yaml to fix" if errors else "skeleton (no mesh)"
    validator = jsonschema.Draft201909Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    files = sorted((ROOT / "products").glob("*/*.odcs.yaml"))
    for f in files:
        rel = f.relative_to(ROOT)
        group = f.parent.name
        check_group(errors, rel, group, mesh, groups, "product folder")
        c, readable = load_yaml(f, errors)
        if not readable:
            continue
        r1 = sorted(validator.iter_errors(c), key=lambda e: [str(x) for x in e.absolute_path])
        errors += dict.fromkeys(          # the schema reports some errors several times: one line each
            f"{rel}: R1/GP-1 ODCS v3.2.0: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:200]}" for e in r1)
        if any(map(wrong_shape, r1)):
            doc = c if isinstance(c, dict) else {}
            name = doc.get("name") if isinstance(doc.get("name"), str) else f.name.removesuffix(".odcs.yaml")
            products.add(f"{group}/{name}")
            licences[f"{group}/{name}"] = custom(doc, "licence")
            warnings.append(f"{rel}: wrong shape: fix the R1 errors first, the other checks of this contract are skipped until then")
            continue
        name = c.get("name")
        if f.name != f"{name}.odcs.yaml":
            errors.append(f"{rel}: R2 file name must be {name}.odcs.yaml")
        team = c.get("team") or {}
        if not isinstance(team, dict):    # plain text, or the old ODCS list of members (still valid for the schema)
            errors.append(f"{rel}: R2 `team` must be a block: `team:`, then `name: {group}` indented on the next line")
        elif team.get("name") != group:
            errors.append(f"{rel}: R2 team.name ({team.get('name')}) must equal the folder name ({group})")
        if c.get("id") in ids:
            errors.append(f"{rel}: R3 id {c.get('id')} already used by {ids[c.get('id')]}")
        ids[c.get("id")] = rel
        products.add(f"{group}/{name}")
        if not SEMVER.match(str(c.get("version", ""))):
            errors.append(f"{rel}: GP-4 version {c.get('version')!r} is not MAJOR.MINOR.PATCH")
        objs = c.get("schema") or []
        props = [p for o in objs for p in (o.get("properties") or [])]
        n_sql = sum(1 for o in objs for r in (o.get("quality") or []) if r.get("type") == "sql") + \
            sum(1 for p in props for r in (p.get("quality") or []) if r.get("type") == "sql")
        if len(c.get("slaProperties") or []) < 1 or n_sql < 2:
            errors.append(f"{rel}: GP-5 needs >= 1 SLA property and >= 2 sql quality rules (found {len(c.get('slaProperties') or [])} SLA, {n_sql} rules)")
        if not custom(c, "licence"):
            errors.append(f"{rel}: GP-6 customProperties must contain property 'licence' (source licence)")
        if not custom(c, "source"):
            errors.append(f"{rel}: GP-6 customProperties must contain property 'source' (exact source file, dataset or "
                          f"endpoint; registry:<group>/<product> for upstream products)")
        check_size(errors, rel, c)
        licences[f"{group}/{name}"] = custom(c, "licence")
        upstreams += [(rel, custom(c, "licence"), u[len(REF_PREFIX):].rstrip(".,;)"))
                      for u in re.findall(rf"{REF_PREFIX}[a-z0-9_]+/[A-Za-z0-9_]+", custom(c, "source"))]
        for p in props:
            if str(p.get("classification", "")).lower() in PERSONAL:
                errors.append(f"{rel}: GP-7 column {p.get('name')} is classified {p.get('classification')}: no personal data in output ports")
            if SHARED_KEY_TAG in (p.get("tags") or []):
                defs = p.get("authoritativeDefinitions") or []
                refs = [str(d.get("url") or "") for d in defs if d.get("type") == "referenceData"]
                official = [d for d in defs if d.get("type") != "referenceData" and str(d.get("url", "")).startswith(("http://", "https://"))]
                if not refs and not official:
                    errors.append(f"{rel}: GP-3 shared key {p.get('name')} needs an authoritativeDefinitions entry: type referenceData + "
                                  f"url {REF_PREFIX}<group>/<product>, or an http(s) URL of an official identifier")
                for r in refs:
                    if not r.startswith(REF_PREFIX):
                        errors.append(f"{rel}: GP-3 shared key {p.get('name')}: referenceData url {r!r} must be {REF_PREFIX}<group>/<product>")
                    else:
                        shared_refs.append((rel, p.get("name"), r[len(REF_PREFIX):]))
    for rel, col, prod in shared_refs:        # checked once every product of the registry is known
        if prod not in products:
            errors.append(f"{rel}: GP-3 shared key {col}: reference product {prod!r} does not exist in products/")
    for rel, lic, up in upstreams:            # GP-6 share-alike: derived from an ODbL product of the registry => ODbL
        if up not in products:
            errors.append(f"{rel}: GP-6 source names {REF_PREFIX}{up}, which does not exist in products/")
        elif "odbl" in licences[up].lower() and "odbl" not in lic.lower():
            errors.append(f"{rel}: GP-6 derived from {up} (ODbL): its licence must say ODbL too (share-alike)")
    for f in sorted((ROOT / "access").glob("*.yaml")):
        rel, consumer = f.relative_to(ROOT), f.stem
        if consumer.startswith("_"):
            continue                      # _example.yaml
        check_group(errors, rel, consumer, mesh, groups, "access file of group")
        doc, readable = load_yaml(f, errors)
        if not readable:
            continue
        doc = {} if doc is None else doc
        if not isinstance(doc, dict):
            errors.append(f"{rel}: R4 the file must start with `reads:`, then one entry per product (copy access/_example.yaml)")
            continue
        for k, entry in entries(errors, rel, "R4", doc, "reads", '"product: <group>/<name>" + "use_case: ..."'):
            prod = str(entry.get("product") or "")
            other = str(entry.get("mesh") or "").strip().upper()
            if mesh and other and other != mesh:
                if not cross_mesh:
                    errors.append(f"{rel}: R5 reads[{k}] {prod} is in mesh {other}: cross-mesh consumption is not allowed "
                                  f"(cross_mesh_reads: false in mesh.yaml)")
                else:
                    warnings.append(f"{rel}: reads[{k}] {prod} is in mesh {other}: allowed, checked in the other registry")
                if not entry.get("use_case"):
                    errors.append(f"{rel}: R4 reads[{k}] needs a use_case")
                continue
            if prod not in products:
                errors.append(f"{rel}: R4 reads[{k}] product {prod!r} does not exist in products/ (format <group>/<name>)")
            elif prod.split("/")[0] == consumer:
                errors.append(f"{rel}: R4 reads[{k}] {prod}: a group does not request access to its own product")
            if not entry.get("use_case"):
                errors.append(f"{rel}: R4 reads[{k}] needs a use_case")
    # R6 council minutes (BRIEF §5, templates/COUNCIL-KIT.md): councils/YYYY-MM-DD.md, three headings, cited ADRs exist
    adrs = {m.group(1) for f in (ROOT / "decisions").glob("ADR-*.md") if (m := re.match(r"(ADR-\d{3})", f.name))}
    minutes = [f for f in sorted((ROOT / "councils").glob("*.md")) if f.name != "README.md" and not f.name.startswith("_")]
    for f in minutes:
        rel = f.relative_to(ROOT)
        if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(-\d)?\.md", f.name):
            errors.append(f"{rel}: R6 council minutes must be named YYYY-MM-DD.md (copy councils/_TEMPLATE.md)")
        text = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S)   # examples of the template
        for heading in ("## Attendance", "## Round", "## Decisions"):
            if not re.search(rf"^{heading}\s*$", text, re.M):
                errors.append(f"{rel}: R6 council minutes need the heading '{heading}' (see councils/_TEMPLATE.md)")
        for adr in sorted(set(re.findall(r"ADR-\d{3}", text)) - adrs):
            errors.append(f"{rel}: R6 {adr} is cited but decisions/{adr}-*.md does not exist")
    print(f"{label}: {len(files)} contract(s), {len(list((ROOT / 'access').glob('*.yaml')))} access file(s), "
          f"{len(minutes)} council minutes checked")
    for w in warnings:
        print("WARN", w)
    for e in errors:
        print("ERROR", e)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
