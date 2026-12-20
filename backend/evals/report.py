"""Writes the eval results: results.md (tables to read) and results.json (every detail)."""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from statistics import median

from app.agent.agent import AgentResult
from evals.grading import Grade


@dataclass
class Outcome:
    """One question answered under one configuration, with its grade."""

    question: dict
    result: AgentResult
    grade: Grade


@dataclass
class Run:
    """All questions answered under one configuration (one model + one prompt version)."""

    name: str  # e.g. "v2"
    model: str
    prompt_version: str
    outcomes: list[Outcome]

    def passed(self) -> int:
        return sum(1 for outcome in self.outcomes if outcome.grade.passed)

    def accuracy(self) -> float:
        return self.passed() / len(self.outcomes)

    def latencies_s(self) -> list[float]:
        return [outcome.result.latency_ms / 1000 for outcome in self.outcomes]

    def total_cost(self) -> float:
        return sum(outcome.result.cost_usd for outcome in self.outcomes)


def summary_table(runs: list[Run]) -> list[str]:
    lines = [
        "| Config | Model | Prompt | Correct | Accuracy | Median latency | Max latency | Cost / question | Total cost |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for run in runs:
        count = len(run.outcomes)
        lines.append(
            f"| {run.name} | {run.model} | {run.prompt_version} | {run.passed()}/{count} | {run.accuracy():.0%} "
            f"| {median(run.latencies_s()):.1f} s | {max(run.latencies_s()):.1f} s "
            f"| ${run.total_cost() / count:.4f} | ${run.total_cost():.2f} |"
        )
    return lines


def per_question_table(runs: list[Run]) -> list[str]:
    header = "| Id | Kind | Question | " + " | ".join(f"{run.name} | {run.name} s | {run.name} $" for run in runs) + " |"
    divider = "|---|---|---|" + "---|---|---|" * len(runs)
    lines = [header, divider]
    for index, outcome in enumerate(runs[0].outcomes):
        question = outcome.question
        cells = []
        for run in runs:
            other = run.outcomes[index]
            mark = "✅" if other.grade.passed else "❌"
            cells.append(f"{mark} | {other.result.latency_ms / 1000:.1f} | {other.result.cost_usd:.4f}")
        lines.append(f"| {question['id']} | {question['kind']} | {question['question']} | " + " | ".join(cells) + " |")
    return lines


def failures(runs: list[Run]) -> list[str]:
    lines = []
    for run in runs:
        failed = [outcome for outcome in run.outcomes if not outcome.grade.passed]
        lines.append(f"### {run.name}: {len(failed)} failed")
        for outcome in failed:
            lines += [
                "",
                f"**{outcome.question['id']}** {outcome.question['question']}",
                f"- Expected: {outcome.question['expected']} ({outcome.grade.detail})",
                f"- Agent ({outcome.result.status}): {outcome.result.answer}",
                f"- SQL: `{' '.join(outcome.result.sql.split())}`" if outcome.result.sql else "- SQL: none",
            ]
        lines.append("")
    return lines


def write_reports(runs: list[Run], output_dir: Path) -> Path:
    """Write results.md and results.json into `output_dir`; return the path of results.md."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    markdown = [
        "# Eval results",
        "",
        f"Run on {stamp}. Rerun with `python -m evals.run_evals` from the backend folder.",
        "Numbers are graded against the SQL result rows, not the model's sentence.",
        "",
        "## Summary",
        "",
        *summary_table(runs),
        "",
        "## Per question",
        "",
        *per_question_table(runs),
        "",
        "## Failures",
        "",
        *failures(runs),
    ]
    markdown_path = output_dir / "results.md"
    markdown_path.write_text("\n".join(markdown), encoding="utf-8")

    details = [
        {
            "config": run.name,
            "model": run.model,
            "prompt_version": run.prompt_version,
            "outcomes": [
                {"question": o.question, "passed": o.grade.passed, "detail": o.grade.detail, "result": asdict(o.result)}
                for o in run.outcomes
            ],
        }
        for run in runs
    ]
    (output_dir / "results.json").write_text(json.dumps(details, indent=2, default=str), encoding="utf-8")
    return markdown_path
