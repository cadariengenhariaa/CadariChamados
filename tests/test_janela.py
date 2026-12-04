"""Testes de chamados.janela: a ponte entre as telas (JavaScript) e o núcleo, sem abrir janela."""

import json
import unittest

from tests import PASTA_TESTE  # noqa: F401  (pasta temporária antes de importar chamados)
from chamados import janela, verificacao
from chamados.database import criar_tabela
from chamados.formularios import relatar_problema


def api_pronta(nomes=("Ana Paula", "Beto Silva")):
    """Api como fica depois da carga: equipe e status lidos, sem janela."""
    api = janela.Api()
    api._nomes_map = {n: i for i, n in enumerate(nomes, 1)}
    api._status_nomes, api._status_final = ["Novas", "Em andamento", "Finalizadas"], "Finalizadas"
    api._resultado = ("ok", None)
    return api


class TestApoio(unittest.TestCase):
    def test_data_brasil(self):
        self.assertEqual(janela.data_brasil("2026-10-17"), "17/10/2026")
        self.assertEqual(janela.data_brasil("2026-10-17 09:30:00"), "17/10/2026 09:30")
        self.assertEqual(janela.data_brasil(""), "")
        self.assertEqual(janela.data_brasil("ontem"), "ontem")

    def test_chave_ordenacao_sem_acento(self):
        nomes = ["Úrsula", "Ana", "Élio"]
        self.assertEqual(sorted(nomes, key=janela.chave_ordenacao), ["Ana", "Élio", "Úrsula"])

    def test_formulario_vira_json_para_a_tela(self):
        dados = janela.formulario_json(relatar_problema.FORMULARIO)
        json.dumps(dados)  # a ponte só passa o que o JSON aceita
        campos = {c["id"]: c for e in dados["etapas"] for g in e["grupos"] for c in g["campos"]}
        self.assertEqual(campos["sistema"]["mostrar_se"], {"tipo": [relatar_problema.PROGRAMA]})
        self.assertEqual(campos["impacto"]["opcoes"][0], ["Estou parado", "Não consigo continuar o trabalho"])
        self.assertEqual(campos["resumo"]["maximo"], 80)

    def test_informacoes_do_computador_pela_verificacao(self):
        itens = [verificacao.Item("Pasta da rede", verificacao.OK, ""),
                 verificacao.Item("Conexão com o FlowUp", verificacao.AVISO, "")]
        info = janela.informacoes_computador(itens)
        self.assertEqual((info["Pasta da rede"], info["FlowUp"]), ("Conectada", "Sem acesso"))
        self.assertEqual(janela.informacoes_computador([])["FlowUp"], "Não verificado")


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        criar_tabela()

    def test_dados_iniciais_passam_pela_ponte(self):
        api = api_pronta()
        api._verificacao = [verificacao.Item("Pasta da rede", verificacao.OK, "ok")]
        dados = api.dados_iniciais()
        json.dumps(dados)
        self.assertEqual(dados["nomes"], ["Ana Paula", "Beto Silva"])
        self.assertEqual(dados["verificacao"]["erros"], 0)
        self.assertTrue(dados["em_testes"])

    def test_falha_na_carga_aparece_como_erro_da_verificacao(self):
        api = api_pronta()
        api._resultado = ("erro", RuntimeError("pasta da rede inacessível"))
        dados = api.dados_iniciais()
        self.assertEqual(dados["verificacao"]["erros"], 1)
        self.assertEqual(dados["verificacao"]["itens"][-1]["nome"], "Abertura")
        verificacao.concluir_verificacao()

    def test_chamado_regular_exige_solicitante_da_lista_e_tema(self):
        api = api_pronta()
        r = api.registrar_regular({"solicitante": "Fulano", "tema": "Algo"})
        self.assertEqual(r["erro"]["titulo"], "Campos obrigatórios")
        r = api.registrar_regular({"solicitante": "Ana Paula", "tema": "  "})
        self.assertIn("erro", r)

    def test_registra_lista_e_mostra_o_chamado_regular(self):
        api = api_pronta()
        r = api.registrar_regular({"solicitante": "Ana Paula", "categoria": "Revit", "assunto": "Famílias",
                                   "tema": "Criar família", "descricao": "detalhes", "urgencia": "Alta",
                                   "responsavel": janela.SEM_RESPONSAVEL})
        protocolo = r["protocolo"]
        self.assertEqual(r["avisos"], [])
        linhas = api.listar_chamados({"busca": protocolo})
        self.assertEqual([c["protocolo"] for c in linhas], [protocolo])
        self.assertEqual(api.listar_chamados({"busca": protocolo, "pessoa": "Beto Silva"}), [])
        d = api.detalhe(protocolo)
        self.assertEqual((d["tema"], d["urgencia"], d["responsavel"], d["relato"]),
                         ("[TESTE] Criar família", "Alta", "", None))

    def test_salvar_exige_responsavel_da_lista(self):
        r = api_pronta().salvar_chamado("C001", {"responsavel": "Fulano"})
        self.assertEqual(r["erro"]["titulo"], "Responsável")

    def test_formulario_incompleto_volta_para_a_etapa_com_erro(self):
        api = api_pronta()
        r = api.enviar_formulario("relatar_problema", {"solicitante": "Ana Paula"})
        self.assertEqual(r["etapa"], 0)
        self.assertIn("resumo", r["erros"])
        self.assertIn("resumo", api.validar_etapa("relatar_problema", 0, {}))

    def test_formulario_desconhecido_e_recusado(self):
        with self.assertRaises(ValueError):
            api_pronta().resumo("nao_existe", {})

    def test_carregamento_espera_a_janela_principal_montar(self):
        api = janela.Api()
        self.assertEqual((api.progresso()["carregado"], api.progresso()["pronto"]), (False, False))
        api._resultado, api._carregado_em = ("ok", None), janela.time.monotonic()
        self.assertEqual((api.progresso()["carregado"], api.progresso()["pronto"]), (True, False))
        api.janela_pronta()
        self.assertTrue(api.progresso()["pronto"])

    def test_carregamento_nao_espera_para_sempre_a_principal(self):
        api = janela.Api()
        api._resultado = ("ok", None)
        api._carregado_em = janela.time.monotonic() - janela.ESPERA_PRINCIPAL - 1
        self.assertTrue(api.progresso()["pronto"])

    def test_abrir_principal_mostra_uma_vez_e_fecha_o_carregamento(self):
        from unittest import mock
        api = janela.Api()
        api._janela, api._carregamento = mock.Mock(), mock.Mock()
        api.abrir_principal()
        api.abrir_principal()
        api._janela.show.assert_called_once()
        api._carregamento.destroy.assert_called_once()
        api._carregamento_fechado()  # o fechamento da tela de carregamento não derruba a principal
        api._janela.destroy.assert_not_called()

    def test_fechar_o_carregamento_antes_do_fim_encerra(self):
        from unittest import mock
        api = janela.Api()
        api._janela = mock.Mock()
        api._carregamento_fechado()
        api._janela.destroy.assert_called_once()
        api.abrir_principal()
        api._janela.show.assert_not_called()

    def test_pagina_de_carregamento_com_o_tema(self):
        pagina = janela.pagina_carregamento("escuro")
        self.assertIn('data-tema="escuro"', pagina)
        self.assertNotIn("{{", pagina)
        self.assertIn("AMBIENTE DE TESTES", pagina)

    def test_preferencia_desconhecida_e_ignorada(self):
        from unittest import mock
        with mock.patch("chamados.preferencias.salvar_preferencia") as salvar:
            api_pronta().salvar_preferencia("token", "x")
            api_pronta().salvar_preferencia("zoom", 1.2)
        salvar.assert_called_once_with("zoom", 1.2)


if __name__ == "__main__":
    unittest.main()
