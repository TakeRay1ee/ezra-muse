import unittest, tempfile, subprocess, sys, json
from pathlib import Path
class Myth(unittest.TestCase):
    def test_myth_copy_free_and_overlap(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'n.json'
            a=dict(id='a',start=7,end=10,lines=['守卫没有回头'],function='推进',source='原典明文 §1')
            for b,want in [(11,0),(9,1)]:
                p.write_text(json.dumps(dict(duration=150,groups=[a,dict(a,id='b',start=b,end=15)])))
                r=subprocess.run([sys.executable,'-B',Path(__file__).resolve().parents[1]/'scripts/check_copy.py',p,'--myth'],capture_output=True,text=True)
                self.assertEqual(r.returncode,want,r.stdout+r.stderr)
                if want:self.assertIn('重叠',r.stdout)
                else:self.assertIn('WARN 0',r.stdout)
