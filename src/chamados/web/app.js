"use strict";
/*
 * Abertura e moldura da janela: tela de carregamento, topo com as abas, tema escuro,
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

  /* --- carregamento --- */
  async iniciar() {
    const api = window.pywebview.api;
    const tela = document.getElementById("carregamento");
    try {
      const m = await api.marca();
      const img = tela.querySelector(".marca");
      if (m.negativa) {
        img.src = m.negativa;
        img.hidden = false;
        document.querySelector("#app .topo .marca").src = m.negativa;
      }
      const assinatura = tela.querySelector(".assinatura");
      assinatura.textContent = `Cadari Engenharia  |  versão ${m.versao}` + (m.em_testes ? "  |  AMBIENTE DE TESTES" : "");
      assinatura.classList.toggle("testes", m.em_testes);
    } catch (e) { /* sem a marca a abertura continua */ }

    const barra = tela.querySelector(".barra > div");
    const texto = tela.querySelector(".texto");
    const porcento = tela.querySelector(".porcento");
    const demora = tela.querySelector(".demora");
    let valor = 0;
    for (;;) {
      const p = await api.progresso();
      valor = valor < p.fracao ? valor + Math.max(0.01, (p.fracao - valor) * 0.35) : valor;
      valor = Math.min(valor, 1);
      barra.style.width = `${valor * 100}%`;
      porcento.textContent = `${Math.round(valor * 100)}%`;
      texto.textContent = p.texto;
      demora.textContent = !p.pronto && p.parado > 15
        ? `Esta etapa está demorando (${p.parado} s). Normalmente é a rede: confira o drive Z: e a internet. ` +
          "Se não avançar, feche o programa e abra um chamado de Suporte TI."
        : "";
      if (p.pronto && valor >= p.fracao - 0.01) break;
      await new Promise(r => setTimeout(r, 70));
    }
    barra.style.width = "100%";
    porcento.textContent = "100%";
    texto.textContent = "Pronto";

    Estado.dados = await chamar("dados_iniciais");
    if (!Estado.dados) return;
    this.montar();
    await new Promise(r => setTimeout(r, 200));
    tela.classList.add("saindo");
    setTimeout(() => tela.remove(), 300);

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
