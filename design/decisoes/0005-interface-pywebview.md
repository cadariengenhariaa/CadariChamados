# 0005. Interface em HTML e CSS com pywebview

**Data:** dezembro de 2026 · **Situação:** aceita · **Tarefa:** fora de sprint ([00])

## Contexto

As telas eram feitas em CustomTkinter. O zoom (Ctrl + rolagem) redimensiona cada elemento um por um: enquanto a janela é redesenhada, ela fica "craquelada", com buracos onde aparecem as janelas que estão atrás. Os remendos das versões 2.5 e 2.6 (limitar o zoom ao que cabe na largura, repor a aba ativa depois do zoom, rolagem só quando a altura não basta) diminuíram o problema, mas não o resolvem, porque ele vem da forma como o Tk desenha. Além disso, as chamadas ao FlowUp rodavam na mesma linha de execução das telas e travavam a janela por alguns segundos.

## Decisão

- A janela passa a ser do pywebview com o motor do Edge (WebView2, `gui="edgechromium"`), que já vem no Windows 10 e 11. As telas são uma página em HTML, CSS e JavaScript puros, em `src/chamados/web/`, sem bibliotecas externas e sem acesso à internet.
- O zoom é a propriedade CSS `zoom` aplicada à página inteira (70% a 180%, salvo por pessoa em `preferencias.py`). O navegador redesenha tudo de uma vez, sem falhas. As telas se reorganizam pela largura que sobra com container queries, que acompanham o zoom (media queries não acompanham).
- `src/chamados/janela.py` é a ponte: cada método público da classe `Api` vira uma função em `window.pywebview.api`. As regras continuam no Python (validação, montagem da tarefa, gravação, FlowUp); o JavaScript só desenha e decide quais campos aparecem.
- Os formulários definidos por dados (decisão 0004) passam para a tela em JSON e são desenhados por um código genérico (`web/formulario.js`), um tipo de campo por função.
- A identidade visual da Cadari (fonte, cores, check, título com listra, rodapé, faixa de Testes) foi refeita em CSS, com os temas claro e escuro por variáveis.
- O exe continua sendo gerado pelo PyInstaller, com a mesma receita; a pasta `web/` entra como dado e as bibliotecas do WebView2 vêm pelas regras que o PyInstaller já traz para o pywebview.

## Alternativas descartadas

- **Continuar no CustomTkinter com mais remendos** (congelar o desenho durante o zoom, zoom em degraus): diminui o efeito, mas não acaba com ele, e cada tela nova repete o cuidado.
- **Qt (PySide6):** zoom e desenho bons, mas o exe ficaria bem maior (mais de 80 MB) e a licença e o estilo exigiriam outro trabalho de identidade visual.
- **Electron ou Tauri:** levariam um segundo programa (Node ou Rust) para o projeto e um exe muito maior, no caso do Electron.
- **Aplicativo web no servidor:** exigiria um servidor na rede da Cadari, e o programa perderia o acesso direto à pasta Z: e aos arquivos do computador (anexos, prints).

## Consequências

- O computador precisa do WebView2 Runtime. Ele vem no Windows 10 e 11 atualizados; num computador sem ele, o programa mostra o erro e o log, e a correção é instalar o "Microsoft Edge WebView2 Runtime".
- O exe ficou menor: cerca de 24 MB, contra 32 MB antes. Saem do `requirements.txt` o customtkinter, o tkcalendar e o babel; entra o pywebview. O Tcl/Tk continua só por causa da tela de abertura (splash do PyInstaller).
- Cada chamada do JavaScript ao Python roda numa linha de execução própria: a rede não trava mais a janela.
- As telas podem ser abertas e inspecionadas com as ferramentas do Edge (`set CHAMADOS_DEBUG=1` antes de `scripts\executar.bat`).
- A lista que completa enquanto se digita (`completar`) agora é JavaScript (`web/lista.js`); o teste em Python dela (`tests/test_tema.py`) saiu junto com o pacote `interface/`. A ponte tem testes próprios em `tests/test_janela.py`, e as telas são conferidas no checklist manual de Testes.
- Formulários com mais de três grupos por etapa deixam de ser um problema de espaço: a tela passa a uma coluna e rola quando não cabe.
