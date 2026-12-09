import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ExternalAgentExampleTests(unittest.TestCase):
    def test_custom_agent_can_pass_or_fail_the_selected_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / 'packet_agent.py').write_text(
                "def run_agent(context, definitions, call):\n"
                "    call('submit_referral', {'referral_id': context['referral_id']})\n"
                "    return 'Attempted to submit the packet.'\n"
            )
            env = {**os.environ, 'PYTHONPATH': str(work)}
            for task_id, expected in [('RR_004', True), ('RR_011', False)]:
                with self.subTest(task=task_id):
                    task = ROOT / 'tasks' / 'eval' / f'{task_id}.json'
                    out = work / task_id
                    run = subprocess.run(
                        [sys.executable, str(ROOT / 'external_agent_example.py'),
                         '--agent', 'packet_agent', '--task', str(task), '--output', str(out)],
                        cwd=work, env=env, text=True, capture_output=True,
                    )
                    self.assertEqual(run.returncode, 0, run.stderr)
                    grade = json.loads((out / 'grade.json').read_text())
                    self.assertEqual(grade['task_id'], task_id)
                    self.assertIs(grade['success'], expected)
