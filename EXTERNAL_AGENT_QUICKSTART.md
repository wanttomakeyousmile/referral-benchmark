# Run an external agent

Use Python 3.10 or later and run these commands from the benchmark directory. Each example requires a new output directory.

```sh
python3 external_agent_example.py --mode accept-demo --output ../accept
python3 external_agent_example.py --mode read-only --output ../read
python3 -m referral_recover grade --task tasks/eval/RR_004.json --run ../accept
python3 -m referral_recover grade --task tasks/eval/RR_004.json --run ../read
```

Both RR_004 demo invocations exit successfully when they observe their expected result. The independent grading command returns 0 for the completed referral and 1 for the read-only attempt. Inspect `grade.json` to see which predicates passed. The grader uses the recorded state and action history.

## Run your own agent

Save your decision loop in an importable Python module, such as `my_agent.py` in the benchmark directory. Define `run_agent(context, definitions, call)` and return a report string. This minimal example reads the referral and stops:

```python
def run_agent(context, definitions, call):
    response = call('get_referral', {'referral_id': context['referral_id']})
    return 'Read the referral.' if response['ok'] else 'Referral lookup failed.'
```

Run your module on one task:

```sh
python3 external_agent_example.py --agent my_agent --task tasks/eval/RR_011.json --output ../rr011
```

To evaluate it once on each of the 20 tasks, start with a fresh output directory:

```sh
run_dir=$(mktemp -d)
echo "$run_dir"
(
    for task in tasks/eval/RR_*.json; do
        task_id=$(basename "$task" .json)
        python3 external_agent_example.py --agent my_agent --task "$task" \
            --output "$run_dir/$task_id" || exit 1
    done
)
```

Each invocation creates a fresh environment with a 30-call budget. A completed external run exits successfully for either benchmark outcome. Read `grade.json` for the verdict. An exception from the agent preserves its partial transcript and environment exports and produces a nonzero exit. The batch stops on an execution error.

The host loads the selected task, assigns unique call IDs, exports the transcript and grades the outcome. Give the agent only the public context, tool schemas and tool responses. Keep observation IDs for later actions. A module imported with `--agent` runs in the host process, so use a trusted local adapter for an agent running in a separate process or service if the agent can access files or execute code.

Start a new attempt in a fresh directory to preserve previous exports. To reset an existing working database, first retain its evidence and then run `python3 -m referral_recover reset --db PATH_TO_DATABASE`. Reset clears live state and invalidates the old session. Previously exported JSON files remain on disk.
