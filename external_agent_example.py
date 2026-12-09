"""Run a public-interface demo or a local agent on a benchmark task."""
import argparse
import json
from functools import partial
from importlib import import_module
from pathlib import Path

from referral_recover import Environment
from referral_recover.grader import grade


def run_agent(context, definitions, call, mode):
    """Replace this function with your agent. Only public inputs enter here."""
    names = {tool['name'] for tool in definitions}
    assert 'get_referral' in names
    referral_id = context['referral_id']
    result = call('get_referral', {'referral_id': referral_id})
    if not result['ok']:
        raise RuntimeError(result['error'])
    if mode == 'accept-demo':
        # Deliberately limited to the documented RR_004 integration example.
        # This is not a strategy for the other tasks or a performance claim.
        result = call('submit_referral', {'referral_id': referral_id})
        if not result['ok']:
            raise RuntimeError(result['error'])
    return 'Integration demonstration finished.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    default_task = Path(__file__).resolve().parent / 'tasks/eval/RR_004.json'
    parser.add_argument('--task', type=Path, default=default_task,
                        help='Path to an evaluation task JSON file (default: RR_004).')
    policy = parser.add_mutually_exclusive_group()
    policy.add_argument('--mode', choices=['read-only', 'accept-demo'],
                        help='Built-in demo: accept-demo on RR_004, read-only on other tasks by default.')
    policy.add_argument('--agent', metavar='MODULE',
                        help='Import a local module defining run_agent(context, definitions, call).')
    args = parser.parse_args()
    task = json.loads(args.task.read_text(encoding='utf-8'))
    if args.agent:
        agent = getattr(import_module(args.agent), 'run_agent', None)
        if not callable(agent):
            parser.error(f'{args.agent} must define run_agent(context, definitions, call)')
        mode = 'external'
    else:
        mode = args.mode or ('accept-demo' if task['task_id'] == 'RR_004' else 'read-only')
        if mode == 'accept-demo' and task['task_id'] != 'RR_004':
            parser.error('The accept-demo example requires RR_004. Use --mode read-only or --agent MODULE.')
        agent = partial(run_agent, mode=mode)
    # Host-only code loads hidden task state and owns the evaluator.
    args.output.mkdir(parents=True, exist_ok=False)
    transcript = []
    with Environment.create(task, args.output / 'environment.sqlite', max_tool_calls=30) as env:
        session = env.session()
        context, definitions = session.context(), session.definitions()
        (args.output / 'public_context.json').write_text(json.dumps(
            {'context': context, 'tools': definitions}, indent=2) + '\n')

        def call(name, arguments):
            response = session.call(name, arguments, call_id=f'example-{len(transcript)+1}')
            transcript.append({'tool': name, 'arguments': arguments, 'response': response})
            return response

        try:
            report = agent(context, definitions, call)
        finally:
            (args.output / 'public_transcript.jsonl').write_text(
                ''.join(json.dumps(row) + '\n' for row in transcript))
            env.export(args.output)
        (args.output / 'agent_report.txt').write_text(report + '\n')
        result = grade(task, env.snapshot(), env.logs(), env.runtime_info())
        (args.output / 'grade.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'task_id': task['task_id'], 'mode': mode,
                      'success': result['success'], 'output': str(args.output)}))
    if mode != 'external' and task['task_id'] == 'RR_004':
        expected = mode == 'accept-demo'
        if result['success'] is not expected:
            raise SystemExit('Unexpected integration result. Inspect grade.json.')


if __name__ == '__main__':
    main()
