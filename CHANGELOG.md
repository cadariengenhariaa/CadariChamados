# Histórico de versões

Formato: a versão mais nova primeiro. Cada versão distribuída deve ter uma entrada aqui e o mesmo número em `__version__` no `src/chamados/__init__.py`.

## Não publicado

### Alterado
- Telas refeitas em HTML e CSS, numa janela com o motor do Edge (pywebview + WebView2), no lugar do CustomTkinter. A aparência e o funcionamento são os mesmos; decisão em `design/decisoes/0005-interface-pywebview.md`.
- Zoom sem falhas no desenho: a janela não fica mais "craquelada" nem mostra o que está atrás enquanto o zoom muda. Vai de 70% a 180%, e as telas se reorganizam pela largura (uma coluna, colunas da lista que saem, filtros que quebram de linha) em vez de limitar o zoom.
- A janela não trava mais enquanto o programa fala com o FlowUp ou com a pasta da rede: o botão mostra "Registrando...", "Salvando..." etc. e o resto continua respondendo.
- Tela de carregamento numa janela pequena, de tamanho fixo e no centro do monitor onde está o mouse, sem a barra com minimizar, maximizar e fechar, e no tema escolhido (no escuro, não fica mais azul). A janela principal aparece já pronta, no tamanho de sempre.
- Os filtros da aba Chamados se aplicam sozinhos, sem botão; a busca espera a pessoa parar de digitar.
- O executável ficou menor (cerca de 24 MB).

### Removido
- Bibliotecas customtkinter, tkcalendar e babel. Os campos de data usam o calendário do próprio Windows/Edge.

## 2.6.0 (dezembro de 2026)

### Adicionado
- Tela "O que você precisa?" no **Novo chamado** (tarefa S02), com um cartão para o **Chamado regular** (o formulário de sempre) e um para cada formulário em etapas.
- Formulário **Relatar um problema**: sistema ou equipamento afetado, onde acontece, passo a passo, o que deveria acontecer e o que aconteceu, frequência, impacto, anexos (Ctrl+V cola um print) e as informações do computador, preenchidas sozinhas. Tem resumo para conferir antes de enviar. O chamado entra como Suporte TI e a urgência vem do impacto.
- Formulários definidos por dados (`src/chamados/formularios/`): um formulário novo é um arquivo de definição ([docs/formularios.md](docs/formularios.md), decisão em `design/decisoes/0004-formularios-definidos-por-dados.md`).
- Coluna `respostas` no banco, criada sozinha na primeira abertura. Os exes anteriores ignoram a coluna.
- Nos detalhes do chamado e na descrição da tarefa do FlowUp, as respostas do formulário aparecem separadas por etapa, com botão para abrir cada anexo.
- Listas suspensas completam enquanto se digita, como no Excel: "He" já mostra Henrique (tarefa S04). Não diferencia maiúscula nem acento e também acha pelo sobrenome.
- Tab e Shift+Tab trocam de campo também nas caixas de texto; Enter numa lista confirma e vai para o próximo campo.
- Marca do Controle de Chamados no topo da janela e na tela de carregamento (`assets/marca_chamados_negativa.png`).
- Responsável padrão por equipe (tarefa S06): chamados de Suporte TI vão para a pessoa com o e-mail do TI; de Revit, Dynamo e AutoCAD, para a pessoa com o e-mail do BIM; Office e Outros ficam para a triagem. Os e-mails ficam em `responsaveis_padrao` no `config.json`. No chamado regular o Responsável já vem preenchido e pode ser trocado; o Relatar um problema já sai com o responsável do TI e cria a tarefa no FlowUp.

### Alterado
- Novo chamado sem rolagem (tarefa S04): Categoria e Assunto na mesma linha, a descrição ocupa a altura que sobra e **Registrar chamado** e **Limpar** ficam logo abaixo do encaminhamento.
- Painel de detalhes do chamado agrupado: Designado por e Responsável na mesma linha; Data de entrega, Status e Urgência em outra. A linha da imagem só aparece quando o chamado tem anexo.
- Zoom: vai só até onde as telas cabem na largura da janela (maximizada chega a 160%). Quando a altura não basta, aparece uma barra de rolagem; na lista, as colunas menos importantes saem antes de ficarem cortadas; os filtros encolhem e o Exportar CSV continua visível. Usuário e zoom passaram para a barra de baixo.

### Removido
- Campo **Observações da triagem** do novo chamado. As observações continuam nos detalhes do chamado, na aba Chamados.

## 2.5.0 (novembro de 2026)

### Adicionado
- Uma verificação do computador por vez (tarefa S05). Ao clicar em **Verificar computador** com outra em andamento, aparece "Já existe uma verificação em andamento. Finalize-a antes de iniciar uma nova." A verificação vale até a janela de resultado ser fechada.
- Instância única: o programa não abre duas vezes no mesmo computador. Abrir de novo traz a janela já aberta para frente e mostra um aviso. Testes e Produção podem ficar abertos ao mesmo tempo.
- Janelas secundárias modais: a verificação do computador, as mensagens e as confirmações bloqueiam a janela principal até serem fechadas.

### Alterado
- As caixas de mensagem do Windows (erros, avisos e a confirmação de exclusão) foram trocadas por caixas com a identidade visual da Cadari: topo azul com o check dourado, linha dourada e rodapé diagonal, nos temas claro e escuro. Na exclusão, o botão destacado é **Cancelar**.
- A janela de verificação do computador ganhou o rodapé diagonal e o ícone da Cadari.

## 2.4.0 (novembro de 2026)

### Adicionado
- Ambientes de **Testes** e **Produção**, cada um com pasta de dados, `config.json` e quadro do FlowUp próprios (tarefa S01, decisão em `design/decisoes/0003-ambientes-testes-e-producao.md`, fluxo em `docs/ambientes.md`).
- Pasta de dados de Testes `Z:\Desenvolvimento\Dados\Chamados_Testes`, ligada ao quadro TESTES GERAL (2815) do projeto Desenvolvimento no FlowUp.
- `scripts\gerar_executavel.bat testes|producao`: o ambiente fica gravado no exe. O de Testes se chama `Abertura de Chamados (TESTES).exe` e fica em `Executaveis\Testes`.
- No ambiente de Testes, faixa laranja "AMBIENTE DE TESTES" no topo, `[TESTES]` no título e aviso na tela de carregamento.
- Trava na abertura: o programa não abre se o ambiente do exe, a pasta de dados e o `config.json` (campo novo `"ambiente"`) não combinarem, nem se o Testes estiver com o quadro de Produção.
- Item "Ambiente" na verificação do computador e no diagnóstico.
- Em Testes, os chamados novos ganham `[TESTE]` no começo do tema e as tarefas do FlowUp, no começo do título.
- `scripts\atualizar_testes.bat`: copia banco, anexos e lista da equipe de Produção para Testes, apagando na cópia os vínculos com as tarefas do FlowUp.

### Alterado
- Rodar pelo código-fonte agora usa o ambiente de Testes por padrão. Para Produção: `set CHAMADOS_AMBIENTE=producao`.
- O log de abertura registra o ambiente.

### Migração
- Nada muda para a equipe: Produção continua na mesma pasta e com o mesmo `config.json` (sem o campo `"ambiente"`, vale Produção).
## 2.3.3 (novembro de 2026)

### Adicionado
- Campo **Urgência** (Baixa, Média, Alta, Urgente) no novo chamado e nos detalhes do chamado. Vai para a prioridade da tarefa no FlowUp. Chamados abertos antes ficam sem urgência e não enviam prioridade.
- Assunto "Download de disciplinas complementares" na categoria Revit (chamado C052).

### Corrigido
- Ao mudar o zoom, a tela escondida reaparecia por cima da aba aberta e a janela parecia trocar de aba sozinha. Agora a aba ativa é reposta depois de cada mudança de zoom.

### Alterado
- Fontes da interface 2 pixels maiores (menus, campos, botões, tabela e calendário) e linhas da tabela mais altas.
- Em Novo chamado, **Data de entrega**, **Status inicial** e **Urgência** ficam na mesma linha; nos detalhes do chamado, Status e Urgência ficam lado a lado.
- O banco ganha a coluna `urgencia` sozinho na primeira abertura da 2.3.3 (os exes anteriores continuam funcionando com ela).
- Janela inicial maior (até 1480 x 920, sem passar do tamanho da tela) e botões mais largos para caber o texto maior.

## 2.3.2 (novembro de 2026)

### Alterado
- Os dados passaram para `Z:\Desenvolvimento\Dados\Chamados`, a pasta que reúne os dados dos programas internos. Dentro dela, o que alimenta o programa fica em `entrada\` (`config.json`, `nomes_equipe.csv`) e o que ele produz fica em `saida\` (`chamados.db`, `anexos\`, `logs\`).
- O executável passou a ser distribuído em `Z:\Biblioteca\Padronização\Cadari\Executaveis`, pasta que toda a equipe acessa. O programa não depende do lugar do exe.
- Pacote da Release passou a se chamar `CadariChamados-vX.Y.Z.zip` (o repositório se chama CadariChamados).
- Mensagens da verificação do computador apontam para a nova pasta.

### Migração
- Exe 2.3.x procura os dados no caminho antigo e não funciona mais: todos precisam do exe 2.3.2.
- Os dados existentes foram copiados da pasta antiga; nada foi apagado nela.

## 2.3.1 (novembro de 2026)

### Alterado
- Repositório no Padrão de repositórios da Cadari (decisão em `design/decisoes/0001-padrao-de-repositorio.md`): código em `src/chamados/`, testes em `tests/` (um arquivo por módulo), comandos em `scripts\` e `Makefile` na raiz.
- Ponto de entrada passou de `main.py` para `src/chamados/__main__.py` (`python -m chamados` ou `scripts\executar.bat`).
- A versão fica só em `src/chamados/__init__.py` (`__version__`); `config.VERSAO` lê de lá.
- Imports internos do pacote passaram a ser absolutos (`from chamados.config import ...`).
- Receita do executável movida para `scripts\abertura_de_chamados.spec`, chamada por `scripts\gerar_executavel.bat`, que também gera o `.zip` da versão para a Release.
- Diagnóstico do FlowUp movido de `ferramentas/` para o pacote (`chamados.diagnostico_flowup`), rodado por `scripts\diagnosticar_flowup.bat`.
- Documentação renomeada: `docs/desenvolvimento.md` e `docs/manutencao.md`. README reescrito pelo modelo do padrão.
- `pyinstaller` saiu de `requirements.txt` e foi para `requirements-dev.txt`, junto com `coverage`.
- `.gitignore`, `.gitattributes` (CRLF nos `.bat`) e modelo de Pull Request (`.github/`) padrão.
- Nenhuma mudança de comportamento.

### Removido
- Cópias antigas dos módulos na raiz (`Bugs.py`, `config.py`, `database.py`, `equipe.py`, `flowup_api.py`, `janelas.py`, `servico.py`, `tema.py`, `verificacao.py`) e a pasta `matriz/`, que repetiam o que já estava em `chamados/` e `assets/`.

## 2.3.0 (outubro de 2026)

### Organização do código
- Código movido para o pacote `chamados/` (núcleo) e `chamados/interface/` (telas). O antigo `janelas.py` foi dividido em uma tela por arquivo, e as categorias do formulário foram para `chamados/categorias.py`.
- Ponto de entrada renomeado de `Bugs.py` para `main.py`; a pasta `matriz/` passou a se chamar `assets/` e guarda só as imagens usadas pelo programa.
- Nenhuma mudança de comportamento.

### Adicionado
- Verificação do computador (`verificacao.py`): pasta da rede, permissão de gravação, banco, lista da equipe, configuração e conexão com o FlowUp. Roda sozinha na abertura e pelo botão "Verificar computador" no topo, com relatório que pode ser copiado para um chamado de Suporte TI.
- Aviso na tela de carregamento quando uma etapa passa de 15 segundos.

### Corrigido
- A abertura podia ficar parada na tela de carregamento por mais de um minuto em computadores sem acesso ao FlowUp (duas consultas esperando 30 s cada). Agora a conexão é testada com limite de 8 s e, se falhar, o programa abre usando a lista da equipe e os status salvos.
- A tela de abertura do PyInstaller é fechada logo no início, para não esconder mensagens de erro do Windows; falhas antes da janela abrir aparecem numa caixa de diálogo e vão para o log.
- O log não cria mais a pasta de dados quando ela não existe.

## 2.2.0 (outubro de 2026)

### Alterado
- Status iguais aos do quadro do FlowUp (Novas, Em andamento, Pendência Interna, Finalizadas), lidos do FlowUp a cada abertura. Os status antigos do banco são convertidos automaticamente (Não visto e Visto: Novas; Em execução: Em andamento; Solucionado e Fechado: Finalizadas; Não solucionado: Pendência Interna). O botão "Fechar chamado" saiu: basta escolher Finalizadas e salvar.
- Nenhum texto em itálico; destaques em negrito.
- Tema escuro quase preto em toda a interface (topo, rodapé, tela de carregamento, calendário). A escolha de tema fica salva por pessoa.
- Calendários com a fonte, o tamanho e as cores dos demais campos, nos dois temas.

### Adicionado
- Listas de seleção: a rolagem do mouse troca o item, as setas sobem e descem e digitar uma letra pré-seleciona o primeiro nome com essa inicial (letras seguidas formam o começo do nome; a mesma letra repetida passa para o próximo).
- Os campos "Software" e "Ferramenta" passaram a se chamar "Categoria" e "Assunto" (no formulário, no filtro e na descrição da tarefa no FlowUp). Nova categoria "Suporte TI", com os assuntos: Programas internos, Sugestão de automação, Instalação e atualização, Acesso e permissões, Rede e VPN, FlowUp, Computador e periféricos, E-mail e comunicação, Licenças e Outros.
- Zoom com Ctrl + rolagem do mouse (ou Ctrl + / Ctrl - ; Ctrl 0 volta a 100%), de 80% a 160%, salvo por pessoa.

## 2.1.0 (outubro de 2026)

### Alterado
- Nova interface com a identidade visual da Cadari (paleta, Franklin Gothic Book, marca, títulos com listra para tópicos, rodapé com linhas diagonais) e tema claro e escuro.
- Tudo em uma janela: aba "Novo chamado" (abertura e encaminhamento na mesma tela) e aba "Chamados" (lista com filtros e painel de detalhes).
- Tela de carregamento nova, com a etapa atual, a porcentagem e barra de progresso. A tela do PyInstaller (`matriz/tela_abertura.png`) também foi refeita.
- A descrição do chamado (e as observações da triagem) agora vai para a descrição da tarefa no FlowUp, em vez do campo de comentários que a API ignorava.
- Exportação para CSV usa ponto e vírgula, para abrir direto no Excel em português.

### Adicionado
- Lista da equipe sincronizada com os usuários ativos do FlowUp a cada abertura (`equipe.py`). Pode ser desligada com `"sincronizar_equipe": false` no `config.json`.
- Excluir chamado (também exclui a tarefa no FlowUp e o anexo).
- `servico.py` com as regras da integração separadas das telas, e `tema.py` com cores e componentes.
- Marca em `matriz/marca_policromia.png` e `matriz/marca_negativa.png`.

## 2.0.0 (outubro de 2026)

Versão de recuperação da integração com o FlowUp e de preparação do projeto para o GitHub. Detalhes do incidente em [docs/manutencao-e-problemas.md](docs/manutencao-e-problemas.md#histórico-de-incidentes).

### Corrigido
- Criação e atualização de tarefas: o programa passou a usar o endereço atual da API do FlowUp (`https://api.flowup.me/v1/Task/...`). O endereço antigo foi desativado pela FlowUp entre junho e agosto de 2026.
- Nova tentativa depois de falha: a decisão entre criar e atualizar a tarefa passou a olhar o número da tarefa (`flowup_task_id`), e não o responsável. Chamados que ficaram sem tarefa (C032 e C033) passam a ser criados ao salvar de novo.
- IDs de status: os valores fictícios (12345 a 12348) foram trocados pelos status reais do quadro. "Não solucionado" vai para Pendência Interna; "Solucionado" e "Fechado" vão para Finalizadas; "Em execução" vai para Em andamento.
- Fechar Chamado agora leva a tarefa para Finalizadas no FlowUp e avisa se não conseguir (antes usava um ID de status inexistente e não conferia a resposta).
- Anexos: as imagens eram copiadas para a pasta temporária do executável e se perdiam ao fechar o programa. Agora ficam em `Banco de dados\anexos`, com caminho relativo no banco.
- Lista "Ver Todos os Chamados": o primeiro nome em ordem alfabética sumia dos filtros e da janela de detalhes.
- Tela de carregamento ficava girando para sempre quando o Z: não estava acessível. Agora o programa abre e mostra o erro.
- Respostas de erro da API apareciam como página HTML inteira na mensagem. Agora a mensagem é curta e o detalhe vai para o log.

### Alterado
- Token e IDs do FlowUp saíram do código e foram para `config.json` na pasta de dados. Trocar token, quadro, status ou seguidores não exige mais recompilar.
- Seguidores fixos das tarefas: só Renata (ID 10). O ID 31, que era do Paulo, passou a ser do Lucas Gomes no FlowUp e foi retirado.
- `nomes_equipe.csv` sincronizado com os usuários ativos do FlowUp: ID 31 virou Lucas Gomes, ID 68 virou Bruno Constantino; saíram Paloma, Fernanda Marques e Pedro Antônio Ribeiro Teixeira; entraram Fernando, Ana Elisa, Joyce Sabino, Marinês Viana e Pedro Oliveira. Chamados antigos com responsável "Paulo" (C001, C003, C007, C008, C016) mostram "Selecione o Nome" ao serem abertos.
- Uma única mensagem ao salvar, dizendo o que aconteceu no banco e no FlowUp.
- Ícone e tela de abertura passaram para `matriz/` (antes eram lidos da pasta de dados). O `.spec` usa caminhos relativos ao próprio arquivo.
- `requirements.txt` refeito só com o que o programa usa (antes era a lista de outro ambiente, sem o `pendulum`).
- Versão exibida na barra de título.

### Adicionado
- `config.py`: pasta de dados, versão, leitura do `config.json` e log em um só lugar. A variável `CHAMADOS_PASTA_DADOS` permite testar com uma cópia dos dados.
- Log em `Banco de dados\logs`, um arquivo por usuário e mês, com as chamadas ao FlowUp e os erros das telas.
- `ferramentas/diagnostico_flowup.py`: verificação somente leitura da integração e geração de token novo.
- Testes automáticos em `testes/`.
- README, documentação em `docs/`, `.gitignore`, `.gitattributes` e `config.example.json`.

### Removido
Arquivos da versão 1.x que não fazem parte do projeto e devem ser apagados da pasta antes de publicar no GitHub:
- `build\`, `dist\` (recriados a cada compilação), `venv\` (criado em outro computador, apontando para `C:\Users\paulo.victor`; não funciona em outra máquina) e `erros\` (logs vazios de 2025).
- `Ver tarefa.py` (script de teste com o token escrito no código e o endereço antigo da API).
- `Status.csv` (IDs de status, agora no `config.json`).
- `LEIA ANTES DE RECOMPILAR.docx`, `Diagnostico flowup e limpeza.md` e a pasta `Guia relatório de bugs\` (conteúdo útil incorporado em `docs/`; os guias de Dynamo não eram deste projeto e as explicações descreviam a versão antiga).
- `Thumbs.db` em `Banco de dados\` e em `matriz\`.
- Função `_criar_csv_exemplo` em `Bugs.py` (nunca era chamada).

## Histórico anterior

Reconstituído a partir das datas dos arquivos e do banco em outubro de 2026.

- **Outubro de 2025:** primeira versão (formulário com banco SQLite). Guias de uso e os primeiros logs são desse mês.
- **Janeiro de 2026:** integração com o FlowUp. Primeira tarefa criada em 15/01/2026 (C001).
- **Março de 2026:** banco passou a ser lido da pasta `Banco de dados` na rede por caminho fixo; tela de abertura e executável "Abertura de Chamados" (compilação de 20/03/2026).
- **Junho de 2026:** última tarefa criada pelo endereço antigo da API (C031, 03/06/2026).
