"""Reprice saved pilot usage and forecast API budgets; never call a generation API.

Run from the project root with Python's standard library. Public pricing GETs are
the only network requests. Split files, packets and retained runs are read-only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().with_name("estimates.json")
DS = "deepseek/deepseek-v4.1-flash-1017"
MODELS = {
    "deepseek": (DS, "deepinfra/fp8"),
    "haiku": ("anthropic/claude-haiku-5.5", "anthropic"),
    "sonnet": ("anthropic/claude-sonnet-5.5", "anthropic"),
    "opus": ("anthropic/claude-opus-5.5", "anthropic"),
}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def characters(packet):
    return sum(
        len(p["text"])
        for field in ("passages", "context")
        for p in packet.get(field, [])
    )


def prices():
    result = {}
    for name, (model, tag) in MODELS.items():
        url = "https://openrouter.ai/api/v1/models/" + model + "/endpoints"
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)
        endpoint = next(e for e in data["data"]["endpoints"] if e["tag"] == tag)
        result[name] = {
            "model": model,
            "tag": tag,
            "url": url,
            "pricing": endpoint["pricing"],
        }
    return result


def pilots(folder):
    summary = read(folder / "summary.json")
    result = []
    for case in summary["cases"]:
        directory = folder / case["run_path"]
        run = read(directory / "run.json")
        result.append(
            {
                "packet_id": case["packet_id"],
                "status": case["status"],
                "source_characters": characters(
                    read(directory / "01_inputs/packet.json")
                ),
                "directory": directory.as_posix(),
                "prompt_versions": run.get("prompt_versions"),
                "stages": {
                    stage: {
                        "tokens": metadata["normalized_usage"],
                        "reported_cost": metadata.get("native_usage", {}).get("cost"),
                        "wall_seconds": metadata.get("wall_seconds"),
                        "upstream": metadata.get("upstream_provider"),
                    }
                    for stage, metadata in run["stages"].items()
                },
            }
        )
    return result


def line(points):
    (x0, y0), (x1, y1) = sorted(points)
    slope = (y1 - y0) / (x1 - x0)
    return {"intercept": y0 - slope * x0, "slope": slope}


def value(fit, size):
    return max(0.0, fit["intercept"] + fit["slope"] * size)


def cost(tokens, model, pricing, *, use_cache=False):
    rates = pricing[model]["pricing"]
    # Haiku's larger-prompt tier changes both input and output pricing.
    for override in rates.get("overrides", []):
        if tokens["input_tokens"] > override["min_prompt_tokens"]:
            rates = {**rates, **override}
    cached = tokens.get("cached_input_tokens", 0) if use_cache else 0
    cached = min(tokens["input_tokens"], max(0, cached or 0))
    # Reported output_tokens already includes thinking; do not add thinking twice.
    return (
        (tokens["input_tokens"] - cached) * float(rates["prompt"])
        + cached * float(rates.get("input_cache_read", rates["prompt"]))
        + tokens["output_tokens"] * float(rates["completion"])
    )


def main():
    pricing = prices()
    teacher = pilots(Path("runs/development/v20t2di_lo_unpack"))
    evaluation = pilots(Path("runs/development/v20t2_recon_ds_judge_haiku55"))
    previous = pilots(Path("runs/development/v18t2di_none"))
    all_probes = {
        "teacher": teacher,
        "evaluation": evaluation,
        "previous_no_reasoning": previous,
    }
    fits = {}
    for collection in (teacher, evaluation, previous):
        prefix = "previous/" if collection is previous else ""
        for stage in collection[0]["stages"]:
            fits[prefix + stage] = {
                key: line(
                    [
                        (
                            case["source_characters"],
                            case["stages"][stage]["tokens"][key],
                        )
                        for case in collection
                    ]
                )
                for key in ("input_tokens", "output_tokens", "thinking_tokens")
            }

    def predict(stage, size):
        return {key: value(fit, size) for key, fit in fits[stage].items()}

    teacher_stages = list(teacher[0]["stages"])
    split_sizes, split_facts = {}, {}
    for split in ("train", "validation", "test"):
        path = ROOT / "data/nl_packets/theft/v1/splits" / (split + ".csv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        sizes = [characters(read(row["packet_path"])) for row in rows]
        split_sizes[split] = sizes
        split_facts[split] = {
            "cases": len(sizes),
            "source_characters": sum(sizes),
            "mean_characters": mean(sizes),
            "min_characters": min(sizes),
            "max_characters": max(sizes),
            "outside_two_pilot_length_range": sum(
                not 4159 <= size <= 14095 for size in sizes
            ),
            "csv_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    def unit(size):
        prediction = {stage: predict(stage, size) for stage in teacher_stages}
        verbalizer = predict("verbalizer", size)
        judge = predict("evaluation_reconstruction", size)
        # Direct teacher has not been measured on these full packets. This is an
        # explicit proxy, not a fabricated observed result: 4K prompt allowance,
        # 3 source characters/token, and SR output equal to verbalizer input size.
        direct = {
            "input_tokens": 4096 + size / 3,
            "output_tokens": verbalizer["input_tokens"],
        }
        result = {
            "teacher_staged": sum(
                cost(tokens, "deepseek", pricing) for tokens in prediction.values()
            ),
            "teacher_direct_proxy": cost(direct, "deepseek", pricing),
            "previous_none_staged": sum(
                cost(predict("previous/" + stage, size), "deepseek", pricing)
                for stage in previous[0]["stages"]
            ),
            "verbalizer": cost(verbalizer, "deepseek", pricing),
            "staged_input_tokens": sum(
                tokens["input_tokens"] for tokens in prediction.values()
            ),
            "staged_output_tokens": sum(
                tokens["output_tokens"] for tokens in prediction.values()
            ),
            "staged_thinking_tokens": sum(
                tokens["thinking_tokens"] for tokens in prediction.values()
            ),
        }
        for name in MODELS:
            result["verbalizer_" + name] = cost(verbalizer, name, pricing)
            result["judge_" + name] = cost(judge, name, pricing)
            result["evaluation_" + name] = (
                result["verbalizer"] + result["judge_" + name]
            )
        for verbalizer_name in MODELS:
            for judge_name in MODELS:
                result["evaluation_" + verbalizer_name + "_" + judge_name] = (
                    result["verbalizer_" + verbalizer_name]
                    + result["judge_" + judge_name]
                )
        return result

    cohorts = {}
    for name, sizes in split_sizes.items():
        units = [unit(size) for size in sizes]
        cohorts[name] = {key: sum(row[key] for row in units) for key in units[0]}
    # A 100-case scenario uses 100 times the full held-out mean. No actual subset
    # is selected and no split files are changed by this calculator.
    for split in ("validation", "test"):
        cohorts[split + "_100"] = {
            key: amount * 100 / split_facts[split]["cases"]
            for key, amount in cohorts[split].items()
        }

    scenarios = []
    for validation_n, test_n in ((221, 221), (221, 100), (100, 100)):
        v = cohorts["validation" if validation_n == 221 else "validation_100"]
        t = cohorts["test" if test_n == 221 else "test_100"]
        train = cohorts["train"]
        target_n = split_facts["train"]["cases"] + validation_n
        for conditions, teacher_directs, teacher_stageds, slm_calls in (
            (7, 1, 1, 5),
            (9, 0, 0, 25),
            (11, 1, 1, 25),
            (21, 2, 2, 49),
            (22, 2, 2, 50),
        ):
            for verbalizer, judge in ((v, j) for v in MODELS for j in MODELS):
                evaluation_key = "evaluation_" + verbalizer + "_" + judge
                data = train["teacher_staged"] + v["teacher_staged"]
                screening = train[evaluation_key] + v[evaluation_key]
                selection = 3 * v[evaluation_key]  # two checkpoints + untuned baseline
                final_translation = (
                    teacher_directs * t["teacher_direct_proxy"]
                    + teacher_stageds * t["teacher_staged"]
                )
                final_eval = conditions * t[evaluation_key]
                base = data + selection + final_translation + final_eval
                deepseek_portion = data + final_translation
                for cohort, repeats in ((train, 1), (v, 4), (t, conditions)):
                    if verbalizer == "deepseek":
                        deepseek_portion += repeats * cohort["verbalizer_deepseek"]
                    if judge == "deepseek":
                        deepseek_portion += repeats * cohort["judge_deepseek"]
                discount = float(pricing["deepseek"]["pricing"].get("discount", 0))
                scenarios.append(
                    {
                        "validation_n": validation_n,
                        "test_n": test_n,
                        "conditions": conditions,
                        "verbalizer": verbalizer,
                        "judge": judge,
                        "silver_teacher": data,
                        "optional_all_pair_screening": screening,
                        "checkpoint_evaluation_3_conditions": selection,
                        "test_teacher_translation_including_direct_proxy": final_translation,
                        "test_verbalization_and_judgment": final_eval,
                        "total_without_all_pair_screening": base,
                        "total_with_all_pair_screening": base + screening,
                        "planning_reserve_30pct_and_credit_fee_5_5pct": (
                            base + screening
                        )
                        * 1.30
                        * 1.055,
                        "deepseek_discount_removed_stress_with_screening": (
                            base
                            + screening
                            + deepseek_portion * (1 / (1 - discount) - 1)
                        ),
                        "external_calls_without_screening": 5 * target_n
                        + 6 * validation_n
                        + test_n
                        * (teacher_directs + 5 * teacher_stageds + 2 * conditions),
                        "external_calls_with_screening": 7 * target_n
                        + 6 * validation_n
                        + test_n
                        * (teacher_directs + 5 * teacher_stageds + 2 * conditions),
                        "test_local_slm_calls": slm_calls * test_n,
                    }
                )

    result = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "currency": "USD",
        "source_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "analysis/2026-11-10-llm-budget/calculate.py",
                "data/nl_packets/theft/v1/splits/summary.json",
                "runs/development/v20t2di_lo_unpack/summary.json",
                "runs/development/v20t2_recon_ds_judge_haiku55/summary.json",
                "runs/development/v18t2di_none/summary.json",
            )
        },
        "headline_conditions": 22,
        "headline_matrix": {
            "untuned_slms": "4 models x 2 pipelines x 2 prompt styles = 16",
            "teacher_comparison": "1 DeepSeek model x 2 pipelines x 2 prompt styles = 4",
            "tuned_student": "1 selected fine-tuned model x direct x 2 prompt styles = 2",
            "sft_training_jobs": 1,
            "checkpoint_selection": "2 shortlisted checkpoints + untuned baseline, one fixed direct prompt",
        },
        "project_root_relative": True,
        "pricing": pricing,
        "splits": split_facts,
        "pilots": all_probes,
        "token_fit_coefficients": fits,
        "cohort_projections": cohorts,
        "scenarios": scenarios,
        "optional_final_all_role_combinations": {
            "description": "All 4 verbalizers x 4 judges on all 22 x 221 outputs; reconstructions reused",
            "external_calls": 22 * 221 * (4 + 4 * 4),
            "cost": 22
            * (
                sum(cohorts["test"]["verbalizer_" + model] for model in MODELS)
                + 4 * sum(cohorts["test"]["judge_" + model] for model in MODELS)
            ),
        },
        "optional_slm_model_selection_on_validation": {
            "description": (
                "If the SLM is not preselected: 4 direct SLMs x 2 styles + 2 shortlisted checkpoints "
                "= 10 validation conditions, instead of the base 3; reuse the chosen untuned baseline."
            ),
            "additional_external_calls": 7 * 221 * 2,
            "additional_local_direct_requests": 7 * 221,
            "additional_cost_by_verbalizer_and_judge": {
                v + "+" + j: 7 * cohorts["validation"]["evaluation_" + v + "_" + j]
                for v in MODELS
                for j in MODELS
            },
        },
        "assumptions": [
            "Planning forecasts from two development cases, not validated population cost estimates.",
            "Affine per-stage token/character interpolation with nonnegative clipping; tails extrapolated.",
            "No input cache discount in forecasts; current routed rates snapshot may later change.",
            "Measured verbalizer v0.8/judge v0.1 are proxies for prepared v0.9/v0.2; new prompts unmeasured.",
            "Alternative models reuse measured role token sizes as a price-only sensitivity assumption.",
            "Zero/few-shot conditions use the same few-shot usage proxy; zero-shot outputs are unmeasured.",
            "One SR candidate; no data-generation/rejection retries; low reasoning only for teacher unpacking.",
            "One verbalizer and one judge call per structurally usable output; all outputs budgeted.",
            "Direct-teacher tokens are an explicit proxy; no matched direct-teacher trial exists.",
            "GPU time, training, electricity, human review, tax, FX and unreported prior charges excluded.",
            "30 percent reserve is a planning allowance, not a confidence interval or price guarantee.",
            "100-case alternatives are mean-cost scenarios; no dataset assignments or subsets changed.",
        ],
    }
    OUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("WROTE", OUT.relative_to(ROOT))
    for name, facts in split_facts.items():
        print("SPLIT", name, facts)
    for scenario in scenarios:
        if (
            scenario["conditions"] == 22
            and scenario["verbalizer"] == "deepseek"
            and scenario["judge"] in ("haiku", "sonnet", "opus")
        ):
            print("SCENARIO", json.dumps(scenario))


if __name__ == "__main__":
    main()
