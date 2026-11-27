"""
Formulário "Relatar um problema" (tarefa [02]).

Pede, já na abertura, o que o TI precisa para entender o problema sem trocar mensagens:
o sistema ou equipamento afetado, onde acontece e como acontece (passo a passo).
Serve para qualquer problema em programas, computadores, rede ou acessos da Cadari.
"""

from chamados.formularios import Campo, Etapa, Formulario, Grupo

PROGRAMA = "Programa ou sistema"
EQUIPAMENTO = "Computador ou equipamento"
REDE = "Rede, acesso ou login"
OUTRO = "Outro"

FORMULARIO = Formulario(
    id="relatar_problema",
    versao=1,
    nome="Relatar um problema",
    descricao="Erro em programa, computador ou equipamento da Cadari. O formulário pede o que o TI precisa "
              "para entender o problema de primeira.",
    exemplos=("Programa travando", "Sem acesso", "Computador lento"),
    icone="alerta",
    categoria="Suporte TI",
    assunto="Relato de problema",
    campo_titulo="resumo",
    urgencia=("impacto", {"Estou parado": "Alta", "Consigo contornar": "Média", "Não atrapalha agora": "Baixa"}),
    aviso_envio="O chamado entra como Suporte TI, sem responsável, e aguarda a triagem na aba Chamados.",
    texto_confirmacao="O TI recebeu o relato com o passo a passo, os anexos e as informações do computador. "
                      "A tarefa é criada no FlowUp quando alguém assumir o chamado.",
    etapas=[
        Etapa("Identificação", "Diga o que foi afetado e onde o problema acontece.", [
            Grupo("O que foi afetado", [
                Campo("solicitante", "pessoa", "Solicitante", obrigatorio=True),
                Campo("tipo", "etiquetas", "Tipo de problema", obrigatorio=True, rotulo_resumo="Tipo",
                      opcoes=(PROGRAMA, EQUIPAMENTO, REDE, OUTRO)),
                Campo("sistema", "lista", "Sistema afetado", obrigatorio=True, rotulo_resumo="Sistema",
                      opcoes=("Revit", "Dynamo", "AutoCAD", "Office", "FlowUp", "Vizzo",
                              "Programas internos da Cadari", "E-mail e Teams", "Outro"),
                      mostrar_se={"tipo": (PROGRAMA,)}),
                Campo("versao", "lista", "Versão do Revit", opcoes=("2022", "2025", "Outra"),
                      rotulo_resumo="Versão", mostrar_se={"tipo": (PROGRAMA,), "sistema": ("Revit",)}),
                Campo("equipamento", "lista", "Equipamento afetado", obrigatorio=True, rotulo_resumo="Equipamento",
                      opcoes=("Computador", "Monitor", "Teclado ou mouse", "Impressora", "Telefone ou headset",
                              "Outro"),
                      mostrar_se={"tipo": (EQUIPAMENTO,)}),
                Campo("acesso", "lista", "O que não funciona", obrigatorio=True, rotulo_resumo="Acesso",
                      opcoes=("Pasta da rede (Z:)", "Internet", "VPN", "Login ou senha", "Permissão em pasta ou "
                              "sistema", "Outro"),
                      mostrar_se={"tipo": (REDE,)}),
            ]),
            Grupo("Resumo e local", [
                Campo("resumo", "texto", "Resumo", obrigatorio=True, maximo=80,
                      ajuda="Uma frase curta. Vira o título da tarefa no FlowUp.",
                      exemplo="Ex.: Erro ao sincronizar com o central"),
                Campo("local", "escolha", "Local", obrigatorio=True, opcoes=("Escritório", "Home office", "Obra")),
                Campo("arquivo", "texto", "Arquivo ou projeto", rotulo_resumo="Arquivo",
                      exemplo="Nome do arquivo, número do projeto ou pasta"),
                Campo("tela", "texto", "Tela, comando ou função", rotulo_resumo="Tela ou comando",
                      exemplo="Ex.: Sincronizar com o central"),
            ]),
        ]),
        Etapa("Como acontece", "Descreva o caminho até o erro. É com isso que o TI consegue reproduzir o problema.", [
            Grupo("Passo a passo", [
                Campo("passos", "passos", "Passo a passo", obrigatorio=True, minimo=2, rotulo_resumo="Passos",
                      ajuda="Cada clique até o erro aparecer. Enter cria o próximo passo."),
                Campo("desde", "data", "Desde quando", rotulo_resumo="Desde"),
            ]),
            Grupo("O que aconteceu", [
                Campo("esperado", "texto_longo", "O que deveria acontecer", obrigatorio=True,
                      rotulo_resumo="Esperado"),
                Campo("aconteceu", "texto_longo", "O que aconteceu", obrigatorio=True, rotulo_resumo="Aconteceu"),
                Campo("mensagem", "texto_longo", "Mensagem de erro (se apareceu)", rotulo_resumo="Mensagem",
                      exemplo="Cole aqui o texto exato da mensagem"),
            ]),
            Grupo("Frequência", [
                Campo("frequencia", "escolha", "Com que frequência", obrigatorio=True, rotulo_resumo="Frequência",
                      opcoes=("Sempre", "Às vezes", "Uma vez")),
                Campo("outras_pessoas", "etiquetas", "Acontece com outras pessoas?", obrigatorio=True,
                      rotulo_resumo="Outras pessoas", opcoes=("Só comigo", "Com outras também", "Não sei")),
                Campo("tentativas", "multipla", "O que você já tentou", rotulo_resumo="Já tentou",
                      opcoes=("Reiniciei o programa", "Reiniciei o computador", "Testei em outro arquivo",
                              "Testei em outro computador")),
            ]),
        ]),
        Etapa("Impacto e anexos", "Diga quanto isso atrapalha e anexe prints ou um vídeo curto, se tiver.", [
            Grupo("Impacto", [
                Campo("impacto", "opcoes_detalhadas", "Quanto isso atrapalha", obrigatorio=True,
                      rotulo_resumo="Impacto",
                      opcoes=(("Estou parado", "Não consigo continuar o trabalho"),
                              ("Consigo contornar", "Sigo trabalhando de outro jeito"),
                              ("Não atrapalha agora", "Pode entrar na fila normal"))),
                Campo("prazo", "data", "Prazo afetado", rotulo_resumo="Prazo",
                      ajuda="Se uma entrega próxima depende disso"),
            ]),
            Grupo("Anexos", [
                Campo("anexos", "anexos", "Prints e vídeos", rotulo_resumo="Anexos",
                      ajuda="PNG, JPG ou vídeo curto. Ajudam o TI a entender mais rápido."),
            ]),
            Grupo("Computador", [
                Campo("computador", "computador", "Informações do computador", rotulo_resumo="Computador"),
            ]),
        ]),
    ],
)
