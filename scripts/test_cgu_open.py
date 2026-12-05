import io,unittest
import cgu_open as c
H="Exercício;Código Órgão Superior;Nome Órgão Superior;Código Unidade Orçamentária;Orçamento Inicial (R$);Orçamento Atualizado (R$);Orçamento Empenhado (R$);Orçamento Realizado (R$)\n"
class Tests(unittest.TestCase):
    def test_exact(self):
        d=c.parse(io.StringIO(H+"2026;36000;Saúde;36901;1.000,00;1.200,00;900,01;800,02\n2026;36000;Saúde;36901;2,00;2,00;-0,01;0,00\n2026;37000;CGU;37101;999,00;999,00;999,00;999,00\n"),2026)
        self.assertEqual(d["source_rows"],3)
        self.assertEqual(d["selected_rows"],2)
        self.assertEqual(d["totals"],{"inicial":"1002.00","atual":"1202.00","empenhado":"900.00","pago":"800.02"})
        self.assertNotIn("liquidado",d["rows"][0])
    def test_empty(self):
        with self.assertRaises(ValueError):c.parse(io.StringIO(H),2026)
    def test_bad_header(self):
        with self.assertRaises(ValueError):c.parse(io.StringIO("x;y\n"),2026)
    def test_bad_money(self):
        for x in ["","NaN","1,2,3","1.234"]:
            with self.assertRaises(ValueError):c.cents(x)
    def test_wrong_year(self):
        with self.assertRaises(ValueError):c.parse(io.StringIO(H+"2025;36000;Saúde;36901;1,00;1,00;1,00;1,00\n"),2026)
if __name__=="__main__":unittest.main()
