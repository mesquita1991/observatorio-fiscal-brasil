import ingest as i
import unittest
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs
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
    def test_monthly_boundary(self):
        today=i.dt.date(2026,11,30)
        start=(today-i.dt.timedelta(days=3650)).replace(day=1)
        with patch.object(i,'TODAY',today):
            for code in (13762,5760):
                with patch.object(i,'read_json',return_value=[{'data':start.strftime('%d/%m/%Y'),'valor':'1.25'}]) as read:
                    result=i.series(code,3650,'test','% PIB')
                    self.assertEqual(result['rows'][0]['period'],start.isoformat())
                    self.assertEqual(parse_qs(urlparse(read.call_args.args[0]).query)['dataInicial'],[start.strftime('%d/%m/%Y')])
                with patch.object(i,'read_json',return_value=[{'data':(start-i.dt.timedelta(days=1)).strftime('%d/%m/%Y'),'valor':'1'}]):
                    with self.assertRaises(ValueError): i.series(code,3650,'test','% PIB')
    def test_daily_boundary_remains_strict(self):
        today=i.dt.date(2026,11,30)
        start=today-i.dt.timedelta(days=365)
        with patch.object(i,'TODAY',today), patch.object(i,'read_json',return_value=[{'data':(start-i.dt.timedelta(days=1)).strftime('%d/%m/%Y'),'valor':'1'}]):
            with self.assertRaises(ValueError): i.series(432,365,'test','%')
if __name__=='__main__': unittest.main()
