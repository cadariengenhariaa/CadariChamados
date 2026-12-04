"use strict";
/*
 * Lista suspensa que completa enquanto se digita, como a do Excel (tarefa S04):
 * - "He" já mostra Henrique, com o resto selecionado; sem acento e sem maiúscula;
 *   se nada começar com o texto, procura pelo começo de cada palavra ("gom" -> Lucas Gomes);
 * - só aceita o que existe na lista: letra que não combina com nada é ignorada;
 * - setas, Home/End e a rolagem do mouse (com a lista em foco) trocam o item;
 * - Enter confirma e vai para o próximo campo; Tab segue normalmente; Alt+seta abre a lista.
 */

function completar(valores, digitado) {
  const busca = chaveTexto(digitado).trim();
  if (!busca) return null;
  for (const v of valores) if (chaveTexto(v).startsWith(busca)) return v;
  for (const v of valores) if (chaveTexto(v).split(/\s+/).some(p => p.startsWith(busca))) return v;
  return null;
}

let _popupAberto = null;
function fecharPopups() { if (_popupAberto) _popupAberto.fechar(); }

// Rolar a tela ou mudar o tamanho da janela fecha a lista aberta (ela não acompanharia o campo)
document.addEventListener("scroll", e => {
  if (_popupAberto && !(_popupAberto.popup && _popupAberto.popup.contains(e.target))) fecharPopups();
}, true);
window.addEventListener("resize", fecharPopups);

class Lista {
  constructor({ valores = [], valor = "", vazio = "Selecione", aoMudar = null, id = null } = {}) {
    this.valores = valores;
    this.vazio = vazio;
    this.aoMudar = aoMudar;
    this._valor = "";
    this.digitado = "";
    this.popup = null;
    this.entrada = h("input", { type: "text", id, autocomplete: "off", spellcheck: "false", role: "combobox", "aria-expanded": "false" });
    this.seta = h("button.seta", { type: "button", tabindex: "-1", "aria-label": "Abrir a lista" }, svg(SVG_SETA));
    this.el = h("div.lista", null, this.entrada, this.seta);
    this.definir(valor);

    this.entrada.addEventListener("keydown", e => this._tecla(e));
    this.entrada.addEventListener("focus", () => { this.digitado = ""; this.entrada.select(); });
    this.entrada.addEventListener("blur", () => { this.fechar(); this.digitado = ""; this._mostrar(); });
    this.entrada.addEventListener("input", () => this._mostrar()); // nada entra sem passar pela lista
    this.entrada.addEventListener("paste", e => e.preventDefault());
    this.entrada.addEventListener("mousedown", e => { e.preventDefault(); this.entrada.focus(); this.alternar(); });
    this.seta.addEventListener("mousedown", e => { e.preventDefault(); this.entrada.focus(); this.alternar(); });
    this.el.addEventListener("wheel", e => {
      if (e.ctrlKey || document.activeElement !== this.entrada || this.popup) return; // Ctrl + rolagem é o zoom
      e.preventDefault();
      this.digitado = "";
      this.navegar(e.deltaY < 0 ? -1 : 1);
    }, { passive: false });
  }

  get valor() { return this._valor; }

  /* Troca o valor sem avisar quem escuta (usado pelo programa, não pela pessoa). */
  definir(valor) {
    this._valor = valor || "";
    this._mostrar();
  }

  opcoes(valores) {
    this.valores = valores;
    if (this.popup) this._desenharPopup();
  }

  desativar(sim) {
    this.entrada.disabled = !!sim;
    this.el.classList.toggle("desativada", !!sim);
  }

  focar() { this.entrada.focus(); }

  escolher(valor) {
    if (valor === this._valor) return;
    this._valor = valor;
    this._mostrar();
    this._marcarNoPopup();
    if (this.aoMudar) this.aoMudar(valor);
  }

  navegar(passo) {
    if (!this.valores.length) return;
    const i = this.valores.indexOf(this._valor);
    const novo = Math.max(0, Math.min(this.valores.length - 1, (i < 0 ? (passo > 0 ? -1 : 0) : i) + passo));
    this.escolher(this.valores[novo]);
    this.entrada.select();
  }

  _mostrar() {
    this.entrada.value = this._valor || this.vazio;
    this.el.classList.toggle("vazia", !this._valor);
  }

  _marcarResto(quantos) {
    // Seleciona o que o programa completou, depois do que a pessoa digitou (como no Excel)
    if (quantos > 0) this.entrada.setSelectionRange(quantos, this.entrada.value.length);
    else this.entrada.select();
  }

  _digitar(letra) {
    const texto = this.digitado + letra;
    const achado = completar(this.valores, texto);
    if (achado === null) return;
    this.digitado = texto;
    this.escolher(achado);
    this.abrir();
    // na busca por palavra ("gom" em Lucas Gomes) não há como marcar o resto: seleciona tudo
    this._marcarResto(chaveTexto(achado).startsWith(chaveTexto(texto)) ? texto.length : 0);
  }

  _apagar() {
    const texto = this.digitado.slice(0, -1);
    this.digitado = texto;
    if (!texto) { this.entrada.select(); return; }
    const achado = completar(this.valores, texto);
    if (achado) this.escolher(achado);
    this._marcarResto(achado && chaveTexto(achado).startsWith(chaveTexto(texto)) ? texto.length : 0);
  }

  _tecla(e) {
    if (e.altKey && (e.key === "ArrowDown" || e.key === "ArrowUp")) { e.preventDefault(); this.alternar(); return; }
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    const passos = { ArrowUp: -1, ArrowDown: 1, PageUp: -8, PageDown: 8 };
    if (e.key in passos) { e.preventDefault(); this.digitado = ""; this.navegar(passos[e.key]); return; }
    switch (e.key) {
      case "Home": e.preventDefault(); this.digitado = ""; this.navegar(-this.valores.length); return;
      case "End": e.preventDefault(); this.digitado = ""; this.navegar(this.valores.length); return;
      case "Backspace": e.preventDefault(); this._apagar(); return;
      case "Delete": e.preventDefault(); return;
      case "Enter":
        e.preventDefault();
        this.fechar();
        this.digitado = "";
        proximoCampo(this.entrada);
        return;
      case "Escape":
        if (this.popup) { e.preventDefault(); e.stopPropagation(); this.fechar(); }
        return;
      case "Tab":
        this.fechar();
        this.digitado = "";
        return;
      default:
        if (e.key.length === 1) { e.preventDefault(); this._digitar(e.key); }
    }
  }

  /* --- lista aberta --- */
  alternar() { if (this.popup) this.fechar(); else this.abrir(); }

  abrir() {
    if (this.popup || this.entrada.disabled) return;
    fecharPopups();
    this.popup = h("div.popup-lista", { role: "listbox" });
    document.getElementById("camada").append(this.popup);
    this._desenharPopup();
    this._posicionar();
    this._marcarNoPopup();
    _popupAberto = this;
    this.el.classList.add("aberta");
    this.entrada.setAttribute("aria-expanded", "true");
  }

  fechar() {
    if (!this.popup) return;
    this.popup.remove();
    this.popup = null;
    if (_popupAberto === this) _popupAberto = null;
    this.el.classList.remove("aberta");
    this.entrada.setAttribute("aria-expanded", "false");
  }

  _desenharPopup() {
    this.popup.replaceChildren(...this.valores.map(v => h("div", {
      role: "option", texto: v, title: v,
      onmousedown: e => { e.preventDefault(); this.digitado = ""; this.escolher(v); this.fechar(); this.entrada.select(); },
    })));
    this._marcarNoPopup();
  }

  _marcarNoPopup() {
    if (!this.popup) return;
    const i = this.valores.indexOf(this._valor);
    [...this.popup.children].forEach((item, n) => item.classList.toggle("marcado", n === i));
    const marcado = this.popup.children[i];
    if (!marcado) return;
    // rola só a lista (scrollIntoView rolaria também a tela por trás)
    const p = this.popup, topo = marcado.offsetTop, base = topo + marcado.offsetHeight;
    if (topo < p.scrollTop) p.scrollTop = topo;
    else if (base > p.scrollTop + p.clientHeight) p.scrollTop = base - p.clientHeight;
  }

  _posicionar() {
    // Medidas da tela convertidas para o espaço do #raiz, que tem o zoom aplicado
    const raiz = document.getElementById("raiz");
    const R = raiz.getBoundingClientRect();
    const r = this.el.getBoundingClientRect();
    const escala = (R.width / raiz.offsetWidth) || 1;
    const p = this.popup.style;
    p.left = `${(r.left - R.left) / escala}px`;
    p.minWidth = `${r.width / escala}px`;
    p.maxWidth = `${Math.max(r.width / escala, 460)}px`;
    const abaixo = (R.bottom - r.bottom) / escala;
    const acima = (r.top - R.top) / escala;
    if (abaixo < 220 && acima > abaixo) {
      p.bottom = `${(R.bottom - r.top) / escala + 4}px`;
      p.maxHeight = `${Math.min(280, acima - 12)}px`;
    } else {
      p.top = `${(r.bottom - R.top) / escala + 4}px`;
      p.maxHeight = `${Math.min(280, abaixo - 12)}px`;
    }
  }
}
