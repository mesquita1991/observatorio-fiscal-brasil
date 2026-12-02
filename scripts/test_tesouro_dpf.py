import unittest
import tesouro_dpf as t
HEADER="Título/Contrato;Vencimento;Valor do Estoque;Quantidade;Mês do estoque;Classe da carteira;Tipo de dívida\n"
class Tests(unittest.TestCase):
    def test_group(self):
        raw=(HEADER+"A;01/01/2030;1.234,56;1;jan/2026;Mercado;Interna\n"+"B;01/01/2030;2,44;1;jan/2026;Mercado;Interna\n"+"A;01/01/2030;10,00;1;jan/2026;Bacen;Interna\n").encode()
        d=t.parse(raw)
        self.assertEqual(d["source_rows"],3)
        self.assertEqual({r["portfolio"]:r["value_brl"] for r in d["rows"]},{"Mercado":"1237.00","BACEN":"10.00"})
    def test_reject_unknown_schema(self):
        with self.assertRaises(ValueError): t.parse(b"a;b;c;d;e;f;g\n1;2;3;4;5;6;7\n")
    def test_reject_invalid(self):
        for s in ["", "NaN","1,2,3"]:
            with self.assertRaises(ValueError): t.value(s)
if __name__=="__main__":unittest.main()
