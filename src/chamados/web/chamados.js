"use strict";
/*
 * Aba "Chamados": filtros, lista e painel de detalhes (relato, triagem, salvar, excluir e exportar).
 * Os filtros se aplicam sozinhos; a busca espera a pessoa parar de digitar.
 * O responsável é obrigatório para salvar, porque toda tarefa do FlowUp precisa de um.
 */

class TelaChamados {
  constructor(app) {
    const d = Estado.dados;
    this.app = app;
    this.linhas = [];
    this.atual = null;      // detalhe do chamado selecionado
    this.selecionado = null;
    this._seqLista = 0;
    this._seqDetalhe = 0;

    // --- filtros ---
    this.busca = h("input.campo", { placeholder: "Protocolo ou tema", type: "search" });
    let espera;
    this.busca.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(() => this.recarregar(), 250); });
    this.busca.addEventListener("keydown", e => { if (e.key === "Enter") { clearTimeout(espera); this.recarregar(); } });
    const filtrar = () => this.recarregar();
    this.fStatus = new Lista({ valores: ["Todos os status", ...d.status], valor: "Todos os status", aoMudar: filtrar });
    this.fCategoria = new Lista({ valores: ["Todas as categorias", ...Object.keys(d.categorias)], valor: "Todas as categorias", aoMudar: filtrar });
    this.fPessoa = new Lista({ valores: ["Todas as pessoas", ...d.nomes], valor: "Todas as pessoas", aoMudar: filtrar });
    this.botaoExportar = h("button.botao.secundario", { type: "button", onclick: () => this.exportar() }, "Exportar CSV");

    // --- lista ---
    this.corpoTabela = h("tbody");
    this.rolagem = h("div.tabela-rolagem", { tabindex: "0", "aria-label": "Lista de chamados" },
      h("table", null,
        h("thead", null, h("tr", null,
          h("th.col-protocolo", null, "Protocolo"), h("th.col-tema", null, "Tema"),
          h("th.col-solicitante", null, "Solicitante"), h("th.col-responsavel", null, "Responsável"),
          h("th.col-status", null, "Status"), h("th.col-abertura", null, "Abertura"))),
        this.corpoTabela));
    this.rolagem.addEventListener("keydown", e => this._teclaLista(e));
    this.contagem = h("div.contagem");

    // --- detalhes ---
    this.titulo = secao("Selecione um chamado");
    this.resumo = h("div.resumo-chamado");
    this.descricao = h("div.descricao-chamado", { hidden: true });
    this.relato = h("div.relato", { hidden: true });
    this.miniatura = h("img.miniatura", { alt: "Imagem anexada (clique para abrir)", hidden: true,
                                          onclick: () => this.atual && chamar("abrir_arquivo", this.atual.caminho_imagem) });
    this.designado = new Lista({ valores: d.nomes, id: "det-designado" });
    this.responsavel = new Lista({ valores: d.nomes, id: "det-responsavel" });
    this.entrega = h("input.campo", { type: "date", id: "det-entrega" });
    this.status = new Lista({ valores: d.status, id: "det-status" });
    this.urgencia = new Lista({ valores: d.urgencias, id: "det-urgencia" });
    this.obs = h("textarea.caixa-texto", { id: "det-obs", rows: "3", placeholder: "Anotações de quem faz a triagem" });
    this.infoFlowup = h("div.info-flowup");
    this.botaoSalvar = h("button.botao", { type: "button", onclick: () => this.salvar() }, "Salvar");
    this.botaoExcluir = h("button.botao.perigo", { type: "button", onclick: () => this.excluir() }, "Excluir");

    this.painel = h("aside.painel.inativo", null,
      this.titulo, this.resumo, this.descricao, this.relato, this.miniatura,
      h("div.bloco-edicao", null,
        h("div.linha-campos.duas", null,
          h("div", null, rotulo("Designado por", false, "det-designado"), this.designado.el),
          h("div", null, rotulo("Responsável", true, "det-responsavel"), this.responsavel.el)),
        h("div.linha-campos.tres", null,
          h("div", null, rotulo("Data de entrega", false, "det-entrega"), this.entrega),
          h("div", null, rotulo("Status", false, "det-status"), this.status.el),
          h("div", null, rotulo("Urgência", false, "det-urgencia"), this.urgencia.el)),
        rotulo("Observações da triagem", false, "det-obs"), this.obs,
        this.infoFlowup,
        h("div.acoes", null, this.botaoSalvar, this.botaoExcluir)));

    this.el = h("section.tela.chamados", null,
      h("div.filtros", null,
        h("div.busca", null, svg(SVG_LUPA), this.busca),
        this.fStatus.el, this.fCategoria.el, this.fPessoa.el, this.botaoExportar),
      h("div.lista-detalhe", null,
        h("div.tabela-caixa", null, this.rolagem, this.contagem),
        this.painel));
    this.limparDetalhe();
  }

  filtros() {
    const valor = (lista) => (/^Tod[oa]s /.test(lista.valor) ? "" : lista.valor);
    return { busca: this.busca.value, status: valor(this.fStatus), categoria: valor(this.fCategoria), pessoa: valor(this.fPessoa) };
  }

  /* Lê a lista de novo, mantendo o chamado selecionado (se ele ainda passar nos filtros). */
  async recarregar(manter) {
    const seq = ++this._seqLista;
    const linhas = await chamar("listar_chamados", this.filtros());
    if (linhas === undefined || seq !== this._seqLista) return; // chegou uma resposta mais nova
    this.linhas = linhas;
    this.corpoTabela.replaceChildren(...(linhas.length ? linhas.map(c => {
      const tr = h("tr", { "data-protocolo": c.protocolo, class: c.final ? "final" : "", onclick: () => this.selecionar(c.protocolo) },
        h("td.col-protocolo", { texto: c.protocolo }),
        h("td.col-tema", { texto: c.tema, title: c.tema }),
        h("td.col-solicitante", { texto: c.solicitante }),
        h("td.col-responsavel", { texto: c.responsavel }),
        h("td.col-status", null, h("span.status-ponto"), c.status),
        h("td.col-abertura", { texto: c.abertura }));
      return tr;
    }) : [h("tr", null, h("td.tabela-vazia", { colspan: "6" }, "Nenhum chamado com estes filtros."))]));
    this.contagem.textContent = `${linhas.length} chamado(s)`;
    const alvo = manter || this.selecionado;
    if (alvo && linhas.some(c => c.protocolo === alvo)) this.selecionar(alvo, false);
    else this.limparDetalhe();
  }

  _linha(protocolo) {
    return this.corpoTabela.querySelector(`tr[data-protocolo="${CSS.escape(protocolo)}"]`);
  }

  /* Seleciona o chamado na lista e mostra os detalhes. Fora dos filtros, limpa os filtros antes. */
  async selecionar(protocolo, rolar = true) {
    if (!this.linhas.some(c => c.protocolo === protocolo)) {
      this.busca.value = "";
      for (const l of [this.fStatus, this.fCategoria, this.fPessoa]) l.definir(l.valores[0]);
      await this.recarregar(protocolo);
      return;
    }
    this.selecionado = protocolo;
    for (const tr of this.corpoTabela.querySelectorAll("tr.sel")) tr.classList.remove("sel");
    const tr = this._linha(protocolo);
    if (tr) {
      tr.classList.add("sel");
      if (rolar) {
        const caixa = this.rolagem, topo = tr.offsetTop - 40, base = tr.offsetTop + tr.offsetHeight;
        if (topo < caixa.scrollTop) caixa.scrollTop = topo;
        else if (base > caixa.scrollTop + caixa.clientHeight) caixa.scrollTop = base - caixa.clientHeight;
      }
    }
    await this.mostrar(protocolo);
  }

  _teclaLista(e) {
    if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(e.key) || !this.linhas.length) return;
    e.preventDefault();
    const i = this.linhas.findIndex(c => c.protocolo === this.selecionado);
    const n = { ArrowUp: i - 1, ArrowDown: i + 1, Home: 0, End: this.linhas.length - 1 }[e.key];
    this.selecionar(this.linhas[Math.max(0, Math.min(this.linhas.length - 1, n < 0 && i < 0 ? 0 : n))].protocolo);
  }

  async mostrar(protocolo) {
    const seq = ++this._seqDetalhe;
    const c = await chamar("detalhe", protocolo);
    if (seq !== this._seqDetalhe) return;
    if (!c) { this.limparDetalhe(); return; }
    this.atual = c;
    this.painel.classList.remove("inativo");
    this.titulo.querySelector("span").textContent = `Chamado ${c.protocolo}`;
    this.resumo.replaceChildren(
      h("div.tema", { texto: c.tema }),
      h("div.meta", { texto: `${c.categoria} | ${c.assunto}` }),
      h("div.meta", { texto: `Aberto por ${c.solicitante} em ${c.abertura}` }));
    if (c.relato) {
      // Chamado aberto por formulário: respostas organizadas por etapa no lugar do texto corrido
      this.descricao.hidden = true;
      this.relato.hidden = false;
      this.relato.replaceChildren(...[
        h("div.nome-form", { texto: c.relato.nome }),
        c.relato.etapas.map(e => [h("h5", { texto: e.titulo }),
          h("div.pares", null, e.itens.map(([nome, texto]) => [h("span.chave", { texto: nome }), h("span.valor", { texto })]))]),
        c.relato.anexos.length ? h("div.anexos-relato", null, c.relato.anexos.map(a =>
          h("button", { type: "button", title: "Abrir o anexo", onclick: () => this.abrirAnexo(a.caminho) }, a.nome))) : [],
      ].flat(2));
    } else {
      this.relato.hidden = true;
      this.descricao.hidden = false;
      this.descricao.textContent = c.descricao || "(sem descrição)";
    }
    this.miniatura.hidden = !c.imagem;
    if (c.imagem) this.miniatura.src = c.imagem; else this.miniatura.removeAttribute("src");
    this.designado.definir(c.designado_por);
    this.responsavel.definir(c.responsavel);
    this.entrega.value = c.entrega;
    this.status.definir(c.status);
    this.urgencia.definir(c.urgencia);
    this.obs.value = c.observacoes;
    this.infoFlowup.textContent = c.tarefa ? `Tarefa no FlowUp: ${c.tarefa}`
      : "Sem tarefa no FlowUp. Escolha o responsável e salve para criar.";
    this._habilitar(true);
  }

  async abrirAnexo(caminho) {
    if (!(await chamar("abrir_arquivo", caminho))) {
      await mensagem("Abrir anexo", "O arquivo não foi encontrado na pasta da rede.");
    }
  }

  limparDetalhe() {
    this.atual = null;
    this.selecionado = null;
    this._seqDetalhe++;
    for (const tr of this.corpoTabela.querySelectorAll("tr.sel")) tr.classList.remove("sel");
    this.painel.classList.add("inativo");
    this.titulo.querySelector("span").textContent = "Selecione um chamado";
    this.resumo.replaceChildren(h("div.vazio", null, "Escolha um chamado na lista para ver os detalhes."));
    this.descricao.hidden = true;
    this.relato.hidden = true;
    this.miniatura.hidden = true;
    for (const l of [this.designado, this.responsavel, this.status, this.urgencia]) l.definir("");
    this.entrega.value = "";
    this.obs.value = "";
    this.infoFlowup.textContent = "";
    this._habilitar(false);
  }

  _habilitar(ativo) {
    for (const l of [this.designado, this.responsavel, this.status, this.urgencia]) l.desativar(!ativo);
    for (const el of [this.entrega, this.obs, this.botaoSalvar, this.botaoExcluir]) el.disabled = !ativo;
  }

  /* --- ações --- */
  async salvar() {
    if (!this.atual) return;
    const protocolo = this.atual.protocolo;
    if (!Estado.dados.nomes.includes(this.responsavel.valor)) {
      await mensagem("Responsável", "Escolha o responsável na lista. A tarefa do FlowUp precisa de um.");
      this.responsavel.focar();
      return;
    }
    const dados = {
      designado_por: this.designado.valor, responsavel: this.responsavel.valor, entrega: this.entrega.value,
      status: this.status.valor, urgencia: this.urgencia.valor, observacoes: this.obs.value,
    };
    const r = await ocupado(this.botaoSalvar, "Salvando...", chamar("salvar_chamado", protocolo, dados));
    if (!r) return;
    if (r.aviso) avisar(r.aviso);
    if (r.erro) await mensagem(r.erro.titulo, r.erro.texto);
    if (r.aviso) await this.recarregar(protocolo);
  }

  async excluir() {
    if (!this.atual) return;
    const { protocolo, tema, tarefa } = this.atual;
    let texto = `Excluir definitivamente o chamado ${protocolo} (${tema})?`;
    if (tarefa) texto += `\n\nA tarefa ${tarefa} também será excluída do FlowUp.`;
    if (!(await perguntar("Excluir chamado", `${texto}\n\nEssa ação não pode ser desfeita.`, { sim: "Excluir", perigo: true }))) return;
    const r = await ocupado(this.botaoExcluir, "Excluindo...", chamar("excluir_chamado", protocolo));
    if (!r) return;
    if (r.aviso) avisar(r.aviso);
    if (r.erro) await mensagem(r.erro.titulo, r.erro.texto);
    this.limparDetalhe();
    await this.recarregar();
  }

  async exportar() {
    const r = await ocupado(this.botaoExportar, null, chamar("exportar_csv", this.filtros()));
    if (!r) return;
    if (r.erro) await mensagem(r.erro.titulo, r.erro.texto);
    if (r.aviso) avisar(r.aviso);
  }
}
