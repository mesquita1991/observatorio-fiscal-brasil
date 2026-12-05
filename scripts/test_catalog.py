import tempfile, pathlib, unittest, json, sqlite3
from build_catalog import build, canonical
import hashlib

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.tmp.name)
        self.data=self.root/'data'
        self.s={'source':'fixture','code':'x','unit':'%','classification':'observado','scope':'test','rows':[{'period':'2025','value':1.5}]}
        self.h=hashlib.sha256(canonical(self.s)).hexdigest()
        self.rel='snapshots/test/'+self.h+'.json'
        self.p=self.data/self.rel
        self.p.parent.mkdir(parents=True)
        self.p.write_bytes(canonical({'schema':1,'indicator':'test','sha256':self.h,'collected_at':'2026-01-01',**self.s}))
        self.m={'attempted_at':'2026-01-02','indicators':{'test':{'status':'error','latest':self.rel,'history':[self.rel],'sha256':self.h,'count':1,'last_success':'2026-01-01'}}}
        self.save()
    def save(self): (self.data/'manifest.json').write_bytes(canonical(self.m))
    def tearDown(self): self.tmp.cleanup()
    def test_preserves_last_valid_with_error(self):
        out=self.root/'catalog.sqlite'
        report=build(self.data,out)
        self.assertEqual(report['rows'],1)
        db=sqlite3.connect(out)
        try:
            self.assertEqual(db.execute('SELECT status,value_text FROM latest_available').fetchone(),('error','1.5'))
        finally:
            db.close()
    def test_corruption_rejected(self):
        s=json.loads(self.p.read_text());s['rows'][0]['value']=99
        self.p.write_bytes(canonical(s))
        with self.assertRaises(ValueError): build(self.data,self.root/'bad.sqlite')
        self.assertFalse((self.root/'bad.sqlite').exists())
    def test_wrong_count(self):
        self.m['indicators']['test']['count']=2;self.save()
        with self.assertRaises(ValueError): build(self.data,self.root/'bad.sqlite')
    def test_missing_snapshot(self):
        self.p.unlink()
        with self.assertRaises(ValueError): build(self.data,self.root/'bad.sqlite')
    def test_orphan(self):
        (self.p.parent/('0'*64+'.json')).write_text('{}')
        with self.assertRaises(ValueError): build(self.data,self.root/'bad.sqlite')
if __name__=='__main__': unittest.main()
