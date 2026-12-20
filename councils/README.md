# councils/: minutes of the mesh council

One file per council, `YYYY-MM-DD.md` (the date of the council), copied from `_TEMPLATE.md` and merged by PR
**within 24 h** by the governance pair. Only council #1 (Fri 22/01) has longer: **by Sun 24/01, 23:59**, like the
charter PRs. (Telecom 2027 Data Mesh project, BRIEF §5, `templates/COUNCIL-KIT.md` of the teacher kit.)
Councils #1–#3 are in class (22/01, 25/01, 26/01); #4–#6 are weekly, organised and chaired by the governance pair
(weeks of 01/02, 08/02, 15/02). Thibaut does not attend the weekly councils: your mesh decides, and these minutes are
the evidence read when the project is marked.

**Weekly slot and place:** written once, in the minutes of council #1 (`councils/2027-01-22.md`, line `Weekly slot and
place`). The pair charters point to it and do not copy it. If your mesh changes its slot for good, update that line by PR.

The registry CI (`tools/validate_registry.py`, rule R6) checks every `councils/*.md` except `README.md` and files
starting with `_`: the name is `YYYY-MM-DD.md` (a second council the same day: `YYYY-MM-DD-2.md`), the headings
`## Attendance`, `## Round` and `## Decisions` are present, and every `ADR-NNN` cited exists in `decisions/`.
Decisions that change a rule or a standard are written as ADRs in `decisions/`; the minutes only point to them.

**Board:** each mesh has one shared [Excalidraw](https://excalidraw.com) live board
(matching arrows, product map, open points), created by the governance pair at council #1; its link is the `Board:`
line of every minutes file. After each council the governance pair exports it (Excalidraw menu: save to disk, then
export image) into `councils/boards/YYYY-MM-DD.excalidraw` and `councils/boards/YYYY-MM-DD.png` (same date as the
minutes; R6 only checks `councils/*.md`, so the exports do not need headings). **Privacy:** no personal data on the
board (pair ids only, no e-mail, no phone), and a live link is open to whoever has it: share it only in the mesh
channel; if it leaks, start a new session and update the `Board:` line.
