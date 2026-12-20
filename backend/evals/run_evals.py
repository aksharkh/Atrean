"""Runs every eval question through the agent in two configurations and writes a comparison.

Run from the backend folder (this calls the Claude API and costs money):
    python -m evals.run_evals                      # both prompt versions, all questions
    python -m evals.run_evals --configs v2         # one version only
    python -m evals.run_evals --only q01,q04       # a few questions only
"""

import argparse
import json
from pathlib import Path

from app.agent import agent
from app.config import CLAUDE_MODEL
from evals.expected import OUTPUT_FILE, build_questions
from evals.grading import grade
from evals.report import Outcome, Run, write_reports

RESULTS_DIR = Path(__file__).parent / "results"


def run_config(prompt_version: str, model: str, questions: list[dict]) -> Run:
    """Ask every question with one prompt version and grade each answer."""
    outcomes = []
    for number, question in enumerate(questions, start=1):
        result = agent.ask(question["question"], model=model, prompt_version=prompt_version)
        verdict = grade(question, result)
        outcomes.append(Outcome(question, result, verdict))
        mark = "PASS" if verdict.passed else "FAIL"
        print(f"  [{prompt_version}] {number:>2}/{len(questions)} {question['id']} {mark}  "
              f"{result.latency_ms / 1000:5.1f}s  ${result.cost_usd:.4f}  {verdict.detail}")
    return Run(name=prompt_version, model=model, prompt_version=prompt_version, outcomes=outcomes)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Ask My Portfolio evals.")
    parser.add_argument("--configs", default="v1,v2", help="Prompt versions to compare, comma separated.")
    parser.add_argument("--only", default="", help="Question ids to run, comma separated (default: all).")
    parser.add_argument("--model", default=CLAUDE_MODEL, help="Claude model id.")
    args = parser.parse_args()

    # Work out the expected answers fresh from the CSVs, and save them for reference.
    questions = build_questions()
    OUTPUT_FILE.write_text(json.dumps(questions, indent=2), encoding="utf-8")
    if args.only:
        wanted = set(args.only.split(","))
        questions = [q for q in questions if q["id"] in wanted]

    runs = []
    for prompt_version in args.configs.split(","):
        print(f"Running {len(questions)} questions with prompt {prompt_version} on {args.model}")
        runs.append(run_config(prompt_version, args.model, questions))

    # A run of a few questions goes to results/partial, so it never replaces the full report.
    report_path = write_reports(runs, RESULTS_DIR / "partial" if args.only else RESULTS_DIR)
    print()
    for run in runs:
        print(f"{run.name}: {run.passed()}/{len(run.outcomes)} correct, total cost ${run.total_cost():.2f}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
