"""Testes do preenchimento automático das listas suspensas (chamados.interface.tema.completar)."""

import unittest

from chamados.interface.tema import completar

EQUIPE = ["Ana Paula", "Henrique Viana", "Hélio Souza", "Lucas Gomes", "Revit", "Revit 2024"]


class TestCompletar(unittest.TestCase):
    def test_completa_pelo_comeco_como_no_excel(self):
        self.assertEqual(completar(EQUIPE, "He"), "Henrique Viana")
        self.assertEqual(completar(EQUIPE, "Hen"), "Henrique Viana")

    def test_ignora_maiuscula_e_acento(self):
        self.assertEqual(completar(EQUIPE, "hel"), "Hélio Souza")
        self.assertEqual(completar(EQUIPE, "HÉ"), "Henrique Viana")

    def test_primeira_da_lista_quando_varias_combinam(self):
        self.assertEqual(completar(EQUIPE, "rev"), "Revit")
        self.assertEqual(completar(EQUIPE, "revit 2"), "Revit 2024")

    def test_procura_pelo_sobrenome_quando_nada_comeca_com_o_texto(self):
        self.assertEqual(completar(EQUIPE, "gom"), "Lucas Gomes")

    def test_sem_combinacao_ou_vazio_devolve_none(self):
        self.assertIsNone(completar(EQUIPE, "xyz"))
        self.assertIsNone(completar(EQUIPE, ""))
        self.assertIsNone(completar([], "He"))


if __name__ == "__main__":
    unittest.main()
