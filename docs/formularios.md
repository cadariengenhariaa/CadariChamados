# Formulários

A aba **Novo chamado** abre na tela "O que você precisa?". Cada cartão leva a um formulário:

| Cartão | O que abre | Para quê |
|---|---|---|
| Chamado regular | `interface/novo_chamado.py` (a tela de sempre) | Pedidos e atividades para a equipe: famílias, template, download de disciplinas |
| Relatar um problema | Formulário em etapas, definido em `src/chamados/formularios/relatar_problema.py` | Erro em programa, computador, rede ou acesso da Cadari |

Os formulários em etapas são **definidos por dados**: o arquivo do formulário só diz quais etapas, grupos e campos existem. Quem desenha a tela, valida, grava e manda para o FlowUp é o mesmo código para todos. Criar um formulário novo não exige mexer nas telas.

## Como o formulário funciona para quem usa

1. Cada etapa mostra seus grupos lado a lado, sem rolagem.
2. **Avançar** confere a etapa: o que falta aparece em vermelho embaixo do campo.
3. A última etapa leva ao **Resumo**, com **Editar** em cada bloco. **Enviar chamado** grava e mostra o protocolo.
4. O solicitante já vem com o nome escolhido no chamado regular, e as informações do computador vêm da verificação feita na abertura.
5. Na etapa de anexos, **Ctrl+V** cola um print copiado (Win + Shift + S).

## O que acontece ao enviar

`servico.registrar_formulario`:

- grava as colunas de sempre: `tema` (campo indicado em `campo_titulo`), `software` (categoria), `ferramenta` (assunto), `descricao` (as respostas em texto, que os exes antigos também leem) e `urgencia` (pela regra `urgencia` do formulário);
- grava o JSON das respostas na coluna `respostas` (`{"formulario": id, "versao": n, "respostas": {...}}`);
- copia os anexos para `saida\anexos\` como `<protocolo>_<n>_<nome>`; a primeira imagem vira a miniatura do chamado;
- dá ao chamado o **responsável padrão da equipe da categoria** (`responsaveis_padrao` no `config.json`; o Relatar um problema é Suporte TI, então vai para o TI) e cria a tarefa no FlowUp na hora. Sem responsável padrão, o chamado aguarda a triagem na aba Chamados e a tarefa é criada quando alguém escolhe o responsável e salva. Nos dois casos a descrição da tarefa leva as respostas separadas por etapa.

Nos detalhes do chamado, as respostas aparecem por etapa no lugar da caixa de descrição, com um botão para abrir cada anexo.

## Criar um formulário novo

1. Copie `src/chamados/formularios/relatar_problema.py` com um nome novo, sem acento (ex.: `pedir_acesso.py`).
2. Ajuste o `Formulario`:

| Campo | Para quê |
|---|---|
| `id` | Identificador gravado no banco. Não mude depois de usar |
| `versao` | Aumente quando mudar campos; os chamados antigos guardam a versão com que foram abertos |
| `nome`, `descricao`, `exemplos`, `icone` | Cartão da tela de escolha (`icone`: `alerta` ou `pedido`) |
| `categoria`, `assunto` | Colunas `software` e `ferramenta` (filtro de categorias da lista) |
| `campo_titulo` | Campo que vira o tema do chamado e o título da tarefa |
| `urgencia` | Opcional: `("id_do_campo", {"resposta": "Urgência"})` |
| `aviso_envio`, `texto_confirmacao` | Textos do resumo e da confirmação |
| `etapas` | Lista de `Etapa(título, instrução, grupos)`; cada `Grupo(título, campos)` vira uma coluna |

3. Cada `Campo(id, tipo, rótulo, ...)` aceita:

| Opção | Uso |
|---|---|
| `obrigatorio` | Cobra o campo ao avançar |
| `opcoes` | Opções das listas e escolhas; em `opcoes_detalhadas`, pares `(texto, explicação)` |
| `ajuda`, `exemplo` | Linha pequena abaixo do rótulo e texto cinza dentro do campo vazio |
| `mostrar_se` | `{"outro_campo": ("valor1", "valor2")}`: o campo só aparece com essas respostas |
| `minimo` | Passos: quantidade mínima |
| `maximo` | Texto: limite de caracteres |
| `rotulo_resumo` | Nome curto no resumo e na descrição da tarefa |

Tipos de campo: `texto`, `texto_longo`, `lista`, `escolha` (botões lado a lado), `etiquetas`, `opcoes_detalhadas`, `multipla` (caixas de marcar), `data`, `pessoa` (lista da equipe), `passos`, `anexos` e `computador` (automático).

4. Inclua o formulário em `_catalogo()`, no fim de `src/chamados/formularios/__init__.py`. A ordem da lista é a ordem dos cartões.
5. Rode `scripts\testar.bat`. Uma definição errada (tipo desconhecido, lista sem opções, dependência de campo que não existe) já falha nos testes e na abertura do programa.
6. Abra pelo código (`scripts\executar.bat`, ambiente de Testes) e confira na janela mínima se cada etapa cabe sem rolar. Se não couber, mova campos entre grupos ou divida a etapa.

Regras para caber na tela: no máximo três grupos por etapa e, por grupo, algo como cinco campos curtos ou dois longos.
