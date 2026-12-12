# Charter of pair `<pair id>` (Mesh <A/B/C>)

*Copy this file to `products/<pair id>/CHARTER.md` in your mesh registry and fill every `<...>`. One page is enough.
It is part of your charter pull request (with your line in `mesh.yaml`), merged by Sun 24/01, 23:59.
Public repository: GitHub logins only, no e-mail, no phone number, no surname.*

## 1. Who we are
| | |
|---|---|
| Pair id | `<pair id>` (e.g. `a_energy`): your folder in `products/`, your access file, the stem of your datasets |
| Track | <domain / platform / governance> |
| Domain or service | <one line: the part of the world you own, or the service you run for your mesh> |
| Members (GitHub logins) | `@<login 1>`, `@<login 2>` |
| Council delegate until M2 | `@<login>` (then you alternate) |

## 2. Who owns what
Each item has **one owner** (the other reviews). Change the rows to fit your track.

| Item | Owner | Reviewer |
|---|---|---|
| Ingestion of the source(s) | `@<login>` | `@<login>` |
| dbt models and tests | `@<login>` | `@<login>` |
| Contracts (ODCS) and their versions | `@<login>` | `@<login>` |
| Access requests and incidents (answer within 2 working days) | `@<login>` | `@<login>` |
| Dashboard / video / report | `@<login>` | `@<login>` |

Both of you must be able to explain every part of the repositories, the other's part too.

## 3. Meeting rhythm
- Pair check-in: <e.g. 15 min every Monday and Thursday, 18:00, online>.
- Mesh council: the slot your mesh chose at council #1; the delegate prepares "done · blocked · what we need from whom".

## 4. Definition of done (for any piece of work)
- [ ] merged through a pull request reviewed by the other member;
- [ ] tests and CI green (`make ci` in the product repository, `validate_registry.py` here);
- [ ] contract updated if the output port changed (breaking change = new major version);
- [ ] one line in `CONTRIBUTIONS.md` with the link.

## 5. How we reach each other
<the channel you both read every day, e.g. a private chat; expected answer time, e.g. within 24 h on working days>.
Not here: no phone number or e-mail in this file.

## 6. How we decide inside the pair
<e.g. the owner of an item decides on it; a disagreement is settled in the next check-in; still stuck: ask the mesh
council, then Thibaut by e-mail.> If one of us stops working on the project, the other tells the governance pair at
once (BRIEF §7).
