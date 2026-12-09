# Run an external agent

Use Python 3.10 or later and run these commands from the benchmark directory. Each example requires a new output directory.

```sh
python3 external_agent_example.py --mode accept-demo --output ../accept
python3 external_agent_example.py --mode read-only --output ../read
python3 -m referral_recover grade --task tasks/eval/RR_004.json --run ../accept
python3 -m referral_recover grade --task tasks/eval/RR_004.json --run ../read
```

Both demonstration scripts exit successfully when they observe their expected result. The independent grading command returns 0 for the completed referral and 1 for the read-only attempt. Inspect `grade.json` to see which predicates passed. Grade files use trusted state and history. A plausible final report alone earns no credit.

To connect your own agent, adapt the decision loop in `external_agent_example.py`. The host initializes the task, sets a tool budget, captures exports, and runs the grader. The agent receives public context, tool definitions, and a function for executing actions. Give it unique call identifiers for new calls and retain the observation identifiers returned by the tool interface. Keep task definitions, state, reference routes and saved evidence on the evaluator side. Use separate processes or services to isolate agents that can access local files or execute code.

Start a new attempt in a fresh directory to preserve previous exports. To reset an existing working database, first retain its evidence and then run `python3 -m referral_recover reset --db PATH_TO_DATABASE`. Reset clears live state and invalidates the old session. Previously exported JSON files remain on disk.
