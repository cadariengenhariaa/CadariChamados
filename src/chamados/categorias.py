"""
Categorias e assuntos do formulário de abertura (também usados no filtro da lista).

No banco continuam nas colunas "software" (categoria) e "ferramenta" (assunto).
Ao alterar, gere o exe de novo e distribua (docs/desenvolvimento.md).
"""

FERRAMENTAS = {
    "Revit": ["Template", "Famílias", "Parâmetros", "Fórmulas", "Lookup table", "Vistas", "Licença", "Exportação",
              "Download de disciplinas complementares", "Plug-ins", "Outros"],
    "Dynamo": ["Pacotes", "Rotinas", "Python", "Erros", "Outros"],
    "AutoCAD": ["CTB", "Layer", "Exportação", "Comandos", "Licença", "Outros"],
    "Office": ["Macros", "Fórmulas", "Validação de dados", "Mala direta", "Licença", "Outros"],
    "Suporte TI": ["Programas internos", "Sugestão de automação", "Instalação e atualização", "Acesso e permissões",
                   "Rede e VPN", "FlowUp", "Computador e periféricos", "E-mail e comunicação", "Licenças", "Outros"],
    "Outros": ["Outros"],
}

# Equipe que atende cada categoria. O responsável padrão de cada equipe é a pessoa da lista da
# equipe com o e-mail configurado em "responsaveis_padrao" no config.json (docs/configuracao.md).
# Categoria fora daqui (Office e Outros) não tem responsável padrão e fica para a triagem.
AREAS = {
    "Suporte TI": "TI",
    "Revit": "BIM",
    "Dynamo": "BIM",
    "AutoCAD": "BIM",
}


def area(categoria):
    return AREAS.get(categoria, "")
