# Global policies

Owned by the **governance group**, voted by the **mesh council** (one record per vote in `decisions/`).
Start from the proposal of the brief (§5). Already automated in `tools/validate_registry.py` (they run on every pull request):

| Id | Policy (proposal) | Automated check |
|---|---|---|
| GP-1 | Every output port has a contract valid against ODCS v3.2.0 | R1, JSON schema |
| GP-2 | Timestamps in UTC | **to write** (data check: the governance group) |
| GP-3 | Shared keys come from the governance reference data when one exists, otherwise from an official public identifier | contract side automated: a column tagged `shared-key` needs `authoritativeDefinitions` = `referenceData` + `registry:<group>/<product>` (must exist) or an http(s) official-id URL. Data side **to write**: referential SQL check (every key value exists in the reference product; e.g. the governance pair's `a_governance/zones`) |
| GP-4 | Semantic versioning; a breaking change = new major version, old one deprecated ≥ 7 days | version format only; the 7-day rule is **to write** |
| GP-5 | ≥ 1 freshness SLA and ≥ 2 executed quality rules | count of SLA properties and of `sql` quality rules |
| GP-6 | Every contract names its exact source (file, dataset or API endpoint; upstream products as `registry:<group>/<product>`) and the source licence; a product derived from ODbL data is published under ODbL (share-alike) | `customProperties` → `licence` and `source` both present; a product whose `source` names an ODbL product of the registry must say ODbL in its `licence`. Derivation from an ODbL **external** source is checked by reading the contract (not automatable) |
| GP-7 | No personal data in output ports | no column classified `restricted` / `personal` / `pii` |
| GP-8 | Only output ports are consumed across groups | read rights given only by the workflow `grant-access`, from `access/*.yaml` (not checkable in a contract) |
| GP-9 | **Size**: BigQuery holds only aggregated output ports, each table ≤ 100 MB, partitioned by date above 10 MB (the class shares one daily BigQuery budget on the teacher's project). Set by the teacher: a council may lower the limit, not raise it | `customProperties` → `size_mb` on every table (schema object) or once at the top level: a number, > 0 and ≤ 100; above 10 the table has a property with `partitioned: true` |

**Add a check:** put a script `policies/<gp-id>_<name>.py` that exits 1 with a clear message on a bad contract; the CI runs every `policies/*.py`. Each new check must come with a bad example that makes it fail (show it at the council).

## Complete example of a new rule (invented: replace it by yours)

A rule = three things in one pull request, plus its ADR in `decisions/` once the council has voted it.

1. Its row in the table above:

| Id | Policy (proposal) | Automated check |
|---|---|---|
| GP-10 | Every contract names a support channel | `policies/gp10_support_channel.py`: `support` has at least one entry with a `channel` |

2. Its check, `policies/gp10_support_channel.py` (no argument = every contract of the registry):

```python
# GP-10: every contract names a support channel. Usage: python policies/gp10_support_channel.py [contract.yaml ...]
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
files = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "products").glob("*/*.odcs.yaml"))
bad = 0
for f in files:
    contract = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    if not any((s or {}).get("channel") for s in contract.get("support") or []):
        print(f"ERROR {f.name}: GP-10 add `support:` with a `channel` (where consumers ask their questions)")
        bad += 1
print(f"GP-10: {len(files)} contract(s) checked, {bad} error(s)")
sys.exit(1 if bad else 0)
```

3. Its bad example, `policies/bad_examples/gp10_no_support.yaml` (only what the rule reads; the CI does not run it):

```yaml
name: energy_hourly
support: []        # nobody to ask: GP-10 must refuse it
```

Proof to show at the council: the first command must print the error (exit 1), the second must print 0 error (exit 0).

```bash
python policies/gp10_support_channel.py policies/bad_examples/gp10_no_support.yaml
python policies/gp10_support_channel.py
```
