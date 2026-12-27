import json,sys,unittest,copy
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'scripts'))
from handoff import validate

class Exchange(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((D/'assets/handoff.example.json').read_text())
    def test_draft_and_modified_content(self):
        h=validate(self.doc)
        with self.assertRaises(ValueError): validate(self.doc,True)
        self.doc['approval']=dict(status='confirmed',source='synthetic test only',sha256=h)
        self.assertEqual(h,validate(self.doc,True))
        self.doc['shots'][0]['action']+='改字'
        with self.assertRaises(ValueError): validate(self.doc,True)
    def test_missing_and_reordered(self):
        for k in ('groups','shots','scenes'):
            v=copy.deepcopy(self.doc)
            v[k].reverse()
            with self.assertRaises(ValueError):validate(v)
    def test_myth(self):
        self.doc['series']='myth'
        self.doc.pop('author')
        self.doc['groups'][1]['id']='line'
        self.doc['shots'][1]['groups']=['line']
        validate(self.doc)

    def test_duplicate_group_in_one_shot_is_ambiguous(self):
        row=self.doc['shots'][0]
        row['groups']*=2
        with self.assertRaises(ValueError):
            validate(self.doc)

    def test_carry_over_between_shots(self):
        self.doc['shots'][1]['groups'].insert(0,'G1')
        validate(self.doc)
