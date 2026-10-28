# Retired small-model pilots

This folder preserves the former `spo_legal/small_lm/` tree after the 28 October cleanup.
It is outside the active Python package and is not installed or supported as a current
execution route. Historical code and saved records can still name the former paths.

| Retained material | Former location | Current role |
| --- | --- | --- |
| `kaggle/` | `spo_legal/small_lm/kaggle/` | Earlier Kaggle pilot source and locally retained ignored work/environment artifacts. |
| `inference/` | `spo_legal/small_lm/inference/` | Earlier standalone request runner, combined profile, CLI and compatibility wrappers. |
| Root forwarding modules | `spo_legal/small_lm/*.py` | Source history for superseded commands. |
| `prepare_requests_exporter.py` | `spo_legal/execution/prepare_requests.py` | Direct-only prompt exporter used by the standalone pilot; no active consumer remains. |

The local directory move retained file bytes, including ignored Kaggle outputs.
Its old virtual environment is an archived artifact, not a relocated supported
installation. Frozen bundles and original run records were not regenerated or edited.
Inspect the corresponding Git revision and retained inputs for historical reproduction;
the compatibility imports in this source snapshot are not a promise of replay against
the current package.

Active code has one experiment route: `spo_legal.execution` calls a model adapter.
`spo_legal.serving` owns checkpoint acquisition, installation and server lifecycle.
Editable deployment, connection and generation settings are under project `configs/`.
See [the serving guide](../../spo_legal/serving/README.md).

The DGX inference workspace was not moved with this local code cleanup. Its existing
environment, downloaded weights, credentials and pilot records remain at their physical
location. The account's new `work/serving` path links to that workspace so the current
code reuses it without changing virtual-environment launchers or historical records.
New machines use an ordinary `work/serving/` directory instead.
