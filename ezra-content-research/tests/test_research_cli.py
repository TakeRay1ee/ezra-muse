import os, subprocess, sys, tempfile, unittest
from pathlib import Path

class OptionalResearch(unittest.TestCase):
    def test_unconfigured_library(self):
        tool=Path(__file__).resolve().parents[1]/'scripts/query_library.py'
        with tempfile.TemporaryDirectory() as t:
            def run(*args):
                return subprocess.run([sys.executable,'-B',tool,*args],
                    env=dict(os.environ,EZRA_CONTENT_LIBRARY_ROOT=t,EZRA_CONTENT_DB=''),
                    capture_output=True,text=True)
            self.assertEqual(run('--help').returncode,0)
            result=run('--topic','一条未核实的线索','--brief')
            self.assertNotEqual(result.returncode,0)
            self.assertIn('--db',result.stderr)
            self.assertNotIn('Traceback',result.stderr)
            self.assertEqual(list(Path(t).iterdir()),[])
