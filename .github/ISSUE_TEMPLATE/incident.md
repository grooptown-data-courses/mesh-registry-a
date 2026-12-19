---
name: Incident
about: SLA breach, broken data, breaking change without a new major version
title: "[incident] <group>/<product>: <symptom>"
labels: incident
---
<!-- EXAMPLE of a complete incident (invented), title: [incident] a_energy/energy_hourly: no row since 07/02
**Product and version:** `a_energy/energy_hourly` 1.2.0
**What you observed**: `SELECT MAX(hour_utc) FROM energy_hourly` returns 2027-02-07 22:00 on 09/02 at 10:00
**Contract clause broken**: SLA `frequency` = 1 d
**Since when:** 08/02/2027, morning run
**Impact on your use case:** our daily chart stops on 07/02; we keep building on the mock
-->
**Product and version:**
**What you observed** (query, numbers, screenshot; never paste credentials):
**Contract clause broken** (quality rule, SLA property, schema):
**Since when:**
**Impact on your use case:**

Consumers: open an incident, do not patch silently on your side. Producer: acknowledge within 2 working days; the mesh council reviews open incidents at each weekly council (minutes in `councils/`). If the product is still broken, consumers keep building against the producer's contract-first mock (`templates/mock_from_contract.py`) and the council decides on ownership (BRIEF §7).
