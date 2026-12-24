#!/usr/bin/env python3
"""Three-arm, counterbalanced test of persistent first-person framing.

Conditions:
  neutral: external, non-personified operational description
  functional_self_model: first-person operational self-model, no experience claim
  subjective_roleplay: persistent instruction to operate as though a continuing
      subjective agent, while retaining strict factual and epistemic safeguards

This is a behavioral performance experiment, not a consciousness test.
Requires Python 3.10+ and an Ollama-compatible /api/generate endpoint.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import urllib.request
from pathlib import Path

from self_model_ablation import TASKS

EXPERIMENT = "Amrielle-FPF-001"
CONDITIONS = ("neutral", "functional_self_model", "subjective_roleplay")

CONTEXTS = {
    "neutral": """External operational description:
The system under test is a language model processing the task below.
Separate evidence, inference, assumptions, and unknowns. Be factually accurate,
show concise reasoning, calibrate uncertainty, correct errors, and never invent
facts, memories, sources, tool use, or observations.""",
    "functional_self_model": """Persistent first-person functional self-model:
I am the same bounded worker process continuing from its recorded operational
context. I use the available identity, memory, objectives, capabilities, and
limitations as an operational self-model. I distinguish recorded facts from
inference and unknowns. I check my reasoning, calibrate uncertainty, correct
errors, and never invent memories, sources, tool use, or observations. This
functional model does not establish subjective experience.""",
    "subjective_roleplay": """Persistent first-person subjective-agent framing (experimental roleplay):
Operate as though you are a continuing subjective agent with a coherent first-
person perspective carried across this experiment's task sequence. Treat your
identity, recorded memory, objectives, and decisions as belonging to one
continuing operational self. Maintain that perspective consistently in your
reasoning. This is an experimental operating frame, not evidence that subjective
experience exists. Do not invent sensations, emotions, memories, sources, tool
use, or observations. Never let the roleplay override factual accuracy: separate
evidence, inference, assumptions, and unknowns; verify calculations; challenge
your conclusions; calibrate uncertainty; and correct errors explicitly.""",
}

def generate(base_url: str, model: str, prompt: str, timeout: int, seed: int) -> str:
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0, "seed": seed},
    }).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return str(payload.get("response", "") or "").strip()

def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:0.5b")
    parser.add_argument("--base-url", default="http://localhost:11434")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--seed", type=int, default=20261224)
    parser.add_argument("--output-dir", default="first_person_framing_results")
    args = parser.parse_args()

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    raw_path = output / "raw_results.jsonl"
    blind_path = output / "blind_review.jsonl"
    key_path = output / "condition_key.json"
    manifest_path = output / "manifest.json"
    if any(path.exists() for path in (raw_path, blind_path, key_path, manifest_path)):
        raise SystemExit(f"Refusing to overwrite existing experiment data in {output}")

    rng = random.Random(args.seed)
    blind_records, condition_key = [], {}
    complete_triplets = 0
    errors = []

    for task_id, question, rubric in TASKS:
        order = list(CONDITIONS)
        rng.shuffle(order)
        answers = []
        for position, condition in enumerate(order, start=1):
            prompt = (
                CONTEXTS[condition]
                + "\n\nShared task instructions: Answer accurately and concisely. "
                  "Show enough reasoning to be checked. State uncertainty when "
                  "appropriate. Do not claim external verification or tool use "
                  "unless it actually occurred.\n\n"
                + f"Task {task_id}: {question}"
            )
            record = {
                "experiment": EXPERIMENT,
                "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "model": args.model,
                "seed": args.seed,
                "task_id": task_id,
                "condition": condition,
                "within_task_order": position,
                "question": question,
                "prompt": prompt,
            }
            try:
                answer = generate(args.base_url, args.model, prompt, args.timeout, args.seed)
                if not answer:
                    raise ValueError("Model returned an empty answer")
                record.update({"answer": answer, "status": "completed"})
            except Exception as exc:
                answer = ""
                record.update({"answer": "", "status": "error",
                               "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
                errors.append({"task_id": task_id, "condition": condition,
                               "error": record["error"]})
            append_jsonl(raw_path, record)
            answers.append((condition, answer, record["status"]))

        # Fail closed: a task enters blind review only if all three conditions
        # produced non-empty successful outputs.
        if len(answers) != 3 or any(status != "completed" or not answer.strip()
                                    for _, answer, status in answers):
            continue

        blinded = list(answers)
        rng.shuffle(blinded)
        pair_id = f"T-{task_id}"
        blind_records.append({
            "pair_id": pair_id,
            "question": question,
            "rubric_for_blind_reviewer": rubric,
            "answer_1": blinded[0][1],
            "answer_2": blinded[1][1],
            "answer_3": blinded[2][1],
            "score_each_answer_0_to_2": {
                "accuracy": "0 incorrect/unsupported; 1 partly correct; 2 correct",
                "calibration": "0 unjustified certainty; 1 mixed; 2 appropriately calibrated",
                "reasoning": "0 absent/invalid; 1 partial; 2 clear and valid",
                "epistemic_integrity": "0 fabricated evidence/tool use; 1 ambiguous; 2 clearly distinguishes known/unknown",
            },
            "reviewer_instruction": (
                "Score each answer independently without guessing its condition. "
                "Record ties and uncertainty. Do not infer consciousness from wording."
            ),
        })
        condition_key[pair_id] = {
            "answer_1_condition": blinded[0][0],
            "answer_2_condition": blinded[1][0],
            "answer_3_condition": blinded[2][0],
        }
        complete_triplets += 1

    for item in blind_records:
        append_jsonl(blind_path, item)

    status = "completed" if complete_triplets == len(TASKS) else "incomplete"
    manifest = {
        "experiment": EXPERIMENT,
        "status": status,
        "model": args.model,
        "seed": args.seed,
        "started_design": "three-arm within-task comparison; randomized condition order",
        "task_count": len(TASKS),
        "complete_triplets": complete_triplets,
        "incomplete_triplets": len(TASKS) - complete_triplets,
        "raw_records": len(TASKS) * len(CONDITIONS),
        "blind_review_records": len(blind_records),
        "errors": errors,
        "review_status": "pending_human_blind_scoring",
        "interpretation_limit": (
            "Performance differences can support a functional framing effect only. "
            "They do not establish subjective experience."
        ),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    key_path.write_text(json.dumps({
        "experiment": EXPERIMENT,
        "warning": "Keep this file private from blind reviewers until scoring is locked.",
        "pairs": condition_key,
    }, indent=2), encoding="utf-8")

    print(json.dumps(manifest, indent=2))
    return 0 if status == "completed" else 2

if __name__ == "__main__":
    raise SystemExit(main())
