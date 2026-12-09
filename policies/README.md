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
| GP-8 | Only output ports are consumed across groups | IAM grants by the teacher's script (not checkable here) |

**Add a check:** put a script `policies/<gp-id>_<name>.py` that exits 1 with a clear message on a bad contract; the CI runs every `policies/*.py`. Each new check must come with a bad example that makes it fail (show it at the council).
