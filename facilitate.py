"""Facilitator-only JSON-line console; run from the extracted project root."""
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from referral_recover import Environment

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--task', default='RR_001')
p.add_argument('--resume', type=Path)
p.add_argument('--budget', type=int, default=30)
a = p.parse_args()
if a.resume:
    run = a.resume
    if (run / "grade.json").exists():
        archive = run / "prior_grades"
        archive.mkdir(exist_ok=True)
        (run / "grade.json").rename(archive / (datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".json"))
        print("Earlier grade archived; regrade after the final action and record any feedback exposure.", file=sys.stderr)
    env = Environment(run / 'environment.sqlite')
else:
    if a.task not in {f'RR_{n:03d}' for n in range(1,21)}:
        p.error('Task must be RR_001 through RR_020')
    run = Path('review_runs') / (a.task + '_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    run.mkdir(parents=True)
    task = json.loads(Path(f'tasks/eval/{a.task}.json').read_text())
    env = Environment.create(task, run / 'environment.sqlite', max_tool_calls=a.budget)
(run / 'public_transcript.jsonl').touch(exist_ok=True)
session = env.session()
context = session.context()
(run / 'public_context.json').write_text(json.dumps({'context':context,'tools':session.definitions()}, indent=2)+'\n')
print('Run directory:', run, file=sys.stderr)
print('Enter one JSON request per line; use :quit to export and close.', file=sys.stderr)
try:
    for line in sys.stdin:
        if line.strip() == ':quit': break
        if not line.strip(): continue
        try:
            request = json.loads(line)
            if request.get('task_id', context['task_id']) != context['task_id']:
                raise ValueError('Request task_id does not match this run')
            if not isinstance(request.get('arguments'), dict):
                raise ValueError('arguments must be a JSON object')
            result = session.call(request['tool'], request['arguments'])
            entry = {'tool':request['tool'], 'arguments':request['arguments'], 'response':result}
            with (run/'public_transcript.jsonl').open('a') as f:
                f.write(json.dumps(entry)+'\n')
            print(json.dumps(result, indent=2), flush=True)
            env.export(run)
        except Exception as exc:
            error = {'facilitator_error':type(exc).__name__, 'message':str(exc), 'request_text':line.strip()}
            with (run/'facilitator_errors.jsonl').open('a') as f:
                f.write(json.dumps(error)+'\n')
            print(json.dumps(error), file=sys.stderr, flush=True)
finally:
    env.export(run)
    env.close()
