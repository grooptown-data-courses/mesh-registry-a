# Council of Mesh <A|B|C>, YYYY-MM-DD (#N)

<!-- EXAMPLE (invented, Mesh A, file councils/2027-02-02.md). Each section below has its filled example in a comment like this one: write yours outside the comment, then delete the comments.
Title of the file: Council of Mesh A, 2027-02-02 (#4)

- **Chair + timer:** student-c, a_governance · **Minute-taker:** student-a, a_energy · **Slot:** online, 18:00–18:25
- **Agenda:** sent in the mesh channel on 2027-02-01 (link to the message)
- **Board:** link posted in the mesh channel only · exported to `councils/boards/2027-02-02.excalidraw` + `.png`

In the minutes of council #1 only, one more line:
- **Weekly slot and place:** every Tuesday, 18:00–18:25, online (link in the mesh channel)
-->

- **Chair + timer:** <student, governance pair> · **Minute-taker:** <delegate, pair id> · **Slot:** <in class / online / room>, <start>–<end>
- **Agenda:** sent in the mesh channel on <date> (link)
- **Board:** <excalidraw.com live-collaboration link of the mesh> · exported after the council to `councils/boards/YYYY-MM-DD.excalidraw` + `.png` (no personal data on the board; anyone with the link can open and edit it)
- **Weekly slot and place:** <day>, <start>–<end>, <online / room> (council #1 only: the charters point to this line; in the minutes of the other councils, delete it)

## Attendance
<!-- EXAMPLE (one row per pair of mesh.yaml, always 5 rows)
| Pair | Delegate | Present |
|---|---|---|
| a_platform | student-e | yes |
| a_governance | student-c | yes |
| a_energy | student-a | yes |
| a_air | student-g | no |
| a_health | student-i | yes |

Quorum (4 of 5 pairs): yes. Actions of the last council: a_platform published the onboarding page: done; a_air named the licence of its source: not done, moved to 09/02.
-->
| Pair | Delegate | Present |
|---|---|---|
| <x>_platform | | yes / no |
| <x>_governance | | yes / no |
| <x>_<domain1> | | yes / no |
| <x>_<domain2> | | yes / no |
| <x>_<domain3> | | yes / no |

Quorum (4 of 5 pairs): yes / no. Actions of the last council: <done / not done, one line each>.

## Round
One line per pair (2 min each): **done** · **blocked** · **need from whom, by when**.
<!-- EXAMPLE (5 lines, one per pair)
- a_platform: done: shared CI called by 4 repositories · blocked: nothing · need: a_health adds the workflow to its repository, by 05/02
- a_governance: done: check of the deprecation delay · blocked: nothing · need: a vote today on PR #18
- a_energy: done: `energy_hourly` 1.0.0 live · blocked: nothing · need: a_air reviews access PR #21, by 04/02
- a_air: absent, written note: done: mock of `air_daily` · blocked: source down since 31/01 · need: nothing
- a_health: done: contract 0.2.0 · blocked: no shared zone key · need: `zones` of a_governance, by 05/02
-->
- <x>_platform: …
- <x>_governance: …
- <x>_<domain1>: …
- <x>_<domain2>: …
- <x>_<domain3>: …

## Decisions
One line per point: issue or PR link · outcome (adopted / rejected / postponed) · vote (for / against / abstain, one vote per pair, adopted with 3 of 5) · ADR number if a rule or a standard changed (the ADR must exist in `decisions/`: the CI checks it).
<!-- EXAMPLE
- PR #18, a deprecated version stays 14 days instead of 7 · adopted · 4 / 0 / 0 · ADR-004
- Issue #20, a_health asks for a column `postcode` in `zones` · postponed to 09/02 · no vote
-->
- …

## Actions
<!-- EXAMPLE
| Who (pair) | What | By when |
|---|---|---|
| a_governance | publish `zones` 0.1.0 | 05/02 |
| a_air | snapshot of the source in its repository, incident #19 updated | 04/02 |
-->
| Who (pair) | What | By when |
|---|---|---|
| | | |

## Decided by the governance pair (only when the council could not agree)
<!-- EXAMPLE
Issue #20, column `postcode` in `zones`: 2 / 2 / 0, no majority, a_health blocked since 29/01 → a_governance decides: added in `zones` 1.1.0, because it breaks nobody. The next council may change it.
-->
None, or: issue · vote · what the governance pair decides and why.
