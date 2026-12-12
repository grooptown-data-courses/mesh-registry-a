# Mesh registry

The **shared Git repository of one data mesh** of the Data Mesh project: every pair of the mesh publishes the contracts
of its data products here, asks here to read the products of other pairs, and records here the decisions and the
minutes of the mesh council. A CI checks every pull request: **a pull request that breaks a rule cannot be merged.**

Each mesh (A, B, C) has its own registry, made from the same template. To try the CI before the project starts, run
it on your laptop (below).

## What is in it

```
products/<pair>/<name>.odcs.yaml   one data contract (ODCS v3.2.0) per output port; folder = your pair id, file name = contract name
products/<pair>/CHARTER.md         your pair's charter (copy products/_template/CHARTER.md): who owns what, rhythm, definition of done
access/<pair>.yaml                 the products your pair reads (merged = granted); access/_example.yaml shows the format
decisions/ADR-NNN-title.md         decision records of the council (copy ADR-000-template.md)
councils/YYYY-MM-DD.md             minutes of each council (copy _TEMPLATE.md); boards/ = the exported council board
policies/                          the global policies of the mesh (README) + extra checks policies/*.py by the governance pair
mesh.yaml                          which mesh this is (A, B or C) and its pairs: id + track (platform, governance, domain); no names
tools/validate_registry.py         the CI: the checks listed below
tools/selftest.py                  proves that each check fails on a bad example
.github/                           the CI workflow `registry` + issue templates: access request, change request, incident
```

Your **pair id** is `<mesh letter>_<slug>`, lowercase, for example `a_energy` or `c_governance`. It is also the stem
of your warehouse dataset (underscores, because BigQuery dataset names cannot contain hyphens).

## How to work with it

1. **Join the mesh (M0): your charter pull request** = your pair's line in `mesh.yaml` (`id` + `track`, + `domain`
   when you know it) and `products/<your pair>/CHARTER.md`, copied from `products/_template/CHARTER.md` (one page:
   who owns what, meeting rhythm, definition of done, how you reach each other, how you decide inside the pair).
2. **Publish a contract (M1):** add `products/<your pair>/<name>.odcs.yaml`. Start from the exemplar contract given
   with the project brief; `team.name` must be your pair id and the file name must be the contract `name`.
3. **Read another pair's product:** open an *access request* issue, then a pull request on `access/<your pair>.yaml`
   that cites the issue. You can build against a mock generated from the producer's contract until its real output
   port is live.
4. **Change a contract:** semantic versions; a breaking change is a new major version (open a *change request*).
5. **Council:** the governance pair merges the minutes `councils/YYYY-MM-DD.md` within 24 hours; a decision that
   changes a rule is an ADR in `decisions/`.
6. **Something broke:** open an *incident* issue.

## Run the CI on your laptop before you push

```bash
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
python3 -m pip install -r tools/requirements.txt
python3 tools/validate_registry.py                  # "OK" and exit 0, or one line per error
python3 tools/selftest.py                           # optional: "SELFTEST OK"
```

## The checks

| Rule | What the CI checks |
|---|---|
| R1 / GP-1 | every contract is valid against the official ODCS v3.2.0 JSON schema |
| R2 | file name = contract `name`; folder = `team.name` (a pair only publishes in its own folder) |
| R3 | contract ids are unique in the registry |
| R4 | every `access/` entry points to an existing product, and a pair does not request its own product |
| R5 | folders and access files belong to a pair of this mesh; reading a product of another mesh is refused unless `mesh.yaml` says `cross_mesh_reads: true` |
| R6 | council minutes: named `YYYY-MM-DD.md`, headings `## Attendance`, `## Round`, `## Decisions`, every cited `ADR-NNN` exists |
| GP-3 | a column tagged `shared-key` names its source: a reference product of the registry (`registry:<pair>/<product>`) or an official public identifier (http(s) URL) |
| GP-4 | version = `MAJOR.MINOR.PATCH` |
| GP-5 | at least 1 SLA property and 2 executable (`sql`) quality rules |
| GP-6 | `customProperties` give the exact `source` and its `licence`; a product derived from an ODbL product of the registry is itself ODbL (share-alike) |
| GP-7 | no column classified as personal data (`restricted`, `personal`, `pii`) |

The governance pair owns the list of global policies (`policies/README.md`) and can add checks as `policies/*.py`
(each with a bad example that makes it fail); the CI runs them on every pull request.

## Rules of the repository

- `main` is protected: merge only through a pull request with the `registry` check green and one review.
- No personal data anywhere: pair ids only, no names, e-mails or phone numbers (contracts, minutes, boards).
- Never commit a key, a password or a token. Credentials stay on your machine.
