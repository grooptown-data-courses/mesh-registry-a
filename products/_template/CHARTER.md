# Charter of pair `<pair id>` (Mesh <A/B/C>)

*Copy this file to `products/<pair id>/CHARTER.md` in your mesh registry and fill every `<...>`. One page is enough.
It is part of your charter pull request (with your entry in `mesh.yaml`), merged by Sun 24/01, 23:59.
Public repository: GitHub logins only, no e-mail, no phone number, no surname.*

<!-- Every section has a complete EXAMPLE in a comment (invented pair a_energy). Write yours outside the comments, then delete them. -->

## 1. Who we are
<!-- EXAMPLE
| | |
|---|---|
| Pair id | `a_energy` |
| Track | domain |
| Domain or service | electricity consumption of the French regions, hour by hour |
| Members (GitHub logins) | `@student-a`, `@student-b` |
| Council delegate until M2 | `@student-a` |
| Our repositories | `mesh-a-data-product-energy-hourly` (one per product; a platform pair: `mesh-a-platform`) |
-->
| | |
|---|---|
| Pair id | `<pair id>` (e.g. `a_energy`): your folder in `products/`, your access file, the stem of your datasets |
| Track | <domain / platform / governance> |
| Domain or service | <one line: the part of the world you own, or the service you run for your mesh> |
| Members (GitHub logins) | `@<login 1>`, `@<login 2>` (the trio of an odd class adds `, @<login 3>`) |
| Council delegate until M2 | `@<login>` (then you alternate) |
| Our repositories | `mesh-<x>-data-product-<product>`, one per product (platform pair: `mesh-<x>-platform`; governance pair, optional: `mesh-<x>-governance`); names set by the brief §3.2 |

## 2. Who owns what
Each item has **one owner** (the other reviews; in a trio, one of the two others). Change the rows to fit your track.
<!-- EXAMPLE
| Item | Owner | Reviewer |
|---|---|---|
| Ingestion of the source (regional eCO2mix file) | `@student-b` | `@student-a` |
| dbt models and tests | `@student-a` | `@student-b` |
| Contracts (ODCS) and their versions | `@student-a` | `@student-b` |
| Access requests and incidents (answer within 2 working days) | `@student-b` | `@student-a` |
| Dashboard / video / README | `@student-b` | `@student-a` |

Rows of a platform pair: template repository, shared CI, DAG factory, onboarding guide, mesh VM.
Rows of a governance pair: rules and their checks, catalog, council agenda and minutes, scorecard.
-->

| Item | Owner | Reviewer |
|---|---|---|
| Ingestion of the source(s) | `@<login>` | `@<login>` |
| dbt models and tests | `@<login>` | `@<login>` |
| Contracts (ODCS) and their versions | `@<login>` | `@<login>` |
| Access requests and incidents (answer within 2 working days) | `@<login>` | `@<login>` |
| Dashboard / video / README | `@<login>` | `@<login>` |

Both of you (all three in a trio) must be able to explain every part of the repositories, the others' parts too.

## 3. Meeting rhythm
<!-- EXAMPLE
- Pair check-in: 15 min every Monday and Thursday, 18:00, online; one hour together on Saturday morning before a milestone.
The mesh council line below has no blank: keep it as it is.
-->
- Pair check-in: <e.g. 15 min every Monday and Thursday, 18:00, online>.
- Mesh council: one of us attends every weekly council, at the slot written in the minutes of council #1 (`councils/`).
  Delegate: see §1; the other replaces them if needed. The delegate prepares "done · blocked · what we need from whom".

## 4. Definition of done (for any piece of work)
- [ ] merged through a pull request reviewed by the other member (in a trio: by one of the two others);
- [ ] tests and CI green (`make ci` in the product repository, `validate_registry.py` here);
- [ ] contract updated if the output port changed (breaking change = new major version);
- [ ] one line in `CONTRIBUTIONS.md` with the link.

## 5. How we reach each other
<!-- EXAMPLE
Our private chat, read every day; answer within 24 h on working days. The mesh reaches us in the mesh channel or by an issue with the label a_energy.
-->
<the channel you both read every day, e.g. a private chat; expected answer time, e.g. within 24 h on working days>.
Not here: no phone number or e-mail in this file.

## 6. How we decide inside the pair
<!-- EXAMPLE
The owner of an item decides on it after hearing the reviewer. Still not agreed: next check-in, 10 minutes, then the owner's choice. A choice that touches a consumer goes to the mesh council.
-->
<e.g. the owner of an item decides on it; a disagreement is settled in the next check-in; still stuck: ask the mesh
council, whose answer is final; a trio may also decide by 2 of 3.> If one of us stops working on the project, the other (or the others) tells the governance pair at
once (BRIEF §7).
