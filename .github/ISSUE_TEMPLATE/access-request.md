---
name: Access request
about: Ask a producer for read access to one of its output ports
title: "[access] <consumer group> -> <producer group>/<product>"
labels: access
---
<!-- EXAMPLE of a complete request (invented), title: [access] a_air -> a_energy/energy_hourly
**Product**: `a_energy/energy_hourly`
**Version** you build on: `1.x`
**Use case**: is the air worse in the hours when a region uses more electricity? We compute one correlation per region and month.
**Columns you need**: `region_code`, `hour_utc`, `avg_consumption_mw` (not `n_points`)
**Until**: 19/02/2027
-->
**Product** (`<group>/<name>` as in `products/`):
**Version** you build on (e.g. `1.x`):
**Use case** (the question you answer, what you will compute):
**Columns you need** (data minimisation):
**Until** (end of project by default):

Producer: accept or refuse with a reason within 2 working days. Once accepted, the consumer opens a pull request that adds the entry to `access/<consumer>.yaml` (link it here) and the **producer approves that pull request**. After the merge, the workflow `grant-access` gives the read right in BigQuery by itself.
