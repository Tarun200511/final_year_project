# Replay & API Contract Fixtures

- `api_contract_v1.json` (`schema_version: 1.0.0`): Defines required keys, non-null invariants, expected primitive types, and `disallow_nan_inf: true` rules checked across ForensiX endpoints in `tests/test_phase12_stability.py`.
- Update `schema_version` only when intentionally changing public API response shapes, and keep existing keys backward compatible for the React UI.
