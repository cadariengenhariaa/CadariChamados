# Configuração

Tudo o que muda de ambiente para ambiente, ou ao longo do tempo, fica fora do código: na pasta de dados da rede (`config.json` e `nomes_equipe.csv`) ou em `src/chamados/config.py`. Alterações no `config.json` e no `nomes_equipe.csv` **não exigem recompilar** o programa.

## Pasta de dados

Definida em `src/chamados/config.py`:

```python
AMBIENTES = {
    "producao": {"nome": "Produção", "pasta_dados": r"Z:\Desenvolvimento\Dados\Chamados"},
    "testes": {"nome": "Testes", "pasta_dados": r"Z:\Desenvolvimento\Dados\Chamados_Testes"},
}
```

Cada ambiente tem a própria pasta. O exe usa o ambiente gravado na geração; o código usa Testes, a não ser com `CHAMADOS_AMBIENTE=producao`. Detalhes em [ambientes.md](ambientes.md).

Dentro dela ficam `entrada\` (`config.json` e `nomes_equipe.csv`, o que alimenta o programa) e `saida\` (`chamados.db`, `anexos\` e `logs\`, o que o programa produz). Para testes, crie as duas subpastas na pasta local.

Se a pasta mudar de lugar na rede, altere o dicionário, recompile e distribua o exe novo. A variável de ambiente `CHAMADOS_PASTA_DADOS` substitui a pasta do ambiente sem mexer no código (cópia local).

| Variável de ambiente | Uso |
|---|---|
| `CHAMADOS_AMBIENTE` | Ambiente ao rodar pelo código: `testes` (padrão) ou `producao`. O exe ignora esta variável |
| `CHAMADOS_PASTA_DADOS` | Usa outra pasta de dados (cópia local) |
| `CHAMADOS_FLOWUP_TOKEN` | Usa outro token sem editar o `config.json` |

## config.json

Fica em `entrada\` na pasta de dados de cada ambiente e **não vai para o GitHub**. O modelo está em `config.example.json` na raiz do repositório, com o token vazio (token vazio = integração desligada) e `"ambiente": "testes"`.

O campo `ambiente`, no topo do arquivo (fora de `flowup`), diz de qual ambiente é a pasta: `testes` ou `producao`. Sem ele, vale `producao`. O programa não abre se o campo não combinar com o exe (ver [ambientes.md](ambientes.md#trava-contra-o-ambiente-errado)).

```json
{
  "flowup": {
    "url_base": "https://api.flowup.me",
    "versao_api": "v1",
    "token": "<token gerado conforme a seção Token do FlowUp>",
    "projeto_id": 151,
    "quadro_id": 2271,
    "tag": {"Id": 286, "Name": "Chamados", "Color": "#ff4500", "Active": true},
    "seguidores_fixos": [10],
    "status": {
      "Novas": 11583,
      "Em andamento": 11585,
      "Pendência Interna": 11677,
      "Finalizadas": 11584
    },
    "status_final": "Finalizadas",
    "sincronizar_equipe": true,
    "timeout_segundos": 30,
    "responsaveis_padrao": {"TI": "<e-mail do TI>", "BIM": "<e-mail do BIM>"}
  }
}
```

| Campo | O que é | Valor atual |
|---|---|---|
| `url_base` | Endereço da API pública do FlowUp, sem barra no final | `https://api.flowup.me` |
| `versao_api` | Versão usada nos endereços (`/v1/Task/Create`) | `v1` |
| `token` | Token de acesso à API (ver abaixo) | só no arquivo da rede |
| `projeto_id` | Projeto onde as tarefas são criadas | 151 (SETOR DE QUALIDADE) |
| `quadro_id` | Quadro dentro do projeto | 2271 (CHAMADOS e PROTOCOLOS); em Testes, 2815 (TESTES GERAL, projeto 1273) |
| `tag` | Etiqueta aplicada a toda tarefa | 286, "Chamados" |
| `seguidores_fixos` | IDs de usuários que seguem todas as tarefas, além do solicitante | `[10]` (Renata) |
| `status` | Status do quadro e seus IDs, usados quando o FlowUp não responde na abertura | ver tabela em [arquitetura.md](arquitetura.md#status) |
| `status_final` | Status que encerra o chamado | Finalizadas |
| `prioridades` | Urgências da tela e o valor de cada uma no campo `Priority` da tarefa (0 a 3). A ordem é a da lista. Confira no FlowUp se o nome combina com o valor | Baixa 0, Média 1, Alta 2, Urgente 3 |
| `sincronizar_equipe` | Atualiza o `nomes_equipe.csv` pelo FlowUp a cada abertura | `true` |
| `timeout_segundos` | Tempo máximo de espera por resposta da API | 30 |
| `responsaveis_padrao` | E-mail do responsável padrão de cada equipe. Chamados de Suporte TI vão para quem tem o e-mail do `TI`; de Revit, Dynamo e AutoCAD, para quem tem o e-mail do `BIM` (Office e Outros não têm equipe fixa; a lista de categorias de cada equipe está em `src/chamados/categorias.py`). O e-mail tem de ser o de uma pessoa do `nomes_equipe.csv`; sem a chave, ou com um e-mail que não está na lista, os chamados ficam sem responsável, aguardando triagem | vazio |

Campos ausentes assumem os valores padrão de `FLOWUP_PADRAO` em `src/chamados/config.py`. No campo `status`, basta escrever os status que mudam; os outros continuam com o padrão.

Quando as mudanças valem: o token e o endereço são lidos a cada chamada à API; os IDs, os seguidores e os status, cada vez que a janela "Acompanhar Chamado" é aberta.

Cuidados ao editar:
- Use o Bloco de Notas ou o VS Code e salve em UTF-8. O arquivo precisa continuar sendo um JSON válido (aspas duplas, vírgula entre os itens, nenhuma vírgula depois do último).
- Depois de editar, rode `scripts\diagnosticar_flowup.bat`. Ele lê o mesmo arquivo e confere os IDs no FlowUp.

## Token do FlowUp

O programa se autentica com um token Bearer. O token é gerado a partir de uma **senha de API**, que é fornecida pelo suporte da FlowUp (não é a senha de login de uma pessoa).

### Gerar um token novo

Com a senha de API em mãos:

```bat
scripts\diagnosticar_flowup.bat --gerar-token
```

A ferramenta pede o subdomínio da instância FlowUp da Cadari e a senha, chama o endpoint `/token` e oferece gravar o token no `config.json`. Não é preciso recompilar nem reiniciar os programas abertos.

O mesmo pode ser feito à mão, conforme a documentação da API (https://api.flowup.me/swagger):

```
POST https://api.flowup.me/token
Content-Type: application/x-www-form-urlencoded

password=<senha da API>&grant_type=password&scope=api&subdomain=<subdomínio>
```

A resposta traz `access_token` (o token) e `expires_in` (validade em segundos).

### Quando trocar o token
- O diagnóstico ou o programa acusam HTTP 401 (token recusado ou vencido).
- O token vazou (por exemplo, foi parar no GitHub ou num e-mail). Peça ao suporte da FlowUp uma senha de API nova, gere outro token e substitua no `config.json`.
- A pessoa que tinha a senha de API saiu da empresa.

## Lista da equipe (nomes_equipe.csv)

Fica na pasta de dados. Define quem aparece nas listas de nome e qual é o ID de cada pessoa no FlowUp.

```
Id,Name,Email
10,Renata,renata@...
48,Henrique,...
```

| Coluna | Uso |
|---|---|
| `Id` | ID do usuário no FlowUp. É o que liga o nome escolhido na tela à pessoa que recebe a tarefa |
| `Name` | Nome mostrado nas listas e gravado nos chamados |
| `Email` | Só para referência; o programa não usa |

**Desde a versão 2.1 a lista é atualizada sozinha** a cada abertura do programa (`src/chamados/equipe.py`): entra quem ficou ativo no FlowUp, sai quem foi desativado e, quando o FlowUp reaproveita um ID para outra pessoa, o nome é trocado. O nome de quem já estava na lista é mantido quando o primeiro nome bate (os chamados antigos guardam o nome como texto). Se o FlowUp não responder, vale o arquivo como está. Para desligar, use `"sincronizar_equipe": false` no `config.json` e mantenha o arquivo à mão com as regras abaixo.

Regras:
- A lista deve ter as mesmas pessoas que estão **ativas** no FlowUp. Quem está na lista e não está ativo não deve ser designado; quem está ativo e fora da lista não consegue abrir chamado.
- **O FlowUp reaproveita IDs.** Quando alguém sai, o mesmo ID pode passar para uma pessoa nova (aconteceu com o 31, que era Paulo e virou Lucas Gomes, e com o 68). Por isso, sempre que alguém entrar ou sair, confira a lista com o diagnóstico.
- Evite renomear quem já tem chamados: os chamados guardam o nome como texto e deixam de bater com a lista.
- Pode editar no Excel (salvar como "CSV UTF-8 (delimitado por vírgulas)") ou no Bloco de Notas. O separador é vírgula.
- A lista é lida quando o programa abre. Quem estiver com o programa aberto precisa fechar e abrir de novo.

Para ver as diferenças entre a lista e o FlowUp:

```bat
scripts\diagnosticar_flowup.bat
```

A seção "Lista da equipe" mostra quem está inativo, quem está fora da lista e os IDs que mudaram de dono.

## Como descobrir IDs no FlowUp

O diagnóstico já mostra os status do quadro configurado e os usuários ativos. Para outros IDs (outro quadro, projeto ou tag), use a página da API em https://api.flowup.me/swagger: escreva `Bearer <token>` no campo `api_key` do topo da página e use os endpoints de consulta (botão "Try it out!" de cada um):

| Para achar | Endpoint |
|---|---|
| Quadros ativos | `POST /v1/Board/GetActiveBoards` |
| Projetos | `POST /v1/Project/GetAll` |
| Status de um quadro | `GET /v1/Status/GetByBoard?boardId=<id>` |
| Usuários ativos | `GET /v1/User/GetActiveUsers` |
| Uma tarefa | `GET /v1/Task/GetTask/<id>` |

## Categorias e assuntos do formulário

Estão no dicionário `FERRAMENTAS`, em `src/chamados/categorias.py` (vale para o formulário e para o filtro). Cada chave é uma categoria e a lista ao lado são os assuntos dela. No banco continuam nas colunas `software` (categoria) e `ferramenta` (assunto). Ao alterar, gere o exe de novo e distribua.

## Versão do programa

`__version__` em `src/chamados/__init__.py`. Aparece na barra de título e no log de abertura. Aumente a cada versão distribuída:
- correção sem mudança de comportamento: 2.0.0 para 2.0.1;
- recurso novo: 2.0.0 para 2.1.0;
- mudança que exige ação de todos (pasta de dados nova, banco novo): 2.0.0 para 3.0.0.
