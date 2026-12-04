"use strict";
/*
 * Abertura e moldura da janela: montagem das telas, topo com as abas, tema escuro,
 * zoom, verificação do computador e barra de avisos.
 *
 * Zoom: Ctrl + rolagem do mouse (ou pinça no touchpad), Ctrl + / Ctrl - e Ctrl 0 para voltar
 * a 100%. É a propriedade CSS zoom em #raiz: o motor do Edge redesenha a janela inteira de uma
 * vez, sem buracos, e as telas se reorganizam pela largura que sobra. Fica salvo por pessoa.
 */

const App = {
  aba: "novo",
  subNovo: "escolha",   // o que a aba Novo chamado mostra: escolha, regular ou o id de um formulário
  formularios: {},
  zoom: 1,

  /* --- abertura ---
   * A janela principal começa escondida, atrás da tela de carregamento (carregamento.html, uma
   * janela própria). Ela espera a carga dos dados, monta as telas e avisa o Python, que a mostra
   * pronta e chama aoAbrir(). Nada aqui pode esperar a pessoa clicar: a janela ainda não aparece. */
  async iniciar() {
    const api = window.pywebview.api;
    try {
      const m = await api.marca();
      if (m.negativa) document.querySelector("#app .topo .marca").src = m.negativa;
    } catch (e) { /* sem a marca a abertura continua */ }
    while (!(await api.progresso()).carregado) await new Promise(r => setTimeout(r, 150));
    try {
      Estado.dados = await api.dados_iniciais();
      this.montar();
    } catch (e) {
      this._falha = e;
      api.registrar_erro_js(`Abertura: ${e && (e.stack || e.message || e)}`);
    }
    api.janela_pronta();
  },

  /* A janela acabou de aparecer: agora sim, mensagens e o resultado da verificação. */
  aoAbrir() {
    if (this._falha || !Estado.dados) {
      const texto = (this._falha && (this._falha.message || String(this._falha))) || "os dados não carregaram";
      mensagem("Erro inesperado", `${texto}\n\nO detalhe foi gravado no log do programa.`);
      return;
    }
    const v = Estado.dados.verificacao;
    if (v.erros) this.abrirVerificacao(v.itens, v.relatorio);
    else if (v.avisos.length) {
      avisar(`Verificação do computador: ${v.avisos.length} aviso(s) (${v.avisos.join(", ")}). Clique em Verificar computador para ver.`);
    }
  },

  /* --- moldura --- */
  montar() {
    const d = Estado.dados;
    this.aplicarTema(d.tema, false);
    this.aplicarZoom(d.zoom, false);
    document.getElementById("usuario").textContent = d.usuario;
    const faixa = document.querySelector("#app .faixa");
    if (d.em_testes) {
      // Faixa do ambiente de Testes: no lugar do marcador dourado, para não haver dúvida
      faixa.className = "faixa-testes";
      faixa.textContent = "AMBIENTE DE TESTES  |  dados e tarefas de teste, não usar para chamados reais";
    } else {
      faixa.className = "marcador";
    }
    document.querySelector("#app .rodape").append(check());
    for (const b of document.querySelectorAll(".topo .aba")) b.addEventListener("click", () => this.mostrar(b.dataset.aba));
    const chave = document.getElementById("tema-escuro");
    chave.checked = d.tema === "escuro";
    chave.addEventListener("change", () => this.aplicarTema(chave.checked ? "escuro" : "claro"));
    const verificar = document.getElementById("verificar");
    verificar.title = "Verificar computador";
    verificar.addEventListener("click", () => this.verificarComputador());

    const corpo = document.getElementById("corpo");
    this.escolha = new TelaEscolha(id => this.abrirNovo(id));
    this.regular = new TelaRegular(this);
    this.chamados = new TelaChamados(this);
    corpo.append(this.escolha.el, this.regular.el, this.chamados.el);
    document.getElementById("app").hidden = false;
    this.chamados.recarregar();
    this.mostrar("novo");
  },

  telaNovoAtual() {
    if (this.subNovo === "escolha") return this.escolha;
    if (this.subNovo === "regular") return this.regular;
    return this.formularios[this.subNovo];
  },

  /* Troca o que a aba Novo chamado mostra: 'escolha', 'regular' ou o id de um formulário. */
  abrirNovo(qual) {
    if (!["escolha", "regular"].includes(qual) && !this.formularios[qual]) {
      const f = Estado.dados.formularios.find(x => x.id === qual);
      if (!f) return;
      this.formularios[qual] = new TelaFormulario(this, f);
      document.getElementById("corpo").append(this.formularios[qual].el);
    }
    this.subNovo = qual;
    this.mostrar("novo");
  },

  /* Mostra uma aba. Trocar de aba não perde o que foi preenchido. */
  mostrar(aba) {
    fecharPopups();
    const visivel = aba === "novo" ? this.telaNovoAtual() : this.chamados;
    const todas = [this.escolha, this.regular, this.chamados, ...Object.values(this.formularios)];
    for (const t of todas) t.el.hidden = t !== visivel;
    if (this._visivel !== visivel) { this._visivel = visivel; this.paraOTopo(); }
    this.aba = aba;
    for (const b of document.querySelectorAll(".topo .aba")) b.classList.toggle("ativa", b.dataset.aba === aba);
  },

  paraOTopo() { document.getElementById("corpo").scrollTop = 0; },

  /* --- tema e zoom --- */
  aplicarTema(tema, salvar = true) {
    document.documentElement.dataset.tema = tema;
    if (salvar) chamar("salvar_preferencia", "tema", tema);
  },

  aplicarZoom(valor, salvar = true) {
    const d = Estado.dados;
    const novo = Math.round(Math.min(d.zoom_max, Math.max(d.zoom_min, valor)) * 10) / 10;
    if (novo === this.zoom && salvar) return;
    this.zoom = novo;
    fecharPopups();
    document.getElementById("raiz").style.setProperty("--zoom", novo);
    document.getElementById("rotulo-zoom").textContent = novo === 1 ? "" : `Zoom ${Math.round(novo * 100)}%  (Ctrl 0 volta a 100%)`;
    if (salvar) {
      clearTimeout(this._salvarZoom);
      this._salvarZoom = setTimeout(() => chamar("salvar_preferencia", "zoom", this.zoom), 400);
    }
  },

  /* --- verificação do computador --- */
  async verificarComputador() {
    const botao = document.getElementById("verificar");
    avisar("Verificando o computador...");
    const r = await ocupado(botao, null, chamar("verificar_computador"));
    if (!r) return;
    if (r.em_andamento) { await mensagem("Verificação do computador", r.mensagem); return; }
    avisar("Verificação concluída.");
    this.abrirVerificacao(r.itens, r.relatorio);
  },

  /* Resultado da verificação. Ao fechar, libera uma nova verificação. */
  async abrirVerificacao(itens, relatorio) {
    const erros = itens.filter(i => i.situacao === "ERRO").length;
    const avisos = itens.filter(i => i.situacao === "AVISO").length;
    const copiado = h("span.copiado");
    let controle;
    const fechar = h("button.botao.secundario", { type: "button", onclick: () => controle.fechar() }, "Fechar");
    const modal = h("div.modal.larga.verificacao", { role: "dialog", "aria-modal": "true", "aria-label": "Verificação do computador" },
      cabecalhoModal("Verificação do computador"),
      h("div.conteudo", null,
        h("p.resumo-verificacao", null, !erros && !avisos
          ? "Tudo certo: este computador tem o que o programa precisa."
          : `${erros} erro(s) e ${avisos} aviso(s). Erros impedem o uso; avisos limitam a integração com o FlowUp.`),
        h("div.itens", null, itens.map(it => h("div.item", null,
          h("span.situacao", { class: it.situacao, texto: it.situacao }),
          h("div", null, h("div.nome", { texto: it.nome }), h("div.detalhe", { texto: it.detalhe }),
            it.dica ? h("div.fazer", null, h("b", null, "O que fazer: "), it.dica) : null))))),
      h("div.botoes", null,
        h("button.botao", { type: "button", onclick: () => {
          copiado.textContent = copiarTexto(relatorio) ? "Relatório copiado. Cole no chamado de Suporte TI."
                                                        : "Não foi possível copiar. Selecione o texto e use Ctrl+C.";
        } }, "Copiar relatório"),
        fechar, copiado),
      h("div.rodape.fino", null, check()));
    controle = abrirModal(modal, { principal: fechar });
    await controle.resposta;
    chamar("concluir_verificacao");
  },
};

/* ------------------------------------------------------------------ */
/* Teclado e mouse da janela inteira                                    */
/* ------------------------------------------------------------------ */
let _rodaAcumulada = 0;
window.addEventListener("wheel", e => {
  if (!e.ctrlKey || !Estado.dados) return;
  e.preventDefault(); // o zoom é o do programa, não o do motor do Edge
  _rodaAcumulada += e.deltaY;
  if (Math.abs(_rodaAcumulada) < 40) return; // a pinça do touchpad manda passos pequenos
  App.aplicarZoom(App.zoom + (_rodaAcumulada < 0 ? 0.1 : -0.1));
  _rodaAcumulada = 0;
}, { passive: false });

document.addEventListener("keydown", e => {
  if (!Estado.dados || !e.ctrlKey || e.altKey) return;
  if (["+", "=", "Add"].includes(e.key) || e.code === "NumpadAdd") { e.preventDefault(); App.aplicarZoom(App.zoom + 0.1); return; }
  if (["-", "Subtract"].includes(e.key) || e.code === "NumpadSubtract") { e.preventDefault(); App.aplicarZoom(App.zoom - 0.1); return; }
  if (e.key === "0" || e.code === "Numpad0") { e.preventDefault(); App.aplicarZoom(1); return; }
  // Ctrl+V fora de um campo de texto, num formulário com anexos, cola o print copiado
  if (e.key.toLowerCase() === "v" && !["INPUT", "TEXTAREA"].includes(e.target.tagName) && !modalDoTopo() && App.aba === "novo") {
    const tela = App.formularios[App.subNovo];
    if (tela && tela.colar()) e.preventDefault();
  }
});

window.addEventListener("pywebviewready", () => App.iniciar());
