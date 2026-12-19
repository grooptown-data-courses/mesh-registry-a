# products/

One folder per pair: `products/<group>/CHARTER.md` (the pair's charter, copied from `_template/CHARTER.md` in the
charter pull request) and `products/<group>/<product>.odcs.yaml` (ODCS v3.2.0 contract, one file per data product).
`<group>` is the pair id of `mesh.yaml` (e.g. `a_energy`, `a_governance`); the validator refuses a folder of another mesh
or of a group that is not listed (rule R5).

`_template/` holds the charter template (`CHARTER.md`, with a filled example in comments) and one **complete example
contract**, `energy_hourly.example.yaml` (every block filled, one comment per field, accepted by the CI once copied to
`products/a_energy/energy_hourly.odcs.yaml`). The CI ignores this folder. The registry starts **empty** otherwise: every contract in it belongs to a pair of the mesh. The shared reference data
(e.g. `zones`) is a product of the mesh's governance pair. When a product you need is late, build against a mock
generated from its contract (the mock generator comes with the project template).
