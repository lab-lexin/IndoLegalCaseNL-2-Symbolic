# Codex environment for Luna sectionizing

Inspected **26 October 2026, Asia/Jakarta** (25 October 2026 UTC). This is a dated
record of the local setup, not a setup script or a claim that every earlier batch
used these exact versions. Credentials and account identifiers are omitted.

The sectionizer uses a coordinating Codex session to assign one XML judgment to each
fresh worker. Workers propose source locations; local Python code resolves those
locations and assembles pending-review packets. It does not call the Luna API directly.

## Model and worker settings

These settings are specified by [coordinator.md](prompts/coordinator.md) and repeated in recent batches'
`batch.json` under `worker_settings_requested`:

| Setting | Recorded value |
| --- | --- |
| Worker model requested | `gpt-6-luna` |
| Reasoning effort requested | `high` |
| Conversation inheritance | `fork_turns="none"` |
| Assignment unit | One XML judgment per fresh worker |
| Maximum concurrent workers requested | Three, within available agent slots |
| Eligible work on continuation | Only `not_run` cases in the existing batch |
| Temperature, top-p and sampling seed | Not explicitly specified or recorded by this workflow |

The coordinator model is not fixed by the sectionizer prompt. The inspected user
configuration defaults to `gpt-6-luna` / `high`, while the current maintenance session's
turn record reports `gpt-6.1-sol` / `xhigh`. That maintenance-session observation does
not establish which coordinator model was used for every collection batch.

Saved worker records contain agent IDs and execution metadata, but the inspected
batches do not independently record each worker's resolved model/settings. Report the
Luna name above as **requested**, rather than as a verified immutable model release.
No dated model snapshot or model-weights revision is recorded.

## Software versions observed

| Component | Version or value | Evidence and relevance |
| --- | --- | --- |
| Codex client in the current session record | **0.164.0** | Local `session_meta.cli_version`; originator `codex-tui`, source `vscode` |
| Codex CLI resolved from terminal PATH | **0.163.0** | `codex --version`; matching local `@openai/codex` npm package |
| Python | **3.11.9** | `python --version`; also recorded in recent batch metadata |
| Windows | NT build **10.0.26300.9550**, AMD64 | Local registry build/UBR and Python architecture report |
| Windows PowerShell | **5.1.26100.9549**, Desktop | `$PSVersionTable` from `powershell` |
| Node.js | **22.14.0** | `node --version`; local npm tooling environment |
| npm | **10.9.2** | `npm --version`; local Codex package installation evidence |
| ripgrep | **15.2.0** | `rg --version`; file/text inspection utility |
| RTK | **0.42.0** | Observed agent-side command proxy; optional tooling, not a project prerequisite |

The two Codex versions describe different observed surfaces. Do not substitute the
terminal's PATH version for the recorded client version of an IDE/session, or infer
an IDE extension version from either number. A separate extension version was not
established from the inspected standard extension locations.

The Python preparation scripts use the standard library. The project's Python
requirement is `>=3.10`, with no declared runtime package dependencies. Node/npm and
the plugin inventory below are not dependencies of the deterministic packet builder.

Current project component versions are builder **0.9.0**, progress controller **1.1**,
frozen runtime **1.0**, batch-list generator **1.1.0**, and selection contract
**packet-selection-v4**. Existing batches retain their own versions: for example,
`theft_001/run_001` executes its archived builder **0.8.0**. Use that batch's metadata
and `01_inputs/code.zip` when describing its actual preparation code.

## Configuration and instruction sources

The inspected user configuration is `~/.codex/config.toml`. Relevant observed defaults:

```toml
model = "gpt-6-luna"
model_reasoning_effort = "high"

[features]
memories = true

[windows]
sandbox = "unelevated"
```

No project-specific `.codex/config.toml` was found in the project, its inspected
ancestors, or the sectionizer directory hierarchy. Relevant project/ancestor entries
in the user configuration are marked trusted.

The current session's turn record instead reports approval policy `never` and sandbox
policy `danger-full-access`. These are the observed effective settings of this
maintenance session, not independently verified permission settings for every worker.
Configuration layers and runtime overrides must be distinguished from user defaults;
see the [official configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).

Relevant instruction sources are the user/global AGENTS instructions, project
`AGENTS.md`, [coordinator.md](prompts/coordinator.md), [sectionizing.md](prompts/sectionizing.md), the selection
schema, and each saved `request.txt`. The current RTK instruction applies to commands
executed by the agent only. Commands presented to readers use ordinary CLI syntax;
installing RTK is not required to run the Python preparation scripts.

The global memory feature is enabled. Fresh parent-conversation inheritance is
requested, but the batch metadata does not establish whether a particular worker
retrieved memories or which other harness instructions it received. The saved task
request should not be described as the entire Codex system context.

## Plugins, MCP and skills

The sectionizer task does not require a domain plugin, external application connector,
or MCP server. Its required capabilities are local file/shell access and fresh-worker
orchestration. The following is an **environment inventory**, not evidence that these
plugins were invoked during extraction.

Versions come from cached `.codex-plugin/plugin.json` manifests. Local configuration
explicitly enables `canva@openai-curated` and `google-drive@openai-curated`. Separate
remote-cache entries contain newer versions of those names:

| Plugin | Local `openai-curated` cache / configuration | `openai-curated-remote` cached version |
| --- | --- | --- |
| Canva | 14.0.0; explicitly enabled | 17.0.1 |
| Google Drive | 0.1.15; explicitly enabled | 0.1.22 |
| GitHub | No explicit entry in inspected user config | 0.1.12-5f7cd798dc99 |
| Notion | No explicit entry in inspected user config | 3.0.2 |
| OpenAI Templates | No explicit entry in inspected user config | 0.1.1 |
| Plugin Management | No explicit entry in inspected user config | 0.1.0 |
| Sites | No explicit entry in inspected user config | 1.1.2 |
| Work Pets | No explicit entry in inspected user config | 0.1.6 |

Cache presence, explicit enablement and actual invocation are different observations.
This inspection does not determine which cached copy a historical worker loaded.
Plugin manifests and marketplace-qualified configuration names are described in the
[official plugin packaging documentation](https://developers.openai.com/plugins/build/plugins).

A separate stdio MCP server named `google-workspace` is configured, launching the
`google-workspace-mcp` npm package through `cmd.exe`. The npm execution cache contains
package version **2.3.6**. Its configured package name is unpinned, so that cached
version is not proof of the version used by a running server. This documentation
inspection did not start or invoke that server.

Local custom skills include Humanizer **2.8.2**, hatch-pet, jupyter-notebook and
ui-ux-pro-max. The latter three inspected skill frontmatters declare no semantic
version. The system skill bundle has local marker `10436c17968d409d`; that is a bundle
identifier, not a model or plugin version. The sectionizer prompt does not explicitly
require these custom skills. The OpenAI Docs skill was used to prepare this environment
record; that does not establish its use by the extraction workers.

## What this supports reporting

For the research method, report the fresh-worker protocol, requested model/effort,
client version associated with the relevant session, source and prompt artifacts,
and the batch's archived builder version. Describe RTK as an observed agent-side
wrapper if relevant. Do not list the cached plugins as required extraction components
without invocation evidence.

This file supplements the saved batch artifacts. Current `batch.json` records do not
automatically freeze the Codex client, plugin inventory or complete effective
configuration. Historical session headers/turn records should supply historical
client/model observations where available. No full worker-tool-history audit was
performed for this inventory, and no model snapshot identifier is available here.

## Refreshing the record

Run version queries from the same terminal/environment used for the experiment:

```powershell
codex --version
python --version
node --version
npm --version
rg --version
powershell -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'
```

For the session client, inspect `session_meta.cli_version` rather than relying solely
on PATH. Read plugin manifest `name`/`version` fields under `~/.codex/plugins/cache/`
and compare enablement with the user configuration. Copy only relevant non-secret
settings; do not copy authentication files, tokens or MCP credential values.
