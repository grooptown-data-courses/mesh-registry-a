---
name: Incident
about: SLA breach, broken data, breaking change without a new major version
title: "[incident] <group>/<product>: <symptom>"
labels: incident
---
**Product and version:**
**What you observed** (query, numbers, screenshot; never paste credentials):
**Contract clause broken** (quality rule, SLA property, schema):
**Since when:**
**Impact on your use case:**

Consumers: open an incident, do not patch silently on your side. Producer: acknowledge within 2 working days; the mesh council reviews open incidents at each weekly council (minutes in `councils/`). If the product is still broken, consumers keep building against the producer's contract-first mock (`templates/mock_from_contract.py`) and the council decides on ownership (BRIEF §7).
