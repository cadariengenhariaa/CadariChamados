# Arquitetura

Este documento descreve como o programa está montado e quais regras ele segue. Para alterar valores (IDs do FlowUp, token, lista da equipe), veja [configuracao.md](configuracao.md).

## Visão geral

```mermaid
flowchart LR
    U[Equipe] -->|abre chamado| APP[Abertura de Chamados.exe]
    T[Triagem] -->|designa e salva| APP
    APP -->|lê e grava| DB[(chamados.db)]
    APP -->|lê| CSV[nomes_equipe.csv]
    APP -->|lê| CFG[config.json]
    APP -->|cria e atualiza tarefas| FU[API do FlowUp]
    subgraph Pasta de dados na rede
        DB
        CSV
        CFG
        AN[anexos/]
        LG[logs/]
    end
    APP -->|copia imagens| AN
    APP -->|registra| LG
```

É um programa de desktop em Python (CustomTkinter), distribuído como um único `.exe` gerado pelo PyInstaller. Não existe servidor: cada pessoa roda a própria cópia do exe, e todas as cópias usam a mesma pasta de dados na rede.

## Módulos

| Arquivo | Responsabilidade |
|---|---|
| `src/chamados/__main__.py` | Ponto de entrada (`python -m chamados`). Fecha a tela do PyInstaller, configura o log e abre a janela principal; erros antes da janela abrir aparecem numa caixa de diálogo. Não abre uma segunda vez (ver `instancia.py`). |
| `src/chamados/config.py` | Ambiente (Testes ou Produção) e trava contra o ambiente errado, local da pasta de dados, leitura do `config.json`, valores padrão do FlowUp e configuração do log. |
| `src/chamados/categorias.py` | Categorias e assuntos do chamado regular (e do filtro da lista). |
| `src/chamados/formularios/` | Formulários definidos por dados: peças (`Campo`, `Grupo`, `Etapa`, `Formulario`), regras de exibição e validação, textos da descrição, gravação das respostas e o catálogo. Cada formulário é um arquivo (`relatar_problema.py`). Ver [formularios.md](formularios.md). |
| `src/chamados/database.py` | Todas as consultas ao SQLite. Nenhum outro módulo escreve SQL. |
| `src/chamados/equipe.py` | Sincroniza o `nomes_equipe.csv` com os usuários ativos do FlowUp a cada abertura. |
| `src/chamados/flowup_api.py` | Chamadas HTTP ao FlowUp. Trata redirecionamento, token recusado e falta de conexão e devolve mensagens curtas. |
| `src/chamados/servico.py` | Regras da integração: montar os dados (título com `[TESTE]` no ambiente de Testes), criar ou atualizar a tarefa, excluir chamado e tarefa, e registrar os chamados abertos por formulário (`registrar_formulario`). |
| `src/chamados/verificacao.py` | Verificação do computador: ambiente, pasta da rede, gravação, banco, lista da equipe, configuração e conexão com o FlowUp. Trava de uma verificação por vez (`iniciar_verificacao` / `concluir_verificacao`). |
| `src/chamados/instancia.py` | Instância única: mutex do Windows por ambiente (Testes e Produção podem ficar abertos juntos, mas nenhum duas vezes) e busca da janela já aberta para trazê-la para frente. |
| `src/chamados/interface/app.py` | Janela principal: carregamento em segundo plano, topo com abas, tema escuro, zoom (limitado ao que cabe na janela) e botão "Verificar computador". |
| `src/chamados/interface/rolagem.py` | Área com rolagem que só aparece quando a tela não cabe na altura (zoom alto ou janela pequena). |
| `src/chamados/interface/carregamento.py` | Tela de carregamento com a barra de progresso. |
| `src/chamados/interface/janela_verificacao.py` | Resultado da verificação do computador, com relatório para copiar. Modal; ao fechar, libera uma nova verificação. |
| `src/chamados/interface/dialogos.py` | Base das janelas secundárias (`JanelaModal`: bloqueia a janela de baixo até ser fechada) e caixas de mensagem e confirmação com a identidade visual da Cadari, no lugar das caixas do Windows. |
| `src/chamados/interface/escolha.py` | Tela "O que você precisa?" da aba Novo chamado: um cartão para o chamado regular e um para cada formulário do catálogo. |
| `src/chamados/interface/novo_chamado.py` | Chamado regular (abertura e encaminhamento). |
| `src/chamados/interface/formulario.py` | Tela genérica de formulário em etapas: desenha qualquer definição de `formularios`, valida ao avançar, mostra o resumo e a confirmação. |
| `src/chamados/interface/lista_chamados.py` | Aba "Chamados" (lista, filtros, detalhes, excluir e exportar). |
| `src/chamados/interface/comum.py` | Funções usadas por mais de uma tela (datas, ordenação de nomes, campo de calendário, trilha "Novo chamado > ..."). |
| `src/chamados/interface/tema.py` | Identidade visual: cores (claro, escuro), fonte Franklin Gothic Book, título com listra, rodapé, botões e campos, e as listas suspensas que completam enquanto se digita (`completar`). |
| `src/chamados/diagnostico_flowup.py` | Verificação da integração, para uso de quem mantém o sistema. Não faz parte do exe. Rodar com `scripts\diagnosticar_flowup.bat`. |
| `src/chamados/atualizar_testes.py` | Copia os dados de Produção para Testes, apagando os vínculos com o FlowUp. Não faz parte do exe. Rodar com `scripts\atualizar_testes.bat`. |

A regra de dependência é de cima para baixo: a interface usa o núcleo (`servico`, `database`, `equipe`, `verificacao`), o núcleo usa `flowup_api` e `config`, e nada do núcleo importa a interface. Assim os testes e o diagnóstico usam o núcleo sem abrir janela.

## Telas

Uma janela só, com duas abas. Antes dela aparecem a tela de abertura do PyInstaller (`assets/tela_abertura.png`, enquanto o exe se descompacta) e a tela de carregamento do programa, que verifica o computador e lê o banco e a lista da equipe. Se a rede não responder, a janela abre mesmo assim e mostra o problema.

### Novo chamado: escolha (`interface/escolha.py`)
Abre na tela "O que você precisa?", com um cartão para o **Chamado regular** e um para cada formulário do catálogo (hoje, **Relatar um problema**). Os formulários têm a trilha "Novo chamado > ..." para voltar. Trocar de aba não perde o que foi preenchido.

### Formulários em etapas (`interface/formulario.py`)
Etapas numeradas com barra de progresso, um grupo por coluna, validação ao avançar, resumo com Editar e confirmação com o protocolo. Detalhes e como criar um formulário novo: [formularios.md](formularios.md).

### Chamado regular (`interface/novo_chamado.py`)
Duas colunas, sem rolagem na janela mínima (1180 x 700):

| Coluna | Campos, na ordem de preenchimento |
|---|---|
| Solicitação | Solicitante; Categoria e Assunto (mesma linha); Tema; Descrição (ocupa a altura que sobra); Anexar imagem |
| Encaminhamento | Responsável; Data de entrega, Status inicial e Urgência (mesma linha); **Registrar chamado** e **Limpar** |

- Obrigatórios: solicitante e tema. Com responsável, a tarefa é criada no FlowUp ao registrar; sem responsável, o chamado aguarda a triagem.
- As categorias e os assuntos estão em `src/chamados/categorias.py` (ver [configuracao.md](configuracao.md#categorias-e-assuntos-do-formulário)).
- A imagem anexada é copiada para `saida\anexos\` na pasta de dados com o nome `<protocolo>_<nome original>`. No banco fica o caminho relativo (`anexos\C034_print.png`).

### Chamados (`interface/lista_chamados.py`)
- Filtros por texto (protocolo ou tema), status, categoria e pessoa, e exportação para CSV (UTF-8 com BOM, abre direto no Excel) com todas as colunas do banco.
- Painel de detalhes: título, resumo, descrição (ou, nos chamados de formulário, as respostas por etapa e um botão para cada anexo) e miniatura da imagem (clique abre no visualizador do Windows; a linha some quando não há anexo); Designado por e Responsável na mesma linha; Data de entrega, Status e Urgência na mesma linha; Observações da triagem; **Salvar** e **Excluir**.
- O responsável é obrigatório para salvar, porque toda tarefa do FlowUp precisa de um.

## Dados

### Pasta de dados

Produção: `Z:\Desenvolvimento\Dados\Chamados`; Testes: `Z:\Desenvolvimento\Dados\Chamados_Testes` (definidas em `AMBIENTES`, em `src/chamados/config.py`; a variável `CHAMADOS_PASTA_DADOS` troca a pasta por uma cópia local). Ver [ambientes.md](ambientes.md). A pasta `Z:\Desenvolvimento\Dados` reúne os dados de vários programas, um por subpasta. Dentro da pasta do Chamados, o que alimenta o programa fica separado do que ele produz:

| Item | Conteúdo |
|---|---|
| `entrada\config.json` | Token e IDs do FlowUp (confidencial) |
| `entrada\nomes_equipe.csv` | Pessoas que aparecem nas listas e o ID de cada uma no FlowUp (o programa atualiza pelo FlowUp) |
| `saida\chamados.db` | Banco SQLite com todos os chamados |
| `saida\anexos\` | Imagens anexadas aos chamados (criada no primeiro anexo) |
| `saida\logs\` | Um arquivo por usuário e mês, `AAAA-MM_<usuário do Windows>.log` |

No banco, o caminho do anexo fica relativo à pasta `saida` (`anexos\C034_print.png`).

### Tabela `chamados`

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `id` | inteiro | Chave automática |
| `protocolo` | texto, único | `C` + id com três dígitos (C001...C999, depois C1000) |
| `nome_solicitante` | texto | Nome escolhido na abertura (vem do `nomes_equipe.csv`) |
| `software`, `ferramenta`, `tema` | texto | Classificação e título do chamado |
| `descricao` | texto | Descrição livre; nos chamados de formulário, as respostas em texto |
| `data_hora` | timestamp | Abertura, gravada em UTC pelo SQLite. As telas mostram no horário de Brasília |
| `status` | texto | Não visto, Visto, Em execução, Solucionado, Não solucionado ou Fechado |
| `designado_por`, `responsavel` | texto | Nomes da lista da equipe |
| `data_entrega` | data | `AAAA-MM-DD` |
| `observacoes` | texto | Observações da triagem |
| `ultima_alteracao_por` | texto | Usuário do Windows que salvou por último |
| `caminho_imagem` | texto | Caminho do anexo, relativo à pasta de dados (absoluto em registros antigos) |
| `flowup_task_id` | inteiro | Número da tarefa no FlowUp. Vazio = tarefa ainda não criada |
| `urgencia` | texto | Baixa, Média, Alta ou Urgente (vai para a prioridade da tarefa) |
| `respostas` | texto (JSON) | Formulário usado na abertura: `{"formulario", "versao", "respostas"}`. Vazio no chamado regular (2.6.0) |

Os nomes são gravados como texto. Se uma pessoa for renomeada no `nomes_equipe.csv`, os chamados antigos continuam com o nome antigo.

## Integração com o FlowUp

API pública: `https://api.flowup.me/v1/...`, documentação em https://api.flowup.me/swagger. Autenticação por token Bearer (ver [configuracao.md](configuracao.md#token-do-flowup)).

### Quando cada chamada acontece

| Ação na tela | Condição | Chamada |
|---|---|---|
| Salvar (Designar ou Salvar Modificações) | chamado sem `flowup_task_id` | `POST /v1/Task/Create` e grava o número devolvido em `flowup_task_id` |
| Salvar | chamado com `flowup_task_id` | `PUT /v1/Task/Update` |
| Fechar Chamado | chamado com `flowup_task_id` | `PUT /v1/Task/Update` com o status configurado para "Fechado" |

O banco é gravado **antes** da chamada à API. Se o FlowUp falhar, o chamado fica salvo, a mensagem de erro explica o motivo e basta salvar de novo para tentar outra vez. A decisão entre criar e atualizar olha só o `flowup_task_id`; até a versão 1.x ela olhava o responsável, o que impedia nova tentativa depois de uma falha (ver o histórico em [manutencao.md](manutencao.md#histórico-de-incidentes)).

### Dados enviados

| Campo do FlowUp | Valor |
|---|---|
| `Title` | `Chamado <protocolo> - <tema>` |
| `ProjectId`, `BoardId` | `projeto_id` e `quadro_id` do `config.json` (151 e 2271) |
| `StatusId` | status escolhido na tela, convertido pela tabela abaixo |
| `UserId` | ID do responsável no `nomes_equipe.csv` |
| `FollowerUsers` | ID do solicitante (se estiver na lista) + `seguidores_fixos` do `config.json` |
| `StartDate`, `EndDate` | dia da entrega, das 08:00 às 18:00. Sem data, o momento do salvamento |
| `Tags` | tag "Chamados" (`tag` do `config.json`) |
| `Description` | protocolo, solicitante, software, ferramenta, descrição e observações da triagem, em HTML simples (desde a 2.1). Nos chamados de formulário, as respostas separadas por etapa no lugar da descrição (2.6.0) |
| `Comments` | vazio (a API ignora este campo) |

Os demais campos (`IsGantt`, `IgnoreHours`, `EstimatedEffort`, `FollowerTeams`, `ServiceId`...) repetem os valores aceitos pela API desde a primeira versão da integração.

### Status

Desde a versão 2.2 o programa usa os mesmos status do quadro do FlowUp, lidos a cada abertura (`servico.carregar_status`). Se o FlowUp não responder, valem os do `config.json`.

| Status | ID no quadro 2271 |
|---|---|
| Novas | 11583 |
| Em andamento | 11585 |
| Pendência Interna | 11677 |
| Finalizadas (final) | 11584 |

Chamados gravados com os status antigos são convertidos ao abrir o programa (`database.STATUS_ANTIGOS`): Não visto e Visto viram Novas, Em execução vira Em andamento, Solucionado e Fechado viram Finalizadas, Não solucionado vira Pendência Interna.

### O que a integração não faz
- Não lê nada de volta do FlowUp. Se alguém mudar o status ou o responsável direto no FlowUp, o programa não fica sabendo.
- Não envia a imagem anexada.
- Não apaga tarefas. Se uma tarefa for apagada no FlowUp, a próxima atualização daquele chamado devolve "Tarefa não encontrada" (já acontece com C021 e C022).

## Log

`configurar_log()` (em `src/chamados/config.py`) grava em `logs\AAAA-MM_<usuário>.log` na pasta de dados; se a rede não estiver acessível, usa `%TEMP%\chamados_logs`. Ficam registrados: a abertura do programa com a versão, cada chamada ao FlowUp com o código HTTP e o início da resposta, e qualquer erro, inclusive os que acontecem dentro das telas.

## Limitações conhecidas

- **SQLite em pasta de rede.** Funciona para o volume atual (dezenas de chamados por ano, poucas gravações simultâneas), mas o SQLite não foi feito para acesso concorrente por rede. Evite deixar o banco aberto no DB Browser enquanto a equipe usa o programa e mantenha backup ([manutencao.md](manutencao.md#backup)).
- **Token legível por quem acessa o Z:.** O `config.json` precisa ser lido pelo exe de cada pessoa. Quem tem acesso à pasta consegue ver o token.
- **Interface e rede na mesma linha de execução.** As chamadas ao FlowUp travam a janela por alguns segundos (no máximo `timeout_segundos`).
