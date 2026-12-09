---
name: Access request
about: Ask a producer for read access to one of its output ports
title: "[access] <consumer group> -> <producer group>/<product>"
labels: access
---
**Product** (`<group>/<name>` as in `products/`):
**Version** you build on (e.g. `1.x`):
**Use case** (which of the 3 value use cases, what you will compute):
**Columns you need** (data minimisation):
**Until** (end of project by default):

Producer: accept or refuse with a reason within 2 working days. Once accepted, the consumer opens a pull request that adds the entry to `access/<consumer>.yaml` (link it here); the grant is applied by the teacher's script after the merge.
