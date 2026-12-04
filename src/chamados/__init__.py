"""
Controle de Chamados da Cadari.

Núcleo (sem interface):
    config.py ........ versão, pasta de dados, config.json e log
    categorias.py .... categorias e assuntos do chamado regular
    formularios/ ..... formulários definidos por dados (regras, textos e catálogo)
    database.py ...... banco SQLite dos chamados
    equipe.py ........ lista da equipe sincronizada com o FlowUp
    flowup_api.py .... chamadas HTTP à API do FlowUp
    servico.py ....... regras da integração (criar, atualizar e excluir tarefas)
    verificacao.py ... verificação do computador (uma por vez)
    instancia.py ..... instância única (o programa não abre duas vezes)
    atualizar_testes.py ... copia os dados de Produção para Testes (python -m chamados.atualizar_testes)
    diagnostico_flowup.py ... diagnóstico da integração (python -m chamados.diagnostico_flowup)

Interface: janela.py (janela do Windows com o motor do Edge, via pywebview) e as telas
em HTML, CSS e JavaScript na pasta web/.
    preferencias.py .. tema e zoom de cada pessoa (no computador dela)
Ponto de entrada: __main__.py (python -m chamados).
Visão geral: docs/arquitetura.md
"""

__version__ = "2.6.0"
