"""Credential-safe explanations for shared experiment failures."""

from __future__ import annotations


def failure_hint(category: str) -> str:
    """Use static guidance without incorporating external exception text."""
    hints = {
        "unreadable_experiment_config": "Provide an existing UTF-8 JSON experiment config; paths are relative to the project root.",
        "invalid_experiment_config_fields": "Check the experiment fields and nested sections in docs/EXPERIMENT_SYSTEM_PLAN.md; unknown fields are rejected.",
        "invalid_experiment_config_value": "Check the declared experiment choices and use JSON true/false for Boolean settings.",
        "invalid_experiment_config_path": "Use a nonempty file or directory path relative to the project root, or an absolute path.",
        "duplicate_experiment_config_field": "Remove repeated JSON keys; each experiment setting must have one value.",
        "unsupported_experiment_config_version": "Use experiment format_version 1.",
        "invalid_experiment_id": "Start experiment_id with a letter or digit; use only letters, digits, underscores and hyphens.",
        "invalid_experiment_packet_id": "Experiment packet IDs must start with a letter or digit and contain only letters, digits, underscores and hyphens.",
        "experiment_manifest_unavailable": "Select an existing JSON manifest or single-split CSV packet list.",
        "experiment_model_name_required": "Set model.name explicitly for Gemini or OpenRouter; local endpoint models come from their connection config.",
        "experiment_env_file_unavailable": "Provide an existing --env-file or use process environment credentials.",
        "invalid_case_concurrency": "Use an integer execution.concurrency between 1 and 64; the default is 1.",
        "concurrent_cases_require_chat_endpoint": "Use chat_endpoint or openrouter for concurrent cases; Gemini requires concurrency 1.",
        "concurrent_cases_require_supported_provider": "Use chat_endpoint or openrouter for concurrent cases; Gemini requires concurrency 1.",
        "concurrent_cases_require_supported_judge_provider": "A concurrent case's judge must also use chat_endpoint or openrouter.",
        "duplicate_batch_packet_id": "Select each packet ID once so concurrent cases have distinct output directories.",
        "case_worker_failed": "Inspect the case run and batch summary; new case dispatch stopped and active work was drained.",
        "experiment_output_exists": "Choose a new experiment_id or output_root; retained experiment outputs are never overwritten or resumed automatically.",
        "experiment_io_failure": "Check input and output file accessibility; the launcher did not expose external exception text.",
        "connection_refused": "The server or proxy refused the connection. Check endpoint and proxy settings before retrying.",
        "dns_failure": "Name resolution failed. Check DNS and proxy settings, then retry.",
        "tls_certificate_failure": "TLS certificate verification failed. Check certificate trust and proxy settings; keep TLS verification enabled.",
        "tls_failure": "The TLS handshake failed. Check TLS and proxy settings before retrying.",
        "timeout": "The request timed out. Check connectivity, retry later, or use the documented bounded timeout option.",
        "network_unreachable": "The network route is unreachable. Check network connectivity and proxy settings.",
        "transport_failure": "The request failed before an HTTP response. Check network connectivity and proxy settings.",
        "invalid_request": "The request or proxy configuration is invalid. Check the saved request and configuration without exposing credentials.",
        "missing_api_key": "Configure authentication for the selected model adapter through the process environment or an explicit --env-file.",
        "missing_model": "Configure stage model names or pass the documented model options explicitly.",
        "unknown_translation_system": "Select --translation-system: direct, direct_compiled or staged.",
        "connection_config_required": "Select explicit connection settings for chat_endpoint or an OpenRouter routing profile; local serving can export a ready endpoint connection.",
        "openrouter_stage_model_override_not_supported": "Use one OpenRouter model across enabled stages; separate stage model routing is not implemented.",
        "invalid_openrouter_routing": "Set an explicit provider.only list, boolean allow_fallbacks, and require_parameters true in the OpenRouter connection profile.",
        "invalid_connection_config": "Inspect the explicit connection file against the serving guide; unknown fields and inline credentials are not accepted.",
        "unsupported_generation_controls": "The selected adapter/connection does not support the requested controls. Select supported settings explicitly; no control was silently discarded.",
        "unsupported_endpoint_output_mode": "The connection does not declare this output mode. Configure a supported mode explicitly; no schema downgrade was attempted.",
        "output_limit_reached": "The combined reasoning/answer budget was exhausted. No technical retry is made. Inspect retained output and usage; reduce supported reasoning effort, raise the allowance within model/context limits, or split the task.",
        "invalid_transport_retry_policy": "Use retry: {max_attempts: 1, 2 or 3} in the connection profile.",
        "prompt_and_output_budget_exceed_context_no_truncation": "Prompt tokens plus output allowance exceed the configured endpoint context. Revise the experiment budget or serving capacity; the source was not truncated.",
        "prompt_exceeds_context_no_truncation": "The complete prompt leaves no output room in the endpoint context. Select a supported larger context or a smaller explicit task; the source was not truncated.",
        "remaining_context_budget_requires_endpoint_tokenization": "Use a chat_endpoint connection with tokenization and a declared context capacity, or choose a fixed integer output allowance.",
        "returned_model_identity_mismatch": "The endpoint returned a different model name. Check the selected connection and served alias before another run.",
        "incompatible_model_runtime": "Use a model runtime whose provider matches the run provider. Fixture runs use supplied data without a model runtime.",
        "missing_model_runtime": "Supply a configured model runtime or select an installed provider adapter.",
        "incompatible_run_modes": "Choose translation-only or standalone verbalization; these modes cannot be combined. Use run for translation followed by reconstruction.",
        "invalid_temperature": "Use a finite --temperature value from 0 to 2; the default is 1.0.",
        "invalid_max_output_tokens": "Use a positive integer output allowance, or model.max_output_tokens: remaining_context in a chat_endpoint experiment config. Other providers and the numeric CLI flag require an integer.",
        "missing_analysis_structure": "Translation requires prepared article/element membership in packet.analyses. Select a structured packet; current single-call profiles reuse data/development/single_call/manifests/retained_v23_five.json.",
        "observation_requires_translation_without_correction": "Observation requires a supported translation system and correction:false. It retains error-bearing cores as candidates, not accepted SRs.",
        "invalid_reference_corrections": "Use --reference-corrections 0 to disable correction, 1 for one attempt, or 2 for at most two attempts (default).",
        "invalid_reference_edits": "The proposed repair has invalid fields or exceeds the permitted edit scope. Inspect 02_translation/corrections/<attempt>/edits_validation.json and the raw response; no candidate was accepted.",
        "invalid_reference_edits_json": "The correction response could not be parsed as JSON edits. Inspect its response.txt and edits_validation.json; reconstruction did not run.",
        "empty_reference_correction": "The correction removed every statement and was rejected. Inspect the retained original and corrected cores; reconstruction did not run.",
        "correction_changed_unaffected_content": "Reference correction removed an existing ID/label or rewrote an unaffected record. Inspect its preservation report and retained attempts; reconstruction did not run.",
        "http_400": "The provider rejected the request. Check the saved request format and the model's support for the selected output mode.",
        "http_401": "The provider rejected authentication. Check the explicitly configured API credentials.",
        "http_403": "The provider denied this request. Check API/project access and the requested model's availability.",
        "http_429": "The provider rate or quota limit was reached. Check quota and retry later.",
        "invalid_representation": "Inspect run.json, 02_translation/validation.json (or 01_inputs/validation.json for an imported core), and 02_translation/corrections/<attempt>/validation.json. Each enabled correction is separately recorded; invalid output never enters the verbalizer.",
        "invalid_representation_json": "Inspect the retained stage raw output and validation report. The output could not be parsed as the required JSON core.",
    }
    if category in hints:
        return hints[category]
    if category.startswith("http_"):
        return "The provider returned an HTTP error. Inspect the saved request and configured API/model access; no fallback was attempted."
    return "Inspect failure.json and the retained stage artifacts, then correct the recorded input or configuration before rerunning."
