# Mesh registry

The **shared Git repository of one data mesh** of the Data Mesh project: every pair of the mesh publishes the contracts
of its data products here, asks here to read the products of other pairs, and records here the decisions and the
minutes of the mesh council. A CI checks every pull request: **a pull request that breaks a rule cannot be merged.**

Each mesh (A, B, C) has its own registry, made from the same template. To try the CI before the project starts, run
it on your laptop (below).

## What is in it

```
products/<pair>/<name>.odcs.yaml   one data contract (ODCS v3.2.0) per output port; folder = your pair id, file name = contract name
products/_template/*.example.yaml  one complete contract, every field commented: copy it, then replace the values
products/<pair>/CHARTER.md         your pair's charter (copy products/_template/CHARTER.md): who owns what, rhythm, definition of done
access/<pair>.yaml                 the products your pair reads (merged = right given); access/_example.yaml shows the format
decisions/ADR-NNN-title.md         decision records of the council (copy ADR-000-template.md)
councils/YYYY-MM-DD.md             minutes of each council (copy _TEMPLATE.md); boards/ = the exported council board
policies/                          the global policies of the mesh (README) + extra checks policies/*.py by the governance pair
mesh.yaml                          which mesh this is (A, B or C) and its pairs: id + track (platform, governance, domain); no names
tools/validate_registry.py         the CI: the checks listed below
tools/selftest.py                  proves that each check fails on a bad example
tools/apply_access.py              gives the read rights written in access/ (run by the workflow grant-access after each merge)
SCORECARD.md                       the mesh scorecard, written by the governance pair (M3 and end of the project)
.github/                           the workflows `registry` (CI) and `grant-access` + issue templates: access request, change request, incident
```

**What is not in it:** code. The registry holds declarations only and keeps the CI the teacher gave it. Each product
lives in its own public repository **`mesh-<x>-data-product-<product>`** (`<x>` = the mesh letter, `<product>` = the
contract name in kebab case: contract `energy_hourly` → `mesh-a-data-product-energy-hourly`), and the shared CI, the
product template, the conventions and the onboarding guide of the platform pair live in **`mesh-<x>-platform`**
(governance code that does not fit here, if any: `mesh-<x>-governance`). These names are set by the teacher (brief §3.2).

Your **pair id** is `<mesh letter>_<slug>`, lowercase, for example `a_energy` or `c_governance`. It is also the stem
of your warehouse dataset (underscores, because BigQuery dataset names cannot contain hyphens).

## How to work with it

1. **Join the mesh (M0): your charter pull request** = your pair's entry in `mesh.yaml` (`id` + `track`, + `domain`
   when you know it; the file shows the finished list of 5 pairs in a comment) and `products/<your pair>/CHARTER.md`, copied from `products/_template/CHARTER.md` (one page:
   who owns what, meeting rhythm, definition of done, how you reach each other, how you decide inside the pair).
2. **Publish a contract (M1):** add `products/<your pair>/<name>.odcs.yaml`. Start from the complete example
   `products/_template/energy_hourly.example.yaml`; `team.name` must be your pair id and the file name must be the contract `name`.
3. **Read another pair's product:** open an *access request* issue, then a pull request on `access/<your pair>.yaml`
   that cites the issue. The **producer** (a student of the pair you want to read) approves it. After the merge you can
   read its BigQuery dataset within a few minutes (next section). You can build against a mock generated from the producer's contract until its real output
   port is live.
4. **Change a contract:** semantic versions; a breaking change is a new major version (open a *change request*).
5. **Council:** the governance pair merges the minutes `councils/YYYY-MM-DD.md` within 24 hours (council #1: by
   Sun 24/01, 23:59); a decision that changes a rule is an ADR in `decisions/`.
6. **Something broke:** open an *incident* issue.

**Every file you fill has a complete example**, in a comment or next to it: `mesh.yaml`, `access/_example.yaml`,
`products/_template/`, `councils/_TEMPLATE.md`, `decisions/ADR-000-template.md`, `policies/README.md` (a new rule with
its check and its bad example) and the issue templates. In Markdown files the examples are HTML comments: you see them
when you edit the file, not on the rendered page.

## Read rights: what happens after the merge of an access pull request

The workflow **`grant-access`** reads `mesh.yaml` and `access/*.yaml` and makes BigQuery match them: both students of the
consumer pair can read the dataset `grp_<producer pair>_out`. Nobody asks the teacher, and the platform pair has no special right.

- **Reviewer:** only the producer approves an access pull request. The `registry` check prints who will read what (step
  "Read rights after the merge").
- **Stop reading a product:** remove its entry by pull request; the right is removed too.
- **The right does not arrive?** Open **Actions > grant-access**, last run. `waiting` = a dataset does not exist yet: run it
  again later with **Run workflow**. `STOP` = a file to fix, the line says which one. `FAILED`, twice in a row = e-mail the teacher.
- It gives and removes **read** rights on output datasets only. No e-mail address is written in this repository or in the logs.

To see the plan on your laptop (no network, nothing changes):

```bash
python3 tools/apply_access.py
```

## Run the CI on your laptop before you push

```bash
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
python3 -m pip install -r tools/requirements.txt
python3 tools/validate_registry.py                  # "OK" and exit 0, or one line per error
python3 tools/selftest.py                           # optional: "SELFTEST OK"
```

**`git conflict markers left`?** Two pairs changed the same lines, often in `mesh.yaml`. Open the file at the line the
message gives, keep **both** entries, delete the three marker lines (`<<<<<<<`, `=======`, `>>>>>>>`), then run the CI again.

**`groups[2] ... must be "id: ..." + "track: ..."`?** An entry is written as plain text (`- a_energy`). Write
`- id: a_energy`, then `track: domain` on the next line, aligned with `id`. Entries count from 0: `groups[2]` is the third one.

**`wrong shape: fix the R1 errors first`?** A contract has plain text where a list or a block of fields is expected, for
example `properties: hour_utc`. The `R1` line gives the place: `schema/0/properties` is the `properties` of the first table.
Compare with `products/_template/energy_hourly.example.yaml`, fix it, then run the CI again: the other rules are checked then.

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
| GP-9 | **size**: every output port table declares its expected size in `customProperties` → `size_mb` (MB, at most **100**); a table above 10 MB is partitioned by date (`partitioned: true` on its date column). Why: BigQuery runs on the teacher's project with one daily budget shared by the whole class, so BigQuery holds only small, aggregated output ports |

**Declaring the size (GP-9).** ODCS v3.2.0 has no size field, so it is a custom property, on each table (schema
object) or once at the top level of the contract when it has one table:

```yaml
schema:
  - name: observations_daily
    customProperties:
      - property: size_mb
        value: 5            # expected size of this table in BigQuery, in MB (<= 100)
```

The governance pair owns the list of global policies (`policies/README.md`) and can add checks as `policies/*.py`
(each with a bad example that makes it fail); the CI runs them on every pull request. A check needs a Python package? Add
it to `policies/requirements.txt`. To compare with the contract on `main` (breaking changes), the CI has the full Git history.

## Rules of the repository

- `main` is protected: merge only through a pull request with the `registry` check green and one review.
- No personal data anywhere: pair ids only, no names, e-mails or phone numbers (contracts, minutes, boards).
- Never commit a key, a password or a token. Credentials stay on your machine.
