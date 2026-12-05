import io, unittest
from budget import aggregate,cents
HEADER="exercicio,esfera_codigo,orgao_codigo,orgao_descricao,valor_dotacao_inicial,valor_lei_mais_creditos,valor_empenhado,valor_liquidado,valor_pago\n"
class Tests(unittest.TestCase):
 def test_sum_and_codes(self):
  rows,n,totals=aggregate(io.StringIO(HEADER+"2026,10,01000,Câmara,0.10,10.00,2.00,1.00,1.00\n2026,20,01000,Câmara,0.20,20.00,3.00,2.00,2.00\n2026,10,36000,Saúde,1.00,2.00,1.00,1.00,1.00\n"),2026)
  self.assertEqual((n,len(rows),rows[0]["code"],rows[0]["inicial"],totals["inicial"]),(3,2,"01000",0.3,1.3))
 def test_invalid(self):
  for row in ["2025,10,01000,A,1,1,1,1,1\n","2026,30,01000,A,1,1,1,1,1\n","2026,10,1000,A,1,1,1,1,1\n","2026,10,01000,A,0.001,1,1,1,1\n"]:
   with self.assertRaises(ValueError):aggregate(io.StringIO(HEADER+row),2026)
 def test_empty(self):
  with self.assertRaises(ValueError):aggregate(io.StringIO(HEADER),2026)
if __name__=="__main__":unittest.main()
