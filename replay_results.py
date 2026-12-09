"""Regrade the published synthetic trials with the standalone benchmark grader."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

from referral_recover.grader import grade


ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def read_table(filename):
    with (RESULTS / filename).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def replay():
    tasks = {p.stem: json.loads(p.read_text()) for p in (ROOT / "tasks/eval").glob("*.json")}
    systems = read_table("systems.csv")
    counts = Counter()
    passes = Counter()
    seen = set()
    with gzip.open(RESULTS / "system_trials.jsonl.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            task, system, trial = record["task_id"], record["system"], record["trial"]
            key = (task, system, trial)
            if key in seen:
                raise ValueError(f"Duplicate trial {key}")
            seen.add(key)
            actual = grade(tasks[task], record["final_state"], record["actions"], record["runtime"])
            if actual != record["published_grade"]:
                raise ValueError(f"Grade differs for {key}")
            counts[task, system] += 1
            passes[task, system] += int(actual["success"])

    expected = set()
    per_task = {row["task"]: row for row in read_table("tasks.csv")}
    if set(per_task) != set(tasks):
        raise ValueError("Published task identifiers differ from the task specifications")
    for row in systems:
        system = row["system"]
        denominator = int(row["runs"])
        repetitions, remainder = divmod(denominator, len(tasks))
        if remainder or not repetitions:
            raise ValueError(f"Unequal or empty trial schedule for {system}")
        successes = 0
        for task in sorted(tasks):
            expected.update((task, system, trial) for trial in range(1, repetitions + 1))
            if counts[task, system] != repetitions or passes[task, system] / repetitions != float(per_task[task][system]):
                raise ValueError(f"Task rate differs for {task}, {system}")
            successes += passes[task, system]
        if successes != int(row["independent_successes"]):
            raise ValueError(f"System total differs for {system}")
        print(f"{system}: {successes}/{denominator}")
    if seen != expected:
        raise ValueError("Trial identifiers differ from the published schedule")
    print(f"Verified {len(seen)} grades: {sum(passes.values())} passed, {len(seen)-sum(passes.values())} failed.")


if __name__ == "__main__":
    replay()
