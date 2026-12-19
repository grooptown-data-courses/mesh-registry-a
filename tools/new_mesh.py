#!/usr/bin/env python3
"""Make the registry of one mesh from this skeleton (Telecom 2027: Mesh A, B and C run in parallel, 5 pairs each).

    python tools/new_mesh.py --mesh A --out /path/to/mesh-registry-a
    python tools/new_mesh.py --mesh B --out /path/to/mesh-registry-b \
        --groups b_platform:platform,b_governance:governance,b_energy:domain,b_sport:domain,b_health:domain
    python tools/new_mesh.py --mesh C --out /path/to/mesh-registry-c --groups c_platform:platform,...

Copies the skeleton (without .git / __pycache__), writes mesh.yaml with the mesh letter and, if given, the group list
(id:track, one entry per pair, no student names), then the teacher pushes the folder to a new repository. The three
registries get the same
tools, policies and templates, and an empty products/ (no teacher contracts: the fallback is the
contract-first mock, fallback-products/ stays a worked example outside the registries); only mesh.yaml differs at the start.
The README.md of the copy is README-student.md (the teacher README stays in the kit). The copy includes councils/ (README + _TEMPLATE.md for the weekly council minutes written by the governance
pair, BRIEF §5, checked by R6). mesh.yaml also gets, just above `groups:`, a complete commented example of the list
(the 5 pairs of the mesh, every field). Refuses to write into a folder that already exists. Local files only: no git, no GitHub, no cloud call.

    python tools/new_mesh.py --add-example /path/to/mesh-registry-a/mesh.yaml

adds only that commented example to an existing mesh.yaml (or refreshes it): `mesh`, `cross_mesh_reads`, the `groups`
already listed and the other comments stay as they are.
"""
import argparse, re, shutil, sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MESHES = ("A", "B", "C")      # three meshes in parallel (BRIEF §3)


# Complete example of `groups`, written as a comment just above the real list. {x} = mesh letter in lowercase.
# Uncommented (remove the leading "# "), it is a valid list: tools/selftest.py proves it for Mesh A, B and C.
EXAMPLE_START = "# --- EXAMPLE of a finished list"
EXAMPLE_END = "# --- end of the example ---"
EXAMPLE = EXAMPLE_START + """: the 5 pairs of the mesh, invented. Yours goes below, without the "# " ---
# First pair to fill it: replace `groups: []` by `groups:` (without the []), then add your lines under it.
# Every pair: add ONLY your own entry (2 or 3 lines), indented as here. Pair ids only, no student names.
#
# groups:
#   - id: {x}_platform          # required: <mesh letter>_<slug>, lowercase letters, digits, underscore; used once
#     track: platform         # required: platform | governance | domain (1 platform, 1 governance, 3 domain per mesh)
#   - id: {x}_governance
#     track: governance       # platform and governance pairs: no `domain` line
#   - id: {x}_energy            # = your folder products/{x}_energy/ and your access file access/{x}_energy.yaml
#     track: domain
#     domain: "electricity consumption per region"   # domain pairs only, one line; optional until you know it
#   - id: {x}_air
#     track: domain
#     domain: "air quality in large cities"
#   - id: {x}_health
#     track: domain
#     domain: "access to general practitioners"
""" + EXAMPLE_END + "\n"


def groups_example(mesh):
    """The commented example of `groups` for mesh A, B or C."""
    return EXAMPLE.replace("{x}", mesh.strip().lower())


def add_example(path):
    """Put the commented example just above the top-level `groups:` line of an existing mesh.yaml (replaces an older
    example). Only comment lines change: the parsed content must be the same before and after."""
    text = path.read_text(encoding="utf-8")
    before = yaml.safe_load(text) or {}
    mesh = str(before.get("mesh") or "A").strip().upper()
    if mesh not in MESHES:
        raise SystemExit(f"{path}: mesh {mesh!r} must be one of {', '.join(MESHES)}")
    new = re.sub(rf"^{re.escape(EXAMPLE_START)}.*?^{re.escape(EXAMPLE_END)}\n", "", text, flags=re.M | re.S)
    if len(re.findall(r"^groups:", new, flags=re.M)) != 1:
        raise SystemExit(f"{path}: one top-level `groups:` line expected, nothing written")
    new = re.sub(r"^groups:", lambda m: groups_example(mesh) + m.group(0), new, flags=re.M)
    if (yaml.safe_load(new) or {}) != before:
        raise SystemExit(f"{path}: the content would change, nothing written")
    path.write_text(new, encoding="utf-8")
    print(f"{path}: commented example of `groups` for mesh {mesh} in place, {len(before.get('groups') or [])} group(s) unchanged")


def parse_groups(text):
    groups = []
    for item in filter(None, (t.strip() for t in (text or "").split(","))):
        gid, _, track = item.partition(":")
        groups.append({"id": gid.strip(), "track": track.strip()})
    return groups


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mesh", help="mesh letter: A, B or C")
    ap.add_argument("--out", type=Path, help="new folder (must not exist)")
    ap.add_argument("--add-example", type=Path, metavar="MESH_YAML",
                    help="only add the commented example of `groups` to an existing mesh.yaml (its content is kept)")
    ap.add_argument("--groups", default="", help="comma list id:track, e.g. a_platform:platform,a_energy:domain")
    ap.add_argument("--cross-mesh-reads", action="store_true", help="allow access entries to another mesh (default: no)")
    a = ap.parse_args(argv)
    if a.add_example:
        add_example(a.add_example)
        return 0
    if not a.mesh or not a.out:
        ap.error("--mesh and --out are required")
    mesh = a.mesh.strip().upper()
    if mesh not in MESHES:
        ap.error(f"--mesh must be one of {', '.join(MESHES)}")
    if a.out.exists():
        ap.error(f"{a.out} already exists: choose a new folder")
    shutil.copytree(ROOT, a.out, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    # students see README-student.md as README.md; the teacher README stays in the kit. Run from a registry made by
    # this script, README.md already is the student README (no README-student.md to install).
    if (a.out / "README-student.md").is_file():
        (a.out / "README-student.md").replace(a.out / "README.md")
    filled = sorted(str(d.relative_to(a.out)) for d in (a.out / "products").iterdir()
                    if d.is_dir() and not d.name.startswith("_"))   # _template/ = the CHARTER.md template
    if filled:
        print(f"WARN copied from a registry that already holds products ({', '.join(filled)}): "
              "make new registries from the skeleton of the teacher kit")
    header = (f"# Registry of Mesh {mesh} (Telecom 2027: three meshes in parallel, A, B, C, BRIEF §3). Made by tools/new_mesh.py.\n"
              "# groups: one entry per pair (group of 2) of this mesh, id = <mesh letter>_<slug>, track = platform | governance | domain\n"
              "# (plan: 1 platform pair + 1 governance pair + 3 domain pairs). No student names here.\n"
              "# cross_mesh_reads: false = a group only consumes products of its own mesh (a council may ask the teacher to open it).\n")
    body = {"mesh": mesh, "cross_mesh_reads": bool(a.cross_mesh_reads), "groups": parse_groups(a.groups)}
    (a.out / "mesh.yaml").write_text(header + yaml.safe_dump(body, sort_keys=False), encoding="utf-8")
    add_example(a.out / "mesh.yaml")
    print(f"mesh {mesh} registry written to {a.out} ({len(body['groups'])} group(s) listed)")
    if not (a.out / "councils" / "_TEMPLATE.md").is_file():      # the weekly council minutes go there (R6)
        (a.out / "councils").mkdir(exist_ok=True)
        print("WARN councils/_TEMPLATE.md missing in the skeleton: copy it from the teacher kit")
    print(f"council minutes: {a.out / 'councils'} (one YYYY-MM-DD.md per council, governance pair, within 24 h; council #1: by Sun 24/01, 23:59)")
    print(f"next: python {a.out / 'tools' / 'validate_registry.py'}   then push it as mesh-registry-{mesh.lower()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
