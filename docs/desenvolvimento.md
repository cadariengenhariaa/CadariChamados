# Desenvolvimento e distribuição

Passo a passo para preparar o computador, testar uma alteração, gerar o executável e entregar a versão nova para a equipe.

## Pré-requisitos

| Item | Como conferir |
|---|---|
| Windows 10 ou 11 | |
| Python 3.12, instalado com a opção "Add python.exe to PATH" | no terminal: `py -3.12 --version` |
| Git ou GitHub Desktop | no terminal: `git --version` |
| Acesso ao drive Z: (dados reais e distribuição do exe) | abrir `Z:\Desenvolvimento\Dados\Chamados` e `Z:\Biblioteca\Padronização\Cadari\Executaveis` no Explorer |

O Python 3.14 ainda não funciona com o PyInstaller neste projeto (a tela de abertura exige Tcl/Tk "threaded"). Use o 3.12.

## Preparar o ambiente

```bat
git clone https://github.com/cadariengenhariaa/CadariChamados.git
cd CadariChamados
scripts\testar.bat
```

Na primeira vez, qualquer comando de `scripts\` cria o ambiente virtual `.venv` (uma pasta com o Python e as bibliotecas só deste projeto) e instala o que está em `requirements-dev.txt`. Leva alguns minutos. No final deve aparecer `OK`.

O `.venv` é de cada computador e não vai para o GitHub. Se der problema, apague a pasta `.venv` e rode o comando de novo.

## Rodar sem mexer nos dados reais

A partir do código, o programa usa o **ambiente de Testes** (`Z:\Desenvolvimento\Dados\Chamados_Testes`, quadro TESTES GERAL no FlowUp). Na maior parte das vezes basta rodar `scripts\executar.bat`. Para trazer uma cópia recente dos dados reais para Testes: `scripts\atualizar_testes.bat` (ver [ambientes.md](ambientes.md)).

Para trabalhar numa cópia só sua, sem rede:

1. Crie `C:\temp\chamados_teste`.
2. Crie as subpastas `entrada` e `saida` e copie para lá `nomes_equipe.csv` (para `entrada`) e `chamados.db` (para `saida`) da pasta de dados do Z:.
3. Copie também o `config.example.json` do repositório para `entrada`, renomeando para `config.json`, e deixe o token vazio. Assim a integração fica desligada. Para testar a integração, use o ambiente de Testes na rede, que já aponta para o quadro TESTES GERAL.
4. No Prompt de Comando, na pasta do repositório:

```bat
set CHAMADOS_PASTA_DADOS=C:\temp\chamados_teste
scripts\executar.bat
```

No PowerShell, troque a linha do `set` por `$env:CHAMADOS_PASTA_DADOS = "C:\temp\chamados_teste"`.

## Testes

```bat
scripts\testar.bat
```

Os testes ficam em `tests\`, um arquivo por módulo do núcleo (`test_config.py`, `test_database.py`, `test_equipe.py`, `test_flowup_api.py`, `test_servico.py`). Usam uma pasta temporária e simulam a API: não acessam a rede, o Z: nem o FlowUp. A pasta temporária é definida em `tests\__init__.py`, antes de o pacote `chamados` ser importado.

Para ver quanto do código os testes cobrem: `scripts\cobertura.bat` (relatório em `docs\gerado\cobertura\index.html`).

Antes de distribuir, faça também o teste manual no ambiente de Testes (checklist completo em [ambientes.md](ambientes.md#checklist-de-validação-em-testes)):

- [ ] abrir um chamado com imagem;
- [ ] designar esse chamado e conferir a tarefa no quadro TESTES GERAL;
- [ ] ver a lista, filtrar e exportar CSV;
- [ ] finalizar e excluir um chamado de teste;
- [ ] `scripts\diagnosticar_flowup.bat` sem erros em Testes e, com `set CHAMADOS_AMBIENTE=producao`, em Produção (ele é somente leitura).

## Gerar o executável

1. Aumente `__version__` em `src\chamados\__init__.py` e registre as mudanças no topo do `CHANGELOG.md`. Os dois números precisam ser iguais.
2. Na pasta do projeto:

```bat
scripts\gerar_executavel.bat testes
scripts\gerar_executavel.bat producao
```

   O argumento é obrigatório: ele grava o ambiente dentro do exe. Gere `testes` a partir da `develop` e `producao` a partir da `main`.

3. O resultado é `dist\Abertura de Chamados (TESTES).exe` ou, em Produção, `dist\Abertura de Chamados.exe` (cerca de 24 MB) e `dist\CadariChamados-vX.Y.Z.zip`, o pacote para anexar na Release do GitHub. As pastas `build\` e `dist\` são temporárias e não vão para o GitHub.

O `.bat` usa a receita `scripts\abertura_de_chamados.spec`, que gera um `.exe` único com o pacote `chamados`, a pasta `assets` (imagens), o ícone, a tela de abertura e as telas (`src\chamados\web`). As bibliotecas do WebView2 entram pelas regras do pywebview que o PyInstaller já traz. O exe precisa do WebView2 Runtime no computador, que vem no Windows 10 e 11 atualizados. Use sempre o `.bat`, em vez de montar o comando do PyInstaller à mão.

## Distribuir para a equipe

Só distribua depois de validar a versão no ambiente de Testes ([ambientes.md](ambientes.md#fluxo-de-publicação-testes--produção)). O exe de Testes vai para `Z:\Biblioteca\Padronização\Cadari\Executaveis\Testes`, só para o TI.

O exe não se atualiza sozinho. Cada pessoa roda uma cópia, então a versão nova precisa chegar a todos:

1. Guarde o exe anterior com a versão no nome (por exemplo `Abertura de Chamados 2.3.0.exe`) para poder voltar atrás.
2. Copie o exe novo para `Z:\Biblioteca\Padronização\Cadari\Executaveis`, a pasta que todos acessam. O exe não precisa ficar perto dos dados: o programa lê a pasta de dados pelo caminho fixo em `config.py`.
3. Substitua as cópias das áreas de trabalho (ou troque por um atalho para o exe da rede).
4. Confira a versão na barra de título. O log de cada pessoa (`Z:\Desenvolvimento\Dados\Chamados\saida\logs`) registra a versão aberta, o que ajuda a achar quem ainda usa exe antigo.

Para voltar atrás, distribua o exe anterior. O banco é o mesmo para todas as versões 2.x.

## Fluxo de alteração

Segue o Processo de desenvolvimento do TI Cadari (detalhes no [README](../README.md#como-contribuir)):

1. Chave da tarefa: `C0xx` para chamado (o protocolo do chamado) ou `Sxx` para tarefa da Sprint.
2. Branch a partir da `develop`: `feature/Sxx-descricao-curta`, `fix/C0xx-descricao-curta` ou `refactor/...`.
3. Commits no padrão `[CHAVE] tipo: título no infinitivo`.
4. `scripts\testar.bat` passando e teste manual pelo código (ambiente de Testes).
5. PR para a `develop`, revisão de outra pessoa e **squash and merge**.
6. Exe de Testes gerado da `develop` e checklist de validação ([ambientes.md](ambientes.md)).
7. Para distribuir: PR da `develop` para a `main`, tag `vX.Y.Z`, Release no GitHub com o `.zip` anexado e cópia do exe de Produção na rede.

Antes de cada commit, confira o `git status`: a lista não pode ter `chamados.db`, `config.json`, `nomes_equipe.csv` nem nada das pastas `entrada` e `saida`. O `.gitignore` já bloqueia esses arquivos.

Se o token chegar a ser enviado ao GitHub por engano, apagar o arquivo depois não basta (ele fica no histórico). Troque o token (ver [configuracao.md](configuracao.md#quando-trocar-o-token)).
