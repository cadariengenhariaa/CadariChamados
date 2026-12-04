"use strict";
/*
 * Peças comuns das telas: criação de elementos, chamadas ao Python (janela.py, classe Api),
 * caixas de mensagem e confirmação com a identidade visual da Cadari, título de seção com a
 * listra e a barra de avisos.
 */

const Estado = { dados: null }; // resultado de api.dados_iniciais()

/* Cria um elemento: h("div.classe", {atributos}, filhos...). on<evento> liga um evento. */
function h(tag, attrs, ...filhos) {
  const [nome, ...classes] = tag.split(".");
  const el = document.createElement(nome || "div");
  if (classes.length) el.className = classes.join(" ");
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.classList.add(...String(v).split(" ").filter(Boolean));
    else if (k === "texto") el.textContent = v;
    else if (k === "estilo") Object.assign(el.style, v);
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v;
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const f of filhos.flat(Infinity)) {
    if (f === null || f === undefined || f === false) continue;
    el.append(f instanceof Node ? f : document.createTextNode(String(f)));
  }
  return el;
}

function svg(codigo, classe) {
  const t = document.createElement("template");
  t.innerHTML = codigo.trim();
  const el = t.content.firstElementChild;
  if (classe) el.classList.add(...classe.split(" "));
  return el;
}

/* Check da Cadari, medido no arquivo da marca: perna esquerda em dourado secundário, direita em dourado. */
const SVG_CHECK = `<svg class="check" viewBox="0 0 92 100" aria-hidden="true">
  <polygon points="0,50 26,50 35,72 22.7,100" fill="#AA9978"/>
  <polygon points="67,0 91.8,0 47.7,100 22.7,100" fill="#BCA985"/></svg>`;
const SVG_SETA = `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4.5 6 8.5 10 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const SVG_LUPA = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>`;

function check() { return svg(SVG_CHECK); }

/* Título de seção com a listra para tópicos (no tema escuro, só o check). */
function secao(texto) {
  return h("h2.secao", null, check(), h("span", { texto }));
}

function trilha(atual, voltar) {
  return h("nav.trilha", null,
    h("button", { type: "button", onclick: voltar }, "‹  Novo chamado"),
    h("span", null, "›"),
    h("span.atual", { texto: atual }));
}

function rotulo(texto, obrigatorio, para) {
  return h("label.rotulo", { for: para }, texto, obrigatorio ? h("span.obrig", null, "*") : null);
}

/* ------------------------------------------------------------------ */
/* Chamadas ao Python                                                   */
/* ------------------------------------------------------------------ */
/*
 * Chama um método da Api (janela.py). Erro inesperado no Python aparece numa caixa e
 * devolve undefined; o detalhe já foi gravado no log pelo Python.
 */
async function chamar(nome, ...args) {
  try {
    return await window.pywebview.api[nome](...args);
  } catch (e) {
    const texto = (e && (e.message || String(e))) || "erro desconhecido";
    await mensagem("Erro inesperado", `${texto}\n\nO detalhe foi gravado no log do programa.`);
    return undefined;
  }
}

/* Mostra um botão como ocupado enquanto a promessa não termina (a janela continua respondendo). */
async function ocupado(botao, texto, promessa) {
  const original = botao.textContent;
  botao.disabled = true;
  botao.classList.add("ocupado");
  if (texto) botao.textContent = texto;
  try {
    return await promessa;
  } finally {
    botao.disabled = false;
    botao.classList.remove("ocupado");
    if (texto) botao.textContent = original;
  }
}

/* ------------------------------------------------------------------ */
/* Barra de avisos (embaixo): mensagens de sucesso. Erros usam caixa.   */
/* ------------------------------------------------------------------ */
function avisar(texto) {
  const el = document.getElementById("aviso");
  const agora = new Date();
  el.textContent = `${String(agora.getHours()).padStart(2, "0")}:${String(agora.getMinutes()).padStart(2, "0")}  ${texto}`;
  el.title = texto;
  el.classList.remove("novo");
  void el.offsetWidth;
  el.classList.add("novo");
}

/* ------------------------------------------------------------------ */
/* Caixas por cima da janela (modais)                                   */
/* ------------------------------------------------------------------ */
const _modais = [];

function focaveis(raiz) {
  return [...raiz.querySelectorAll("button, input, textarea, select, [tabindex]")]
    .filter(e => !e.disabled && e.tabIndex >= 0 && e.offsetParent !== null);
}

/*
 * Abre uma caixa modal: bloqueia o resto da janela até ser fechada. Esc fecha (resposta null).
 * Devolve {elemento, fechar(resposta), resposta: Promise}.
 */
function abrirModal(modal, { principal } = {}) {
  fecharPopups();
  const anterior = document.activeElement;
  const fundo = h("div.fundo-modal", null, modal);
  document.getElementById("modais").append(fundo);
  let resolver;
  const resposta = new Promise(r => { resolver = r; });
  const controle = {
    elemento: modal,
    resposta,
    fechar(valor = null) {
      const i = _modais.indexOf(controle);
      if (i >= 0) _modais.splice(i, 1);
      fundo.remove();
      if (anterior && document.contains(anterior)) anterior.focus();
      resolver(valor);
    },
    principal,
  };
  _modais.push(controle);
  // Clique fora da caixa: ela treme, como as caixas do Windows
  fundo.addEventListener("mousedown", e => {
    if (e.target !== fundo) return;
    e.preventDefault();
    modal.classList.remove("tremer");
    void modal.offsetWidth;
    modal.classList.add("tremer");
  });
  requestAnimationFrame(() => (principal || focaveis(modal)[0] || modal).focus());
  return controle;
}

function modalDoTopo() { return _modais[_modais.length - 1]; }

document.addEventListener("keydown", e => {
  const topo = modalDoTopo();
  if (!topo) return;
  if (e.key === "Escape") { e.preventDefault(); topo.fechar(null); return; }
  if (e.key === "Enter" && topo.principal && e.target.tagName !== "TEXTAREA" && e.target.tagName !== "BUTTON") {
    e.preventDefault(); topo.principal.click(); return;
  }
  if (e.key === "Tab") { // o foco não sai da caixa
    const itens = focaveis(topo.elemento);
    if (!itens.length) return;
    const i = itens.indexOf(document.activeElement);
    const prox = e.shiftKey ? (i <= 0 ? itens.length - 1 : i - 1) : (i === itens.length - 1 ? 0 : i + 1);
    e.preventDefault();
    itens[prox].focus();
  }
}, true);

function cabecalhoModal(titulo) {
  return [h("div.cabecalho", null, check(), h("span", { texto: titulo })), h("div.linha-dourada")];
}

/*
 * Caixa de mensagem: botões alinhados à direita, na ordem pedida.
 * Resolve com o texto do botão clicado (null se fechada com Esc).
 */
function dialogo(titulo, texto, { botoes = ["OK"], principal = 0, perigo = null } = {}) {
  const modal = h("div.modal", { role: "dialog", "aria-modal": "true", "aria-label": titulo },
    cabecalhoModal(titulo),
    h("div.conteudo", { texto }),
    h("div.botoes"),
    h("div.rodape.fino", null, check()));
  let controle;
  const els = botoes.map((nome, i) => {
    const classe = nome === perigo ? "perigo-cheio" : (i === principal ? "" : "secundario");
    return h("button.botao", { type: "button", class: classe, onclick: () => controle.fechar(nome) }, nome);
  });
  modal.querySelector(".botoes").append(...els);
  controle = abrirModal(modal, { principal: els[principal] });
  return controle.resposta;
}

function mensagem(titulo, texto) {
  return dialogo(titulo, texto);
}

/* Confirmação. True só se a pessoa clicar no botão de confirmar. Com perigo, o destaque fica no Cancelar. */
async function perguntar(titulo, texto, { sim = "Sim", nao = "Cancelar", perigo = false } = {}) {
  const r = await dialogo(titulo, texto, { botoes: [sim, nao], principal: perigo ? 1 : 0, perigo: perigo ? sim : null });
  return r === sim;
}

/* Copia um texto para a área de transferência (também funciona sem permissão especial). */
function copiarTexto(texto) {
  const area = h("textarea", { estilo: { position: "fixed", opacity: "0" } });
  area.value = texto;
  document.body.append(area);
  area.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
  area.remove();
  return ok;
}

/* ------------------------------------------------------------------ */
/* Datas e teclado                                                      */
/* ------------------------------------------------------------------ */
function hojeISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/* Vai para o campo seguinte (ou anterior) da tela, como o Tab. */
function proximoCampo(atual, voltar = false) {
  const itens = focaveis(document.getElementById("corpo"));
  const i = itens.indexOf(atual);
  const prox = itens[i + (voltar ? -1 : 1)];
  if (prox) prox.focus();
}

/* Texto sem acento e em minúsculas, para comparar nomes. */
function chaveTexto(texto) {
  return String(texto ?? "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

/* Erros de JavaScript vão para o log do programa. */
window.addEventListener("error", e => {
  try { window.pywebview?.api?.registrar_erro_js(`${e.message} (${e.filename}:${e.lineno})`); } catch (_) { /* sem ponte */ }
});
window.addEventListener("unhandledrejection", e => {
  try { window.pywebview?.api?.registrar_erro_js(`Promessa rejeitada: ${e.reason?.message || e.reason}`); } catch (_) { /* sem ponte */ }
});
