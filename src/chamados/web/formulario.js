"use strict";
/*
 * Tela genérica de formulário em etapas.
 *
 * Desenha qualquer formulário de chamados.formularios (a definição chega do Python em JSON):
 * etapas numeradas com barra de progresso, um grupo por coluna, validação ao avançar,
 * resumo para conferir e confirmação com o protocolo. As regras (validação, resumo,
 * gravação) ficam no Python; aqui só a apresentação e quais campos aparecem (mostrar_se).
 */

/* ------------------------------------------------------------------ */
/* Campos: cada tipo sabe se desenhar, devolver o valor e mostrar o erro */
/* ------------------------------------------------------------------ */
function caixaCampo(campo) {
  const id = `f-${campo.id}`;
  const erro = h("div.erro-campo", { role: "alert" });
  const corpo = h("div.corpo-campo");
  const el = h("div.campo-form", { "data-campo": campo.id },
    rotulo(campo.rotulo, campo.obrigatorio, id),
    campo.ajuda ? h("span.ajuda", { texto: campo.ajuda }) : null,
    corpo, erro);
  return {
    el, corpo, id,
    mostrarErro(texto) {
      erro.textContent = texto || "";
      el.classList.toggle("com-erro", !!texto);
    },
  };
}

const CAMPOS = {
  texto(campo, valor, mudou) {
    const c = caixaCampo(campo);
    const entrada = h("input.campo", { id: c.id, placeholder: campo.exemplo || null, value: valor || "" });
    c.corpo.append(entrada);
    let contador = null;
    if (campo.maximo) {
      contador = h("span.contador");
      c.el.querySelector(".rotulo").append(contador);
    }
    const atualizar = () => {
      if (contador) {
        const n = entrada.value.trim().length;
        contador.textContent = `${n}/${campo.maximo}`;
        contador.classList.toggle("passou", n > campo.maximo);
      }
    };
    entrada.addEventListener("input", () => { atualizar(); mudou(); });
    atualizar();
    c.valor = () => entrada.value.trim();
    c.focar = () => entrada.focus();
    return c;
  },

  texto_longo(campo, valor, mudou) {
    const c = caixaCampo(campo);
    const caixa = h("textarea.caixa-texto", { id: c.id, rows: "3", placeholder: campo.exemplo || null });
    caixa.value = valor || "";
    caixa.addEventListener("input", mudou);
    c.corpo.append(caixa);
    c.valor = () => caixa.value.trim();
    c.focar = () => caixa.focus();
    return c;
  },

  lista(campo, valor, mudou, opcoes) {
    const c = caixaCampo(campo);
    const valores = opcoes || campo.opcoes;
    const lista = new Lista({ valores, valor: valores.includes(valor) ? valor : "", id: c.id, aoMudar: mudou });
    c.corpo.append(lista.el);
    c.valor = () => lista.valor;
    c.focar = () => lista.focar();
    return c;
  },

  pessoa(campo, valor, mudou) {
    return CAMPOS.lista(campo, valor, mudou, Estado.dados.nomes);
  },

  escolha(campo, valor, mudou) {
    const c = caixaCampo(campo);
    let atual = valor || "";
    const grupo = h("div.segmentado", { role: "radiogroup", id: c.id });
    const botoes = campo.opcoes.map(texto => h("button", {
      type: "button", role: "radio", texto,
      onclick: () => { atual = texto; pintar(); mudou(); },
    }));
    const pintar = () => botoes.forEach(b => {
      b.classList.toggle("sel", b.textContent === atual);
      b.setAttribute("aria-checked", b.textContent === atual);
    });
    grupo.append(...botoes);
    pintar();
    c.corpo.append(grupo);
    c.valor = () => atual;
    c.focar = () => botoes[0].focus();
    return c;
  },

  etiquetas(campo, valor, mudou) {
    const c = caixaCampo(campo);
    let atual = valor || "";
    const grupo = h("div.etiquetas", { role: "radiogroup", id: c.id });
    const botoes = campo.opcoes.map(texto => h("button", {
      type: "button", role: "radio", texto,
      onclick: () => { atual = texto; pintar(); mudou(); },
    }));
    const pintar = () => botoes.forEach(b => {
      b.classList.toggle("sel", b.textContent === atual);
      b.setAttribute("aria-checked", b.textContent === atual);
    });
    grupo.append(...botoes);
    pintar();
    c.corpo.append(grupo);
    c.valor = () => atual;
    c.focar = () => botoes[0].focus();
    return c;
  },

  opcoes_detalhadas(campo, valor, mudou) {
    const c = caixaCampo(campo);
    const grupo = h("div.opcoes-detalhadas", { role: "radiogroup", id: c.id });
    const itens = campo.opcoes.map(([texto, explicacao]) => {
      const radio = h("input", { type: "radio", name: c.id, value: texto });
      radio.checked = texto === valor;
      radio.addEventListener("change", () => { pintar(); mudou(); });
      return h("label", null, radio, h("b", { texto }), h("span", { texto: explicacao }));
    });
    const pintar = () => itens.forEach(l => l.classList.toggle("sel", l.querySelector("input").checked));
    grupo.append(...itens);
    pintar();
    c.corpo.append(grupo);
    c.valor = () => grupo.querySelector("input:checked")?.value || "";
    c.focar = () => grupo.querySelector("input").focus();
    return c;
  },

  multipla(campo, valor, mudou) {
    const c = caixaCampo(campo);
    const marcados = new Set(valor || []);
    const grupo = h("div.multipla", { id: c.id });
    campo.opcoes.forEach(texto => {
      const caixa = h("input", { type: "checkbox", value: texto });
      caixa.checked = marcados.has(texto);
      caixa.addEventListener("change", mudou);
      grupo.append(h("label", null, caixa, h("span", { texto })));
    });
    c.corpo.append(grupo);
    c.valor = () => [...grupo.querySelectorAll("input:checked")].map(i => i.value);
    c.focar = () => grupo.querySelector("input").focus();
    return c;
  },

  data(campo, valor, mudou) {
    const c = caixaCampo(campo);
    const entrada = h("input.campo", { type: "date", id: c.id, value: valor || "" });
    entrada.addEventListener("change", mudou);
    entrada.addEventListener("input", mudou);
    c.corpo.append(entrada);
    c.valor = () => entrada.value || "";
    c.focar = () => entrada.focus();
    return c;
  },

  /* Lista numerada de passos: Enter no último cria o próximo. */
  passos(campo, valor, mudou) {
    const c = caixaCampo(campo);
    let passos = (valor && valor.length) ? [...valor] : Array(Math.max(2, campo.minimo || 0)).fill("");
    const lista = h("div.passos", { id: c.id });
    const ler = () => [...lista.querySelectorAll("input")].map(i => i.value);
    const desenhar = foco => {
      lista.replaceChildren(...passos.map((texto, i) => {
        const entrada = h("input.campo", { value: texto, placeholder: texto ? null : (i === 0 ? "Primeiro passo" : "Próximo passo") });
        entrada.addEventListener("input", mudou);
        entrada.addEventListener("keydown", e => {
          if (e.key !== "Enter") return;
          e.preventDefault();
          passos = ler();
          if (i === passos.length - 1) adicionar();
          else lista.querySelectorAll("input")[i + 1].focus();
        });
        return h("div.linha", null, h("span.n", null, `${i + 1}.`), entrada,
          h("button.botao-x", { type: "button", title: "Tirar este passo", onclick: () => remover(i) }, "×"));
      }));
      if (foco !== undefined) lista.querySelectorAll("input")[foco]?.focus();
    };
    const adicionar = () => { passos = [...ler(), ""]; desenhar(passos.length - 1); mudou(); };
    const remover = i => {
      passos = ler();
      if (passos.length > 1) passos.splice(i, 1); else passos = [""];
      desenhar();
      mudou();
    };
    desenhar();
    c.corpo.append(lista, h("button.botao.leve", { type: "button", onclick: adicionar, estilo: { marginTop: "6px" } }, "+  Adicionar passo"));
    c.valor = () => ler().map(p => p.trim());
    c.focar = () => lista.querySelector("input")?.focus();
    return c;
  },

  /* Botões para escolher arquivos ou colar um print; cada arquivo com X para tirar. */
  anexos(campo, valor, mudou) {
    const c = caixaCampo(campo);
    let arquivos = [...(valor || [])];
    const itens = h("div.itens");
    const desenhar = () => {
      itens.replaceChildren(...(arquivos.length ? arquivos.map((caminho, i) =>
        h("div.item", { title: caminho }, h("span", { texto: caminho.split(/[\\/]/).pop() }),
          h("button.botao-x", { type: "button", title: "Tirar este arquivo", onclick: () => { arquivos.splice(i, 1); desenhar(); mudou(); } }, "×")))
        : [h("span.dica", null, "Nenhum arquivo (opcional). Ctrl+V cola um print copiado.")]));
    };
    const escolher = async () => {
      for (const caminho of (await chamar("escolher_anexos")) || []) if (!arquivos.includes(caminho)) arquivos.push(caminho);
      desenhar();
      mudou();
    };
    c.colar = async () => {
      const caminho = await chamar("colar_print");
      if (!caminho) {
        if (caminho === null) await mensagem("Colar print", "Não há imagem copiada. Tire o print (Win + Shift + S) e clique em Colar print de novo.");
        return;
      }
      arquivos.push(caminho);
      desenhar();
      mudou();
    };
    c.corpo.append(h("div.anexos", null,
      h("div.botoes", null,
        h("button.botao.secundario", { type: "button", id: c.id, onclick: escolher }, "Escolher arquivos"),
        h("button.botao.secundario", { type: "button", onclick: c.colar }, "Colar print")),
      itens));
    desenhar();
    c.valor = () => [...arquivos];
    c.focar = () => document.getElementById(c.id)?.focus();
    return c;
  },

  /* Bloco automático, só leitura. */
  computador(campo, valor) {
    const c = caixaCampo(campo);
    const dados = valor || {};
    c.corpo.append(h("div.computador", null, h("div.titulo", null, "Preenchido automaticamente"),
      Object.entries(dados).map(([k, v]) => [h("span.chave", { texto: k }), h("span.valor", { texto: v })])));
    c.valor = () => dados;
    c.focar = () => {};
    return c;
  },
};

function campoVisivel(campo, respostas) {
  return Object.entries(campo.mostrar_se || {}).every(([outro, valores]) => valores.includes(respostas[outro]));
}

function vazio(valor) {
  if (valor === null || valor === undefined) return true;
  if (typeof valor === "string") return !valor.trim();
  if (Array.isArray(valor)) return valor.every(vazio);
  if (typeof valor === "object") return Object.values(valor).every(vazio);
  return false;
}

/* ------------------------------------------------------------------ */
/* Tela                                                                 */
/* ------------------------------------------------------------------ */
class TelaFormulario {
  constructor(app, formulario) {
    this.app = app;
    this.f = formulario;
    this.todos = formulario.etapas.flatMap(e => e.grupos.flatMap(g => g.campos));
    this.dependencias = new Set(this.todos.flatMap(c => Object.keys(c.mostrar_se || {})));

    this.etapasEl = h("div.etapas");
    this.barra = h("div");
    this.instrucao = h("div.instrucao");
    this.corpo = h("div.corpo-form", { estilo: { flex: "1", display: "flex", flexDirection: "column" } });
    this.botaoVoltar = h("button.botao.secundario", { type: "button", onclick: () => this.voltar() }, "Cancelar");
    this.aviso = h("span.aviso");
    this.botaoAvancar = h("button.botao", { type: "button", onclick: () => this.avancar() }, "Avançar  ›");
    this.rodape = h("div.rodape-form", null, this.botaoVoltar, this.aviso, this.botaoAvancar);
    this.el = h("section.tela.formulario", null,
      trilha(formulario.nome, () => this.sair()),
      this.etapasEl, h("div.progresso", null, this.barra), this.instrucao, this.corpo, this.rodape);
    this.reiniciar();
  }

  /* Formulário em branco, com o solicitante e o computador já preenchidos. */
  reiniciar() {
    this.respostas = {};
    const nome = this.app.regular?.solicitante.valor;
    for (const c of this.todos) {
      if (c.tipo === "pessoa" && Estado.dados.nomes.includes(nome)) this.respostas[c.id] = nome;
      if (c.tipo === "computador") this.respostas[c.id] = Estado.dados.computador;
    }
    this.etapa = 0;
    this.erros = {};
    this.desenhar();
  }

  preenchido() {
    return Object.entries(this.respostas).some(([id, v]) => {
      const c = this.todos.find(x => x.id === id);
      return c && !["computador", "pessoa"].includes(c.tipo) && !vazio(v);
    });
  }

  /* Volta para a escolha. Se já tem algo preenchido, confirma antes de descartar. */
  async sair() {
    if (this.etapa !== "ok" && this.preenchido() &&
        !(await perguntar("Sair do formulário", "O que foi preenchido será descartado. Sair mesmo assim?", { sim: "Sair" }))) {
      return;
    }
    this.reiniciar();
    this.app.abrirNovo("escolha");
  }

  /* --- desenho --- */
  desenharEtapas(atual) {
    const titulos = [...this.f.etapas.map(e => e.titulo), "Resumo"];
    const partes = [];
    titulos.forEach((titulo, i) => {
      if (i) partes.push(h("span.ligacao"));
      const feita = i < atual, agora = i === atual;
      partes.push(h("span.passo", { class: feita ? "feita" : (agora ? "atual" : "") },
        feita ? check() : h("span.num", null, String(i + 1)), h("span", { texto: titulo })));
    });
    partes.push(h("span.obrigatorio", null, h("span", { estilo: { color: "var(--perigo)" } }, "*"), " obrigatório"));
    this.etapasEl.replaceChildren(...partes);
    this.barra.style.width = `${Math.min(1, (atual + 1) / titulos.length) * 100}%`;
  }

  desenhar() {
    if (this.etapa === "resumo") return this.mostrarResumo();
    if (this.etapa === "ok") return;
    const etapa = this.f.etapas[this.etapa];
    this.desenharEtapas(this.etapa);
    this.instrucao.textContent = etapa.instrucao;
    this.campos = {};
    const grupos = h("div.grupos");
    for (const grupo of etapa.grupos) {
      const coluna = h("div.grupo", null, secao(grupo.titulo));
      for (const campo of grupo.campos) {
        const w = CAMPOS[campo.tipo](campo, this.respostas[campo.id], () => this.mudou(campo));
        w.mostrarErro(this.erros[campo.id]);
        this.campos[campo.id] = { campo, w };
        coluna.append(w.el);
      }
      grupos.append(coluna);
    }
    this.corpo.replaceChildren(grupos);
    this.atualizarVisiveis();
    this.rodape.hidden = false;
    this.botaoVoltar.textContent = this.etapa === 0 ? "Cancelar" : "‹  Voltar";
    const ultima = this.etapa === this.f.etapas.length - 1;
    this.botaoAvancar.textContent = ultima ? "Revisar chamado  ›" : "Avançar  ›";
    this.definirAviso("");
    this.app.paraOTopo();
  }

  mudou(campo) {
    const item = this.campos[campo.id];
    this.respostas[campo.id] = item.w.valor();
    if (this.erros[campo.id]) { delete this.erros[campo.id]; item.w.mostrarErro(""); }
    if (this.dependencias.has(campo.id)) this.atualizarVisiveis();
  }

  /* Mostra ou esconde os campos que dependem de outra resposta (sem redesenhar a etapa). */
  atualizarVisiveis() {
    for (const { campo, w } of Object.values(this.campos)) w.el.hidden = !campoVisivel(campo, this.respostas);
  }

  definirAviso(texto, erro = false) {
    this.aviso.textContent = texto;
    this.aviso.classList.toggle("erro", erro);
  }

  async mostrarResumo() {
    this.desenharEtapas(this.f.etapas.length);
    this.instrucao.textContent = "Confira antes de enviar. É assim que o TI vai receber o seu chamado.";
    const partes = (await chamar("resumo", this.f.id, this.respostas)) || [];
    this.corpo.replaceChildren(h("div.resumo", null, partes.map(([titulo, linhas], i) =>
      h("div.bloco-resumo", null,
        h("div.topo-bloco", null,
          h("h4", null, h("span.n", null, String(i + 1)), titulo),
          h("button.botao.leve", { type: "button", onclick: () => this.irPara(i) }, "Editar")),
        linhas.length
          ? h("div.pares", null, linhas.map(([nome, texto]) => [h("span.chave", { texto: nome }), h("span.valor", { texto })]))
          : h("div.vazio-resumo", null, "Nada preenchido nesta etapa.")))));
    this.botaoVoltar.textContent = "‹  Voltar";
    this.botaoAvancar.textContent = "Enviar chamado";
    this.definirAviso(this.f.aviso_envio);
    this.app.paraOTopo();
  }

  mostrarConfirmacao(protocolo) {
    this.etapa = "ok";
    this.desenharEtapas(this.f.etapas.length + 1);
    this.instrucao.textContent = "";
    this.rodape.hidden = true;
    const outro = h("button.botao", { type: "button", onclick: () => this.sair() }, "Abrir outro");
    this.corpo.replaceChildren(h("div.confirmacao", null, h("div.caixa", null,
      check(),
      h("h2", null, "Chamado registrado"),
      h("div.protocolo", { texto: protocolo }),
      h("p", { texto: this.f.texto_confirmacao }),
      h("div.botoes", null,
        h("button.botao.secundario", { type: "button", onclick: () => this.verChamado(protocolo) }, "Ver chamado"),
        outro))));
    outro.focus();
  }

  async verChamado(protocolo) {
    await this.sair();
    this.app.mostrar("chamados");
    this.app.chamados.selecionar(protocolo);
  }

  /* --- navegação --- */
  irPara(n) {
    this.etapa = n;
    this.erros = {};
    this.desenhar();
  }

  voltar() {
    if (this.etapa === "resumo") return this.irPara(this.f.etapas.length - 1);
    if (this.etapa === 0) return this.sair();
    this.irPara(this.etapa - 1);
  }

  async avancar() {
    if (this.etapa === "resumo") return this.enviar();
    const erros = await ocupado(this.botaoAvancar, null, chamar("validar_etapa", this.f.id, this.etapa, this.respostas));
    if (erros === undefined) return;
    this.erros = erros;
    const ids = Object.keys(erros);
    if (ids.length) {
      for (const [id, { w }] of Object.entries(this.campos)) w.mostrarErro(erros[id]);
      this.definirAviso(`Confira os campos marcados (${ids.length}).`, true);
      this.campos[ids[0]]?.w.focar();
      return;
    }
    if (this.etapa === this.f.etapas.length - 1) {
      this.etapa = "resumo";
      this.mostrarResumo();
    } else {
      this.irPara(this.etapa + 1);
    }
  }

  async enviar() {
    const r = await ocupado(this.botaoAvancar, "Enviando...", chamar("enviar_formulario", this.f.id, this.respostas));
    if (!r) return;
    if (r.erros) { // alguma etapa ficou incompleta: volta para ela com os campos marcados
      this.irPara(r.etapa);
      return this.avancar();
    }
    if (r.erro) { await mensagem(r.erro.titulo, r.erro.texto); return; }
    if (r.falhas && r.falhas.length) {
      await mensagem("Anexos", `O chamado ${r.protocolo} foi registrado, mas estes arquivos não puderam ser copiados ` +
                               `para a rede: ${r.falhas.join(", ")}.\n\nMande-os ao TI por outro meio.`);
    }
    avisar(r.aviso);
    this.app.chamados.recarregar();
    this.mostrarConfirmacao(r.protocolo);
  }

  /* Ctrl+V fora de um campo de texto, na etapa dos anexos, cola o print copiado. */
  colar() {
    if (typeof this.etapa !== "number") return false;
    const anexos = Object.values(this.campos || {}).find(({ campo, w }) => campo.tipo === "anexos" && !w.el.hidden);
    if (!anexos) return false;
    anexos.w.colar();
    return true;
  }
}
