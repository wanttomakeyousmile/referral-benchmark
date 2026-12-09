# Outpatient referral recovery benchmark

Evaluate a tool-using agent on 20 synthetic administrative tasks covering acceptance, scheduling, report delivery and escalation. Four additional cases support development. Each evaluation starts from a fresh local SQLite environment. Run all commands from the directory containing this README using Python 3.10 or later. The simulator and independent grader use the Python standard library.

## Run an example

```sh
python3 external_agent_example.py --mode accept-demo --output ../accepted_example
python3 -m referral_recover grade --task tasks/eval/RR_004.json --run ../accepted_example
```

The example submits a complete packet. The grader reports success. Use `--task` to select an evaluation case and `--agent` to run your own decision loop. The [external-agent quickstart](EXTERNAL_AGENT_QUICKSTART.md) includes a single-task example and a command to run all 20 tasks.

## Reproduce the system results

```sh
python3 replay_results.py
```

The replay compares every field of the 340 computed grade objects with the published grades and checks task and system success rates. The expected totals are 263 passes and 77 failures. This calculation runs locally using saved trial data and requires no model credentials. Four infrastructure attempts with no evaluable outcome are excluded from the 340. The model settings used to generate the evaluated trials are in [model_settings.json](results/model_settings.json).

| System | Successful trials | Total trials |
| --- | ---: | ---: |
| Full agent | 85 | 100 |
| Verification-only | 75 | 100 |
| ReAct | 90 | 100 |
| Fixed workflow | 13 | 20 |
| Do-nothing | 0 | 20 |

Detailed results are in [systems.csv](results/systems.csv) and [tasks.csv](results/tasks.csv). Each row of the compressed JSON Lines dataset in `results/system_trials.jsonl.gz` identifies the task, system and repetition and contains the final state, actions, runtime record and recorded grade. The three files in `results/cases/` contain readable observation sequences for RR_012 (ReAct and fixed workflow) and RR_007 (fixed workflow).

## Human baseline and task review

Three independent reviewers each attempted a different, previously unseen task without assistance. All three passed on their first attempt. RR_005 ended with an in-window booking in six tool calls. RR_011 ended with acceptance in six, and RR_016 ended with an authorized booking in eleven. The RR_016 grade recorded one rejected attempt, one premature attempt and zero hard violations. The facilitator confirmed the first-attempt conditions. The three [human grade files](results/human/) provide outcomes and diagnostics. The available human data do not include action transcripts. These three observations have a separate denominator from the system trials.

A team member reviewed all 20 tasks. The review prompted changes to appeal-policy wording and clarification of missing versus available documents. Development walkthroughs with prior access to solutions are separate from the measured human baseline.

## Specifications and validation

- [Task specifications](tasks/EVALUATION_SPECIFICATIONS.md) describe expected outcomes and predicates. The exact evaluation cases are in [tasks/eval/](tasks/eval/).
- [Public interface](docs/PUBLIC_INTERFACE_CONTRACT.md) and [tool schemas](docs/tool_definitions.json) describe inputs, responses and observation identifiers.
- [Grading rules](docs/GRADING_SPEC.md) describe how the grader uses state and action history.
- [Representative inputs](docs/representative_inputs/) and a [worked RR_016 example](docs/worked_example_rr016/README.md) illustrate what an agent sees and how two related runs are graded.

```sh
python3 -m unittest discover -s tests -q
python3 tasks/validate_evaluation_specs.py
python3 tasks/validate_recovery_paths.py
```

The recovery-path validator reports `project_status` as `in_development`, a label retained from the scripted checks used during benchmark development. To verify the final evaluation, run `python3 replay_results.py` from this directory. It regrades all 340 published system trials.

Share only the public goal, tool schemas, policies and observed tool responses with an agent being evaluated. Task definitions, reference routes, worked examples, saved study data and grades are evaluator materials.
