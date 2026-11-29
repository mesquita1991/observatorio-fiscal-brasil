import ingest as i
import unittest
from test_budget import Tests as BudgetTests
class Tests(unittest.TestCase):
    def test_hash_stable(self):
        self.assertEqual(i.digest({'a':1,'b':2}),i.digest({'b':2,'a':1}))
    def test_nonfinite(self):
        for v in [None,'NaN','inf',True]:
            with self.assertRaises(ValueError): i.number(v)
    def test_duplicate(self):
        s={'source':'test','code':'1','unit':'%','classification':'test','scope':'test','rows':[{'period':'2025','value':1},{'period':'2025','value':2}]}
        with self.assertRaises(ValueError): i.validate('dbgg',s)
    def test_hash_ignores_query_window(self):
        s={'source':'test','code':'1','unit':'%','classification':'test','scope':'test','rows':[{'period':'2025','value':1}]}
        self.assertEqual(i.validate('dbgg',s),i.validate('dbgg',{**s,'url':'different'}))
    def test_empty(self):
        with self.assertRaises(ValueError): i.validate('dbgg',{'rows':[]})
if __name__=='__main__': unittest.main()
