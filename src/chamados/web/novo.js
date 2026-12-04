"use strict";
/*
 * Aba "Novo chamado":
 * - TelaEscolha: "O que você precisa?", um cartão para o chamado regular e um para cada
 *   formulário do catálogo (chamados.formularios). Formulário novo vira cartão novo, sem mexer aqui.
 * - TelaRegular: abertura e encaminhamento lado a lado. Com responsável, a tarefa é criada no
 *   FlowUp ao registrar; sem responsável, o chamado aguarda a triagem.
 */

const ICONES = {
  pedido: `<svg viewBox="4 4 36 36" aria-hidden="true"><rect x="14" y="10" width="16" height="24"/><path d="M18 17h8M18 22h8M18 27h8"/></svg>`,
  alerta: `<svg viewBox="4 4 36 36" aria-hidden="true"><path d="M22 11 33 31H11Z"/><path d="M22 18v7"/><circle cx="22" cy="28" r=".8"/></svg>`,
};

const REGULAR = {
  id: "regular",
  nome: "Chamado regular",
  descricao: "Pedidos e atividades para a equipe em Revit, Dynamo, AutoCAD, Office e outros programas. " +
             "É o formulário que já usamos.",
  exemplos: ["Criar famílias", "Ajustar template", "Baixar disciplinas"],
  icone: "pedido",
  acao: "Abrir chamado",
};

class TelaEscolha {
  constructor(aoEscolher) {
    const opcoes = [REGULAR, ...Estado.dados.formularios.map(f => ({ ...f, acao: "Abrir formulário" }))];
    this.el = h("section.tela.escolha", null,
      h("h1", null, "O que você precisa?"),
      h("p.sub", null, "Escolha o tipo de chamado. Cada um abre o formulário certo para ele."),
      h("div.cartoes", null, opcoes.map(o =>
        h("button.cartao", { type: "button", onclick: () => aoEscolher(o.id) },
          h("div.icone", null, svg(ICONES[o.icone] || ICONES.pedido)),
          h("h3", { texto: o.nome }),
          h("p", { texto: o.descricao }),
          h("div.exemplos", null, o.exemplos.map(e => h("span.etiqueta-cinza", { texto: e }))),
          h("span.acao", null, `${o.acao}  ›`)))));
  }
}

class TelaRegular {
  constructor(app) {
    const d = Estado.dados;
    this.app = app;
    this.SEM = d.sem_responsavel;
    this.responsavelAuto = this.SEM;
    this.anexo = null;

    this.solicitante = new Lista({ valores: d.nomes, vazio: "Selecione seu nome", id: "reg-solicitante" });
    const categorias = Object.keys(d.categorias);
    this.categoria = new Lista({ valores: categorias, valor: categorias[0], id: "reg-categoria",
                                 aoMudar: v => this.trocarCategoria(v) });
    this.assunto = new Lista({ valores: d.categorias[categorias[0]], valor: d.categorias[categorias[0]][0], id: "reg-assunto" });
    this.tema = h("input.campo", { id: "reg-tema", placeholder: "Resumo do pedido em poucas palavras", maxlength: "200" });
    this.descricao = h("textarea.caixa-texto", { id: "reg-descricao", placeholder: "Conte o que você precisa, com os detalhes que ajudam a equipe" });
    this.nomeAnexo = h("span.nome", null, "Nenhuma imagem (opcional)");
    this.botaoTirarAnexo = h("button.botao-x", { type: "button", title: "Tirar a imagem", hidden: true, onclick: () => this.definirAnexo(null) }, "×");

    this.responsavel = new Lista({ valores: [this.SEM, ...d.nomes], valor: this.SEM, id: "reg-responsavel" });
    this.entrega = h("input.campo", { type: "date", id: "reg-entrega", value: hojeISO() });
    this.status = new Lista({ valores: d.status, valor: d.status[0], id: "reg-status" });
    this.urgencia = new Lista({ valores: d.urgencias, id: "reg-urgencia",
                                valor: d.urgencias.includes(d.urgencia_padrao) ? d.urgencia_padrao : d.urgencias[0] });
    this.botaoRegistrar = h("button.botao", { type: "button", onclick: () => this.registrar() }, "Registrar chamado");
    this.mensagem = h("span.mensagem");

    this.el = h("section.tela.regular", null,
      trilha("Chamado regular", () => app.abrirNovo("escolha")),
      h("div.colunas", null,
        h("div.coluna", null,
          secao("Solicitação"),
          rotulo("Solicitante", true, "reg-solicitante"), this.solicitante.el,
          h("div.linha-campos.duas", null,
            h("div", null, rotulo("Categoria", false, "reg-categoria"), this.categoria.el),
            h("div", null, rotulo("Assunto", false, "reg-assunto"), this.assunto.el)),
          rotulo("Tema", true, "reg-tema"), this.tema,
          h("div.descricao", null, rotulo("Descrição", false, "reg-descricao"), this.descricao),
          h("div.linha-anexo", null,
            h("button.botao.secundario", { type: "button", onclick: () => this.escolherAnexo() }, "Anexar imagem"),
            this.nomeAnexo, this.botaoTirarAnexo)),
        h("div.coluna", null,
          secao("Encaminhamento"),
          rotulo("Responsável", false, "reg-responsavel"), this.responsavel.el,
          h("div.linha-campos.tres", null,
            h("div", null, rotulo("Data de entrega", false, "reg-entrega"), this.entrega),
            h("div", null, rotulo("Status inicial", false, "reg-status"), this.status.el),
            h("div", null, rotulo("Urgência", false, "reg-urgencia"), this.urgencia.el)),
          h("p.dica", null, "Com um responsável escolhido, a tarefa é criada no FlowUp ao registrar, já com a " +
            "descrição do chamado. Sem responsável, o chamado fica aguardando triagem. Pedidos de TI e de BIM já " +
            "vêm com o responsável da equipe, que pode ser trocado."),
          h("div.acoes", null,
            this.botaoRegistrar,
            h("button.botao.secundario", { type: "button", onclick: () => this.limpar() }, "Limpar"),
            this.mensagem))));
    this.aplicarResponsavelPadrao();
  }

  trocarCategoria(categoria) {
    const opcoes = Estado.dados.categorias[categoria] || ["Outros"];
    this.assunto.opcoes(opcoes);
    this.assunto.definir(opcoes[0]);
    this.aplicarResponsavelPadrao();
  }

  /*
   * Preenche o Responsável com o padrão da equipe da categoria (TI ou BIM, pelo e-mail do
   * config.json). Só troca o que o próprio programa preencheu: quem escolheu outra pessoa à mão
   * continua com ela ao mudar a categoria.
   */
  async aplicarResponsavelPadrao() {
    const atual = this.responsavel.valor;
    if (atual !== this.SEM && atual !== this.responsavelAuto) return;
    const padrao = (await chamar("responsavel_padrao", this.categoria.valor)) || this.SEM;
    if (this.responsavel.valor !== atual) return; // a pessoa escolheu enquanto o programa consultava
    this.responsavelAuto = padrao;
    this.responsavel.definir(padrao);
  }

  async escolherAnexo() {
    const caminho = await chamar("escolher_imagem");
    if (caminho) this.definirAnexo(caminho);
  }

  definirAnexo(caminho) {
    this.anexo = caminho || null;
    this.nomeAnexo.textContent = caminho ? caminho.split(/[\\/]/).pop() : "Nenhuma imagem (opcional)";
    this.nomeAnexo.title = caminho || "";
    this.botaoTirarAnexo.hidden = !caminho;
  }

  limpar() {
    const d = Estado.dados;
    this.tema.value = "";
    this.descricao.value = "";
    this.responsavel.definir(this.SEM);
    this.responsavelAuto = this.SEM;
    this.aplicarResponsavelPadrao();
    this.status.definir(d.status[0]);
    this.urgencia.definir(d.urgencias.includes(d.urgencia_padrao) ? d.urgencia_padrao : d.urgencias[0]);
    this.entrega.value = hojeISO();
    this.definirAnexo(null);
  }

  async registrar() {
    if (!this.solicitante.valor || !this.tema.value.trim()) {
      await mensagem("Campos obrigatórios", "Escolha o seu nome na lista e preencha o tema do chamado.");
      (this.solicitante.valor ? this.tema : this.solicitante).focus();
      return;
    }
    const dados = {
      solicitante: this.solicitante.valor, categoria: this.categoria.valor, assunto: this.assunto.valor,
      tema: this.tema.value, descricao: this.descricao.value, anexo: this.anexo,
      responsavel: this.responsavel.valor, entrega: this.entrega.value || hojeISO(),
      status: this.status.valor, urgencia: this.urgencia.valor,
    };
    const r = await ocupado(this.botaoRegistrar, "Registrando...", chamar("registrar_regular", dados));
    if (!r) return;
    if (r.erro) { await mensagem(r.erro.titulo, r.erro.texto); return; }
    for (const a of r.avisos || []) await mensagem(a.titulo, a.texto);
    this.mensagem.textContent = r.texto;
    avisar(r.texto);
    this.limpar();
    this.app.chamados.recarregar();
  }
}
