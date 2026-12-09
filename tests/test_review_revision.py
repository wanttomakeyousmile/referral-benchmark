import json,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tasks'))
from make_evaluation_cases import build
class ReviewRevisionTests(unittest.TestCase):
    def test_uniform_public_policies_and_reproducible_tasks(self):
        policies=[]
        for n in range(1,21):
            task=json.loads((ROOT/f'tasks/eval/RR_{n:03}.json').read_text())
            self.assertEqual(task,build(n))
            policies.append((task['public_policy']['appeal_policy'],task['public_policy']['initial_barrier_semantics']))
        self.assertEqual(len(set(policies)),1)
    def test_resume_archives_previous_grade(self):
        with tempfile.TemporaryDirectory() as d:
            # Fresh facilitator needs tasks relative to its documented working directory.
            import shutil
            tmp=Path(d);shutil.copytree(ROOT/'tasks',tmp/'tasks')
            import os
            env={**os.environ,'PYTHONPATH':str(ROOT)}
            p=subprocess.run([sys.executable,str(ROOT/'facilitate.py'),'--task','RR_005'],input=':quit\n',text=True,capture_output=True,cwd=tmp,env=env,check=True)
            run=tmp/p.stderr.split('Run directory: ')[1].splitlines()[0]
            (run/'grade.json').write_text('{"success":false}')
            subprocess.run([sys.executable,str(ROOT/'facilitate.py'),'--resume',str(run)],input=':quit\n',text=True,capture_output=True,cwd=tmp,env=env,check=True)
            self.assertFalse((run/'grade.json').exists())
            files=list((run/'prior_grades').glob('*.json'));self.assertEqual(len(files),1)
            self.assertEqual(json.loads(files[0].read_text()),{'success':False})
