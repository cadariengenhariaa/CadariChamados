"""Testes do módulo de formulários (definição, regras de exibição, validação e textos)."""

import json
import unittest

from tests import PASTA_TESTE  # noqa: F401
from chamados import formularios
from chamados.formularios import Campo, Etapa, Formulario, Grupo, relatar_problema

F = relatar_problema.FORMULARIO


def respostas_completas():
    return {
        "solicitante": "Henrique", "tipo": relatar_problema.PROGRAMA, "sistema": "Revit", "versao": "2025",
        "resumo": "Erro ao sincronizar com o central", "local": "Escritório", "arquivo": "1276_CLI.rvt",
        "passos": ["Abri o arquivo", "Cliquei em Sincronizar", ""], "esperado": "Sincronizar",
        "aconteceu": "O Revit fechou", "frequencia": "Sempre", "outras_pessoas": "Só comigo",
        "desde": "2026-11-24", "tentativas": ["Reiniciei o programa"], "impacto": "Estou parado",
        "anexos": ["C:/prints/erro.png"], "computador": {"Nome": "CAD-BH-014", "Sistema": "Windows 11"},
    }


class TestCatalogo(unittest.TestCase):
    def test_relatar_problema_no_catalogo(self):
        self.assertIs(formularios.FORMULARIOS["relatar_problema"], F)
        self.assertEqual(F.categoria, "Suporte TI")

    def test_definicao_invalida_e_recusada(self):
        ruim = Formulario("x", 1, "X", "", "Suporte TI", "X", "titulo", [
            Etapa("E", "", [Grupo("G", [Campo("titulo", "texto", "T"), Campo("a", "lista", "A")])])])
        with self.assertRaises(ValueError):
            formularios.registrar(ruim)  # lista sem opções

    def test_dependencia_inexistente_e_recusada(self):
        ruim = Formulario("y", 1, "Y", "", "Suporte TI", "Y", "titulo", [
            Etapa("E", "", [Grupo("G", [Campo("titulo", "texto", "T", mostrar_se={"nada": ("1",)})])])])
        with self.assertRaises(ValueError):
            formularios.registrar(ruim)


class TestRegras(unittest.TestCase):
    def test_sistema_so_aparece_para_programa(self):
        sistema = F.campo("sistema")
        self.assertTrue(formularios.visivel(sistema, {"tipo": relatar_problema.PROGRAMA}))
        self.assertFalse(formularios.visivel(sistema, {"tipo": relatar_problema.EQUIPAMENTO}))

    def test_versao_so_para_revit(self):
        versao = F.campo("versao")
        self.assertTrue(formularios.visivel(versao, {"tipo": relatar_problema.PROGRAMA, "sistema": "Revit"}))
        self.assertFalse(formularios.visivel(versao, {"tipo": relatar_problema.PROGRAMA, "sistema": "Dynamo"}))

    def test_etapa_vazia_aponta_obrigatorios_visiveis(self):
        erros = formularios.validar_etapa(F, 0, {"tipo": relatar_problema.EQUIPAMENTO})
        self.assertEqual(set(erros), {"solicitante", "equipamento", "resumo", "local"})

    def test_passos_exigem_minimo(self):
        r = respostas_completas()
        r["passos"] = ["Só um passo", "  "]
        self.assertIn("passos", formularios.validar(F, r))

    def test_resposta_completa_nao_tem_erro(self):
        self.assertEqual(formularios.validar(F, respostas_completas()), {})

    def test_resumo_respeita_limite(self):
        r = respostas_completas()
        r["resumo"] = "x" * 81
        self.assertIn("resumo", formularios.validar_etapa(F, 0, r))

    def test_limpar_escondidos(self):
        r = respostas_completas()
        r["tipo"] = relatar_problema.EQUIPAMENTO
        limpo = formularios.limpar_escondidos(F, r)
        self.assertNotIn("sistema", limpo)
        self.assertNotIn("versao", limpo)


class TestTextos(unittest.TestCase):
    def test_dados_do_chamado(self):
        dados = formularios.dados_chamado(F, respostas_completas(), "Média")
        self.assertEqual(dados["tema"], "Erro ao sincronizar com o central")
        self.assertEqual((dados["software"], dados["ferramenta"]), ("Suporte TI", "Relato de problema"))
        self.assertEqual(dados["urgencia"], "Alta")
        self.assertIn("1. Abri o arquivo\n2. Cliquei em Sincronizar", dados["descricao"])
        self.assertIn("Desde: 24/11/2026", dados["descricao"])
        self.assertIn("Anexos: erro.png", dados["descricao"])

    def test_html_escapa_texto(self):
        r = respostas_completas()
        r["aconteceu"] = "<script>"
        self.assertIn("&lt;script&gt;", formularios.descricao_html(F, r))

    def test_serializar_e_ler_de_volta(self):
        texto = formularios.serializar(F, respostas_completas())
        self.assertEqual(json.loads(texto)["versao"], 1)
        form, resp = formularios.desserializar(texto)
        self.assertIs(form, F)
        self.assertEqual(resp["sistema"], "Revit")

    def test_desserializar_texto_ruim(self):
        self.assertEqual(formularios.desserializar("não é json"), (None, {}))
        self.assertEqual(formularios.desserializar(None), (None, {}))


if __name__ == "__main__":
    unittest.main()
