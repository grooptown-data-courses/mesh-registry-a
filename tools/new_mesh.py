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
pair, BRIEF §5, checked by R6). Refuses to write into a folder that already exists. Local files only: no git, no GitHub, no cloud call.
"""
import argparse, shutil, sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MESHES = ("A", "B", "C")      # three meshes in parallel (BRIEF §3)


def parse_groups(text):
    groups = []
    for item in filter(None, (t.strip() for t in (text or "").split(","))):
        gid, _, track = item.partition(":")
        groups.append({"id": gid.strip(), "track": track.strip()})
    return groups


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mesh", required=True, help="mesh letter: A, B or C")
    ap.add_argument("--out", required=True, type=Path, help="new folder (must not exist)")
    ap.add_argument("--groups", default="", help="comma list id:track, e.g. a_platform:platform,a_energy:domain")
    ap.add_argument("--cross-mesh-reads", action="store_true", help="allow access entries to another mesh (default: no)")
    a = ap.parse_args(argv)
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
    print(f"mesh {mesh} registry written to {a.out} ({len(body['groups'])} group(s) listed)")
    if not (a.out / "councils" / "_TEMPLATE.md").is_file():      # the weekly council minutes go there (R6)
        (a.out / "councils").mkdir(exist_ok=True)
        print("WARN councils/_TEMPLATE.md missing in the skeleton: copy it from the teacher kit")
    print(f"council minutes: {a.out / 'councils'} (one YYYY-MM-DD.md per council, governance pair, within 24 h)")
    print(f"next: python {a.out / 'tools' / 'validate_registry.py'}   then push it as mesh-registry-{mesh.lower()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
