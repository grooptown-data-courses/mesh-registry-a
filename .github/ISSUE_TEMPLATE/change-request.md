---
name: Change request
about: Ask a producer to change a product, or announce a change to your consumers
title: "[change] <group>/<product>: <what>"
labels: change
---
<!-- EXAMPLE of a complete request (invented), title: [change] a_energy/energy_hourly: avg_consumption_mw renamed
**Product and current version:** `a_energy/energy_hourly` 1.2.0
**Change**: column `avg_consumption_mw` renamed to `consumption_mw_avg` (naming rule of the mesh), same meaning, same unit
**Breaking?** yes: 2.0.0; 1.2.0 stays `deprecated` until 16/02
**Consumers impacted**: a_air, a_health
**Planned date:** 09/02/2027
-->
**Product and current version:**
**Change** (column added / renamed / removed / meaning changed / SLA changed):
**Breaking?** Rename, removal or new meaning = new MAJOR version; the old version stays `deprecated` for the deprecation window voted by your council (default proposal GP-4: ≥ 7 days).
**Consumers impacted** (from `access/*.yaml`):
**Planned date:**
