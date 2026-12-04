# 0004. Formulários definidos por dados

**Data:** novembro de 2026 · **Situação:** aceita · **Tarefa:** S02 (Chamados x Formulário de erros)

## Contexto

O Novo chamado tinha um formulário só, com categoria, assunto, tema e descrição livre. Para problemas em programas e computadores, o TI precisava trocar várias mensagens com a pessoa até entender o sistema afetado, onde e como o erro acontece. A tarefa S02 pede um formulário padrão para relatar problemas, e a ideia é poder criar outros formulários depois (acesso, instalação, sugestões) sem refazer a tela.

## Decisão

- Cada formulário é uma definição em Python (`src/chamados/formularios/<nome>.py`): etapas, grupos e campos com tipo, obrigatoriedade, opções e condições de exibição.
- Um módulo do núcleo (`chamados.formularios`) aplica as regras para qualquer formulário: exibição condicional, validação, texto e HTML da descrição e conversão nas colunas do chamado. Uma tela genérica (`interface/formulario.py`; desde a decisão 0005, `web/formulario.js`) desenha qualquer definição.
- As respostas vão em JSON na coluna nova `respostas`, junto com o id e a versão do formulário. As colunas de sempre (tema, categoria, assunto, descrição, urgência) continuam preenchidas, para a lista, os filtros, o FlowUp e os exes antigos funcionarem sem mudança.
- O chamado regular continua com a tela própria e vira um cartão da tela de escolha, ao lado de Relatar um problema.
- Chamados abertos por formulário entram sem responsável e seguem a triagem normal.

## Alternativas descartadas

- **Uma tela nova escrita à mão para o formulário de erros:** resolve a S02, mas cada formulário futuro repetiria o trabalho de tela, validação e gravação.
- **Uma coluna por campo no banco:** cada formulário novo exigiria mudar a tabela, e os campos de um formulário ficariam vazios nos chamados dos outros.
- **Definições em JSON na pasta da rede, sem gerar exe novo:** mais flexível, mas um arquivo errado quebraria a tela de toda a equipe. Pode vir depois, com o mesmo formato e a validação de `registrar`.

## Consequências

- Versão 2.6.0. O banco ganha a coluna `respostas` sozinho na primeira abertura; os exes anteriores ignoram a coluna.
- Formulário novo: um arquivo de definição e uma linha no catálogo ([docs/formularios.md](../../docs/formularios.md)), mais o exe novo.
- O formulário precisa caber na janela mínima: no máximo três grupos por etapa.
