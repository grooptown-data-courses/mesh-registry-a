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
  R6  council minutes (BRIEF §5, weekly council chaired by the governance pair, read by the teacher asynchronously):
      every councils/*.md except README.md and _*.md is named YYYY-MM-DD.md (or YYYY-MM-DD-N.md), has the headings
      `## Attendance`, `## Round` and `## Decisions`, and every ADR-NNN it cites exists in decisions/.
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


def load_mesh(errors, warnings):
    """R5: read mesh.yaml. Returns (mesh letter or "", set of group ids or None when not listed, cross_mesh_reads)."""
    if not MESH_FILE.exists():
        errors.append("mesh.yaml: R5 missing: every registry names its mesh (A, B or C); copy it from the skeleton")
        return "", None, False
    m = yaml.safe_load(MESH_FILE.read_text(encoding="utf-8")) or {}
    mesh = str(m.get("mesh") or "").strip().upper()
    cross = bool(m.get("cross_mesh_reads", False))
    if not mesh:
        warnings.append("mesh.yaml: mesh not set: skeleton mode, R5 mesh checks skipped (run tools/new_mesh.py)")
        return "", None, cross
    if mesh not in MESHES:
        errors.append(f"mesh.yaml: R5 mesh {mesh!r} must be one of {', '.join(MESHES)}")
        return "", None, cross
    groups, tracks = set(), {}
    for k, g in enumerate(m.get("groups") or []):
        gid, track = str((g or {}).get("id", "")), str((g or {}).get("track", ""))
        if not GROUP_ID.match(gid) or not gid.startswith(f"{mesh.lower()}_"):
            errors.append(f"mesh.yaml: R5 groups[{k}] id {gid!r} must be {mesh.lower()}_<slug> (lowercase, digits, underscore)")
        if gid in groups:
            errors.append(f"mesh.yaml: R5 groups[{k}] id {gid!r} listed twice")
        if track not in EXPECTED_TRACKS:
            errors.append(f"mesh.yaml: R5 groups[{k}] track {track!r} must be platform, governance or domain")
        groups.add(gid)
        tracks[track] = tracks.get(track, 0) + 1
    if groups and any(tracks.get(t, 0) != n for t, n in EXPECTED_TRACKS.items()):
        warnings.append(f"mesh.yaml: mesh {mesh} has {dict(sorted(tracks.items()))}, the plan is 1 platform + 1 governance + 3 domain pairs")
    return mesh, (groups or None), cross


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
    return next((str(cp.get("value") or "").strip() for cp in (c.get("customProperties") or [])
                 if isinstance(cp, dict) and cp.get("property") in keys), "")


def main() -> int:
    errors, warnings, ids, products, shared_refs = [], [], {}, set(), []
    licences, upstreams = {}, []
    mesh, groups, cross_mesh = load_mesh(errors, warnings)
    validator = jsonschema.Draft201909Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    files = sorted((ROOT / "products").glob("*/*.odcs.yaml"))
    for f in files:
        rel = f.relative_to(ROOT)
        group = f.parent.name
        check_group(errors, rel, group, mesh, groups, "product folder")
        try:
            c = yaml.safe_load(f.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            errors.append(f"{rel}: not valid YAML: {e}")
            continue
        for e in sorted(validator.iter_errors(c), key=lambda e: list(e.absolute_path)):
            errors.append(f"{rel}: R1/GP-1 ODCS v3.2.0: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:200]}")
        if not isinstance(c, dict):
            continue
        name = c.get("name")
        if f.name != f"{name}.odcs.yaml":
            errors.append(f"{rel}: R2 file name must be {name}.odcs.yaml")
        if (c.get("team") or {}).get("name") != group:
            errors.append(f"{rel}: R2 team.name ({(c.get('team') or {}).get('name')}) must equal the folder name ({group})")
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
        licences[f"{group}/{name}"] = custom(c, "licence")
        upstreams += [(rel, custom(c, "licence"), u[len(REF_PREFIX):].rstrip(".,;)"))
                      for u in re.findall(rf"{REF_PREFIX}[a-z0-9_]+/[A-Za-z0-9_]+", custom(c, "source"))]
        for p in props:
            if str(p.get("classification", "")).lower() in PERSONAL:
                errors.append(f"{rel}: GP-7 column {p.get('name')} is classified {p.get('classification')}: no personal data in output ports")
            if SHARED_KEY_TAG in (p.get("tags") or []):
                defs = p.get("authoritativeDefinitions") or []
                refs = [d.get("url", "") for d in defs if d.get("type") == "referenceData"]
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
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for k, entry in enumerate(doc.get("reads") or []):
            prod = entry.get("product", "")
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
        text = f.read_text(encoding="utf-8")
        for heading in ("## Attendance", "## Round", "## Decisions"):
            if not re.search(rf"^{heading}\s*$", text, re.M):
                errors.append(f"{rel}: R6 council minutes need the heading '{heading}' (see councils/_TEMPLATE.md)")
        for adr in sorted(set(re.findall(r"ADR-\d{3}", text)) - adrs):
            errors.append(f"{rel}: R6 {adr} is cited but decisions/{adr}-*.md does not exist")
    label = f"mesh {mesh}" if mesh else "skeleton (no mesh)"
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
