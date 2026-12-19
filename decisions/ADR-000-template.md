# ADR-NNN: <title of the decision>

<!-- EXAMPLE of a complete record (invented, Mesh A): file decisions/ADR-004-deprecation-14-days.md. Write yours under the comment, then delete it.
Title of the file: ADR-004: a deprecated version stays available 14 days

- **Date:** 2027-02-02 · **Council meeting:** 2027-02-02 (#4) · **Status:** accepted
- **Proposed by:** a_governance · **Vote:** 4 for / 0 against / 0 abstain

Context: `energy_hourly` 2.0.0 renames a column; a_air and a_health read 1.x and work on the project only at weekends. The default of 7 days (GP-4) leaves them one weekend (issue #17).

Options:
1. Keep 7 days: the producer drops the old table sooner; a consumer who misses one weekend is broken.
2. 14 days: two weekends to migrate; the producer keeps two tables, 5 MB more.

Decision: option 2. An output port with `status: deprecated` stays readable at least 14 days after the new major version is merged.

Consequences: producers keep both tables for 14 days and open a change request on day 1; consumers change `version` in their access file before day 14; `policies/gp4_deprecation_days.py` fails a pull request that removes the old contract earlier.
-->

- **Date:** YYYY-MM-DD · **Council meeting:** <date> · **Status:** proposed | accepted | superseded by ADR-MMM
- **Proposed by:** <group> · **Vote:** <for / against / abstain>

## Context
What problem, which products and groups are affected, what forces the decision (link issues).

## Options
1. ... (pros / cons)
2. ...

## Decision
The option chosen and the rule as one sentence that can be checked.

## Consequences
What changes for producers and consumers, by when; which automated check enforces it (file in `policies/`).
