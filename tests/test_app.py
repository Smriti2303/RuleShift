import os,tempfile,unittest
from fastapi.testclient import TestClient
from app import app,simulate,difference
class TestRuleShift(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();os.environ['APP_DATA_DIR']=self.tmp.name;self.c=TestClient(app);self.d=self.c.get('/api/demo').json()
 def tearDown(self):self.tmp.cleanup();os.environ.pop('APP_DATA_DIR',None)
 def test_demo(self):
  r=self.c.post('/api/simulate',json=self.d);self.assertEqual(r.status_code,200);x=r.json();self.assertEqual(x['changed'],7);self.assertEqual(x['unverified'],1);self.assertEqual(x['total'],x['changed']+x['unchanged']+x['unverified']);self.assertIn('25,000',x['evidence']['old']['text'])
 def test_boundaries(self):
  x=simulate(self.d);d={r['request']:r for r in x['outcomes']};self.assertEqual(d['PR-002']['status'],'Unchanged');self.assertEqual(d['PR-003']['status'],'Changed');self.assertEqual(d['PR-006']['status'],'Unchanged')
 def test_no_change(self):
  self.d['rule']['new_threshold']=self.d['rule']['old_threshold'];x=simulate(self.d);self.assertEqual(x['changed'],0);self.assertFalse(x['threshold_changed'])
 def test_invalid_number(self):
  self.d['rule']['new_threshold']='nan';self.assertEqual(self.c.post('/api/simulate',json=self.d).status_code,400)
 def test_diff(self):self.assertEqual(difference('a\nb','a\nc')[0]['new'][0]['line'],2)
 def test_document(self):
  r=self.c.post('/api/document',files={'file':('policy.txt',b'A\nB')});self.assertEqual(r.json()['text'],'A\nB')
 def test_history_exports(self):
  x=self.c.post('/api/simulate',json=self.d).json();self.assertEqual(self.c.get('/api/history').json()[0]['id'],x['id']);self.assertIn('PR-003',self.c.get('/api/runs/'+x['id']+'/csv').text)
 def test_origin(self):self.assertEqual(self.c.post('/api/simulate',headers={'Origin':'https://evil.example'},json=self.d).status_code,403)
if __name__=='__main__':unittest.main()
