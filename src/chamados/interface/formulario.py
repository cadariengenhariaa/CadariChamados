"""
Tela genérica de formulário em etapas.

Desenha qualquer formulário de chamados.formularios: cabeçalho com as etapas, um grupo por
coluna, validação ao avançar, resumo para conferir e confirmação com o protocolo.
As regras ficam no núcleo (formularios e servico); aqui só a apresentação.
Cabe sem rolagem na janela mínima (1180 x 700).
"""

import logging
import os
import platform
import tempfile
import tkinter as tk
from datetime import datetime
from tkinter import filedialog

import customtkinter

from chamados import formularios, verificacao
from chamados.config import URGENCIA_PADRAO, usuario_atual
from chamados.database import atualizar_chamado_db
from chamados.equipe import responsavel_padrao
from chamados.servico import ErroIntegracao, registrar_formulario, sincronizar_tarefa
from chamados.interface import dialogos, tema
from chamados.interface.comum import Trilha, seletor_data

SELECIONE = "Selecione"
EXTENSOES = [("Imagens e vídeos", "*.png *.jpg *.jpeg *.gif *.bmp *.mp4 *.avi *.mov *.wmv"), ("Todos", "*.*")]


def informacoes_computador(itens_verificacao):
    """Dados do bloco automático 'Informações do computador', a partir da última verificação."""
    situacao = {it.nome: it.situacao for it in itens_verificacao or []}

    def estado(nome, bom, ruim):
        if nome not in situacao:
            return "Não verificado"
        return bom if situacao[nome] == verificacao.OK else ruim

    return {
        "Nome": platform.node(),
        "Sistema": f"{platform.system()} {platform.release()} ({platform.version()})",
        "Usuário": usuario_atual(),
        "Pasta da rede": estado("Pasta da rede", "Conectada", "Com problema"),
        "FlowUp": estado("Conexão com o FlowUp", "Acessível", "Sem acesso"),
    }


class Etapas(tk.Canvas):
    """Etapas numeradas (feita com check, atual destacada) e a barra dourada de progresso."""

    def __init__(self, pai, titulos):
        super().__init__(pai, height=44, highlightthickness=0, bd=0)
        self.titulos, self.atual = titulos, 0
        self.bind("<Configure>", lambda e: self.desenhar())

    def mostrar(self, atual):
        self.atual = atual
        self.desenhar()

    def desenhar(self):
        self.delete("all")
        f = tema.fator()
        h, largura = round(44 * f), self.winfo_width()
        self.configure(bg=tema.cor("fundo"), height=h)
        x, meio, r = 0, round(16 * f), round(12 * f)
        for i, titulo in enumerate(self.titulos):
            feita, atual = i < self.atual, i == self.atual
            if i:
                self.create_line(x, meio, x + round(28 * f), meio, fill=tema.cor("borda"))
                x += round(40 * f)
            if feita:
                tema.desenhar_check(self, x + 2, meio - r + 2, 2 * r - 4)
            else:
                self.create_oval(x, meio - r, x + 2 * r, meio + r, outline=tema.cor("borda"),
                                 fill=tema.cor("primario") if atual else "")
                self.create_text(x + r, meio, text=str(i + 1), font=tema.fonte_tk(9, "bold"),
                                 fill=tema.cor("primario_texto") if atual else tema.cor("texto_2"))
            fonte = tema.fonte_tk(11, "bold" if atual else "normal")
            item = self.create_text(x + 2 * r + round(8 * f), meio, text=titulo, anchor="w", font=fonte,
                                    fill=tema.cor("texto") if atual or feita else tema.cor("texto_2"))
            x = self.bbox(item)[2] + round(12 * f)
        self.create_text(largura, meio, text="* obrigatório", anchor="e", font=tema.fonte_tk(9),
                         fill=tema.cor("texto_2"))
        base = h - round(4 * f)
        self.create_rectangle(0, base, largura, base + round(3 * f), fill=tema.cor("campo_borda"), width=0)
        total = max(1, len(self.titulos))
        self.create_rectangle(0, base, largura * min(1, (self.atual + 1) / total), base + round(3 * f),
                              fill=tema.DOURADO, width=0)


# ---------------------------------------------------------------------------
# Campos: cada um sabe se desenhar, ler o valor e mostrar o erro
# ---------------------------------------------------------------------------
class CampoTela(customtkinter.CTkFrame):
    def __init__(self, pai, campo, tela):
        super().__init__(pai, fg_color="transparent")
        self.campo, self.tela = campo, tela
        self.grid_columnconfigure(0, weight=1)
        rotulo = campo.rotulo + (" *" if campo.obrigatorio else "")
        tema.rotulo(self, rotulo).grid(row=0, column=0, sticky="w", pady=(4, 0))
        linha = 1
        if campo.ajuda:
            tema.rotulo(self, campo.ajuda, 8).grid(row=1, column=0, sticky="w")
            linha = 2
        self.corpo = customtkinter.CTkFrame(self, fg_color="transparent")
        self.corpo.grid(row=linha, column=0, sticky="nsew", pady=(1, 0))
        self.corpo.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(linha, weight=1 if campo.tipo == "texto_longo" else 0)
        self.erro = customtkinter.CTkLabel(self, text="", text_color=tema.COR["perigo"], font=tema.fonte(9),
                                           anchor="w", height=16)
        self.erro.grid(row=linha + 1, column=0, sticky="w")
        self.erro.grid_remove()
        self.montar(tela.respostas.get(campo.id))

    # padrão: subclasses implementam
    def montar(self, valor):
        raise NotImplementedError

    def valor(self):
        raise NotImplementedError

    def guardar(self, *_):
        self.tela.respostas[self.campo.id] = self.valor()
        if self.campo.id in self.tela.dependencias:
            self.tela.after_idle(self.tela.redesenhar_etapa)

    def mostrar_erro(self, texto):
        if texto:
            self.erro.configure(text=texto)
            self.erro.grid()
        else:
            self.erro.grid_remove()
        self.realcar(bool(texto))

    def realcar(self, com_erro):
        cor = tema.COR["perigo"] if com_erro else tema.COR["campo_borda"]
        for w in self.corpo.winfo_children():
            if isinstance(w, (customtkinter.CTkEntry, customtkinter.CTkComboBox, customtkinter.CTkTextbox)):
                w.configure(border_color=cor)


class CampoTexto(CampoTela):
    def montar(self, valor):
        self.entrada = tema.campo(self.corpo, placeholder_text=self.campo.exemplo or None)
        self.entrada.grid(row=0, column=0, sticky="ew")
        if valor:
            self.entrada.insert(0, valor)
        self.entrada.bind("<KeyRelease>", self.guardar)

    def valor(self):
        return self.entrada.get().strip()


class CampoTextoLongo(CampoTela):
    def montar(self, valor):
        self.caixa = tema.caixa_texto(self.corpo, 54)
        self.caixa.grid(row=0, column=0, sticky="nsew")
        self.corpo.grid_rowconfigure(0, weight=1)
        if valor:
            self.caixa.insert("1.0", valor)
        elif self.campo.exemplo:
            self.caixa.insert("1.0", self.campo.exemplo)
            self.caixa.configure(text_color=tema.COR["texto_2"])
            self._exemplo = True
            self.caixa.bind("<FocusIn>", self._tirar_exemplo)
        self.caixa.bind("<KeyRelease>", self.guardar)

    def _tirar_exemplo(self, _e=None):
        if getattr(self, "_exemplo", False):
            self._exemplo = False
            self.caixa.delete("1.0", "end")
            self.caixa.configure(text_color=tema.COR["texto"])

    def valor(self):
        return "" if getattr(self, "_exemplo", False) else self.caixa.get("1.0", "end-1c").strip()


class CampoLista(CampoTela):
    def opcoes(self):
        return self.campo.textos_opcoes()

    def montar(self, valor):
        self.lista = tema.lista(self.corpo, self.opcoes(), command=self.guardar, state="readonly")
        self.lista.grid(row=0, column=0, sticky="ew")
        self.lista.set(valor if valor in self.opcoes() else SELECIONE)

    def valor(self):
        v = self.lista.get()
        return "" if v == SELECIONE else v


class CampoPessoa(CampoLista):
    def opcoes(self):
        return list(self.tela.app.nomes)


class CampoEscolha(CampoTela):
    """Poucas opções curtas: botões lado a lado."""

    def montar(self, valor):
        self.seg = customtkinter.CTkSegmentedButton(
            self.corpo, values=self.campo.textos_opcoes(), command=self.guardar, height=36, corner_radius=4,
            font=tema.fonte(11), fg_color=tema.COR["campo"], unselected_color=tema.COR["campo"],
            unselected_hover_color=tema.COR["selecao"], selected_color=tema.COR["primario"],
            selected_hover_color=tema.COR["primario_hover"], text_color=tema.COR["texto"])
        self.seg.grid(row=0, column=0, sticky="ew")
        if valor:
            self.seg.set(valor)
        self._pintar()

    def guardar(self, *a):
        self._pintar()
        super().guardar(*a)

    def _pintar(self):
        # texto claro só no botão escolhido (o CustomTkinter usa a mesma cor para todos)
        for nome, botao in self.seg._buttons_dict.items():
            botao.configure(text_color=tema.COR["primario_texto"] if nome == self.seg.get() else tema.COR["texto"])

    def valor(self):
        return self.seg.get() or ""


class CampoEtiquetas(CampoTela):
    """Opções em etiquetas arredondadas, duas por linha; a escolhida fica preenchida."""

    def montar(self, valor):
        self.atual = valor or ""
        self.botoes = {}
        linha = None
        for i, texto in enumerate(self.campo.textos_opcoes()):
            if i % 2 == 0:  # duas por linha, para caber na coluna
                linha = customtkinter.CTkFrame(self.corpo, fg_color="transparent")
                linha.grid(row=i // 2, column=0, sticky="w", pady=(0, 4))
            b = customtkinter.CTkButton(linha, text=texto, height=30, width=20, corner_radius=15, border_width=1,
                                        font=tema.fonte(10), command=lambda t=texto: self.escolher(t))
            b.pack(side="left", padx=(0, 8))
            self.botoes[texto] = b
        self._pintar()

    def escolher(self, texto):
        self.atual = texto
        self._pintar()
        self.guardar()

    def _pintar(self):
        for texto, b in self.botoes.items():
            sel = texto == self.atual
            b.configure(fg_color=tema.COR["primario"] if sel else tema.COR["fundo"],
                        hover_color=tema.COR["primario_hover"] if sel else tema.COR["selecao"],
                        text_color=tema.COR["primario_texto"] if sel else tema.COR["texto"],
                        border_color=tema.COR["primario"] if sel else tema.COR["campo_borda"])

    def realcar(self, com_erro):
        if com_erro:
            for b in self.botoes.values():
                b.configure(border_color=tema.COR["perigo"])
        else:
            self._pintar()

    def valor(self):
        return self.atual


class CampoOpcoesDetalhadas(CampoTela):
    """Opções com explicação curta ao lado, uma embaixo da outra."""

    def montar(self, valor):
        self.var = tk.StringVar(value=valor or "")
        for i, (texto, explicacao) in enumerate(self.campo.opcoes):
            caixa = customtkinter.CTkFrame(self.corpo, fg_color=tema.COR["fundo"], border_width=1, corner_radius=4,
                                           border_color=tema.COR["campo_borda"])
            caixa.grid(row=i, column=0, sticky="ew", pady=(0, 4))
            customtkinter.CTkRadioButton(caixa, text=texto, variable=self.var, value=texto, command=self.guardar,
                                         radiobutton_width=18, radiobutton_height=18, border_width_unchecked=2,
                                         border_width_checked=5, font=tema.fonte(11, "bold"),
                                         text_color=tema.COR["texto"], fg_color=tema.COR["primario"],
                                         hover_color=tema.COR["primario_hover"], border_color=tema.COR["borda"]
                                         ).pack(side="left", padx=(10, 6), pady=6)
            tema.rotulo(caixa, explicacao, 9).pack(side="left", padx=(0, 10))

    def valor(self):
        return self.var.get()


class CampoMultipla(CampoTela):
    def montar(self, valor):
        self.vars = {}
        for i, texto in enumerate(self.campo.textos_opcoes()):
            var = tk.BooleanVar(value=texto in (valor or []))
            customtkinter.CTkCheckBox(self.corpo, text=texto, variable=var, command=self.guardar, height=24,
                                      checkbox_width=18, checkbox_height=18, corner_radius=3, border_width=1,
                                      font=tema.fonte(10), text_color=tema.COR["texto"],
                                      fg_color=tema.COR["primario"], hover_color=tema.COR["selecao"],
                                      border_color=tema.COR["borda"], checkmark_color=tema.COR["primario_texto"]
                                      ).grid(row=i, column=0, sticky="w", pady=1)
            self.vars[texto] = var

    def valor(self):
        return [t for t, v in self.vars.items() if v.get()]


class CampoData(CampoTela):
    """Data opcional: começa vazia; o calendário abre pela seta."""

    def montar(self, valor):
        self.entrada = seletor_data(self.corpo)
        self.entrada.grid(row=0, column=0, sticky="w")
        self.entrada.delete(0, "end")
        if valor:
            self.entrada.insert(0, formularios.data_br(valor))
        self.entrada.bind("<<DateEntrySelected>>", self.guardar)
        self.entrada.bind("<KeyRelease>", self.guardar)

    def valor(self):
        texto = self.entrada.get().strip()
        try:
            return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d") if texto else ""
        except ValueError:
            return ""


class CampoPassos(CampoTela):
    """Lista numerada de passos; Enter no último cria o próximo."""

    def montar(self, valor):
        self.passos = list(valor or []) or [""] * max(2, self.campo.minimo)
        self.linhas = customtkinter.CTkFrame(self.corpo, fg_color="transparent")
        self.linhas.grid(row=0, column=0, sticky="ew")
        self.linhas.grid_columnconfigure(1, weight=1)
        customtkinter.CTkButton(self.corpo, text="+  Adicionar passo", command=self.adicionar, width=10, height=28,
                                fg_color="transparent", hover_color=tema.COR["secundario_hover"],
                                text_color=tema.COR["texto"], font=tema.fonte(10, "bold")
                                ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.desenhar()

    def desenhar(self, foco=None):
        for w in self.linhas.winfo_children():
            w.destroy()
        self.entradas = []
        for i, texto in enumerate(self.passos):
            tema.rotulo(self.linhas, f"{i + 1}.", 10).grid(row=i, column=0, sticky="w", padx=(0, 6), pady=2)
            e = tema.campo(self.linhas, placeholder_text="Próximo passo" if not texto else None)
            e.grid(row=i, column=1, sticky="ew", pady=2)
            if texto:
                e.insert(0, texto)
            e.bind("<KeyRelease>", self.guardar)
            e.bind("<Return>", lambda ev, n=i: self._enter(n))
            customtkinter.CTkButton(self.linhas, text="×", width=28, height=28, fg_color="transparent",
                                    hover_color=tema.COR["secundario_hover"], text_color=tema.COR["texto_2"],
                                    font=tema.fonte(12), command=lambda n=i: self.remover(n)
                                    ).grid(row=i, column=2, padx=(4, 0))
            self.entradas.append(e)
        if foco is not None and foco < len(self.entradas):
            self.entradas[foco].focus_set()

    def _enter(self, n):
        self.passos = self.valor_bruto()
        if n == len(self.passos) - 1:
            self.adicionar()
        else:
            self.entradas[n + 1].focus_set()
        return "break"

    def adicionar(self):
        self.passos = self.valor_bruto() + [""]
        self.desenhar(foco=len(self.passos) - 1)
        self.guardar()

    def remover(self, n):
        passos = self.valor_bruto()
        if len(passos) > 1:
            passos.pop(n)
        else:
            passos = [""]
        self.passos = passos
        self.desenhar()
        self.guardar()

    def valor_bruto(self):
        return [e.get() for e in self.entradas]

    def valor(self):
        return [p.strip() for p in self.valor_bruto()]


class CampoAnexos(CampoTela):
    """Botões para escolher arquivos ou colar um print; a lista mostra cada arquivo com X para tirar."""

    def montar(self, valor):
        self.arquivos = list(valor or [])
        botoes = customtkinter.CTkFrame(self.corpo, fg_color="transparent")
        botoes.grid(row=0, column=0, sticky="w")
        tema.botao(botoes, "Escolher arquivos", self.escolher, tipo="secundario", width=160).pack(side="left")
        tema.botao(botoes, "Colar print", self.colar, tipo="secundario", width=120).pack(side="left", padx=8)
        self.lista = customtkinter.CTkFrame(self.corpo, fg_color="transparent")
        self.lista.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.lista.grid_columnconfigure(0, weight=1)
        self.desenhar()

    def desenhar(self):
        for w in self.lista.winfo_children():
            w.destroy()
        if not self.arquivos:
            tema.rotulo(self.lista, "Nenhum arquivo (opcional). Ctrl+V cola um print copiado.", 9).grid(
                row=0, column=0, sticky="w")
        for i, caminho in enumerate(self.arquivos):
            linha = customtkinter.CTkFrame(self.lista, fg_color=tema.COR["campo"], corner_radius=4)
            linha.grid(row=i, column=0, sticky="ew", pady=2)
            linha.grid_columnconfigure(0, weight=1)
            tema.rotulo(linha, os.path.basename(caminho), 10, "texto").grid(row=0, column=0, sticky="w", padx=10)
            customtkinter.CTkButton(linha, text="×", width=28, height=28, fg_color="transparent",
                                    hover_color=tema.COR["selecao"], text_color=tema.COR["texto_2"],
                                    font=tema.fonte(12), command=lambda n=i: self.remover(n)).grid(row=0, column=1)

    def escolher(self):
        for caminho in filedialog.askopenfilenames(title="Escolher prints ou vídeos", filetypes=EXTENSOES):
            if caminho not in self.arquivos:
                self.arquivos.append(caminho)
        self.desenhar()
        self.guardar()

    def colar(self, _e=None):
        """Grava a imagem da área de transferência (print) num arquivo temporário e a anexa."""
        try:
            from PIL import ImageGrab
            imagem = ImageGrab.grabclipboard()
        except Exception as e:
            logging.warning("Área de transferência sem imagem legível: %s", e)
            imagem = None
        if imagem is None or isinstance(imagem, list):
            dialogos.mensagem("Colar print", "Não há imagem copiada. Tire o print (Win + Shift + S) e clique "
                                             "em Colar print de novo.")
            return
        pasta = tempfile.mkdtemp(prefix="chamados_print_")
        caminho = os.path.join(pasta, f"print-{datetime.now():%H%M%S}.png")
        imagem.save(caminho)
        self.arquivos.append(caminho)
        self.desenhar()
        self.guardar()

    def remover(self, n):
        self.arquivos.pop(n)
        self.desenhar()
        self.guardar()

    def valor(self):
        return list(self.arquivos)


class CampoComputador(CampoTela):
    """Bloco automático, só leitura."""

    def montar(self, valor):
        dados = valor or {}
        caixa = customtkinter.CTkFrame(self.corpo, fg_color=tema.COR["painel"], corner_radius=4)
        caixa.grid(row=0, column=0, sticky="ew")
        caixa.grid_columnconfigure(1, weight=1)
        tema.rotulo(caixa, "Preenchido automaticamente", 9).grid(row=0, column=0, columnspan=2, sticky="w",
                                                                 padx=12, pady=(8, 4))
        for i, (chave, texto) in enumerate(dados.items(), 1):
            tema.rotulo(caixa, chave, 10).grid(row=i, column=0, sticky="nw", padx=(12, 10), pady=1)
            tema.rotulo(caixa, texto, 10, "texto", wraplength=230).grid(row=i, column=1, sticky="w", pady=1)
        tema.rotulo(caixa, "", 4).grid(row=len(dados) + 1, column=0, pady=(0, 4))

    def valor(self):
        return self.tela.respostas.get(self.campo.id) or {}


CLASSES = {"texto": CampoTexto, "texto_longo": CampoTextoLongo, "lista": CampoLista, "pessoa": CampoPessoa,
           "escolha": CampoEscolha, "etiquetas": CampoEtiquetas, "opcoes_detalhadas": CampoOpcoesDetalhadas,
           "multipla": CampoMultipla, "data": CampoData, "passos": CampoPassos, "anexos": CampoAnexos,
           "computador": CampoComputador}


# ---------------------------------------------------------------------------
# Tela
# ---------------------------------------------------------------------------
class TelaFormulario(customtkinter.CTkFrame):
    def __init__(self, master, app, formulario, ao_voltar):
        super().__init__(master, fg_color=tema.COR["fundo"], corner_radius=0)
        self.app, self.formulario, self.ao_voltar = app, formulario, ao_voltar
        self.dependencias = {campo for c in formulario.campos() for campo in (c.mostrar_se or {})}
        self.titulos = []
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        Trilha(self, formulario.nome, self.sair).grid(row=0, column=0, sticky="w", padx=32, pady=(10, 0))
        self.etapas = Etapas(self, [e.titulo for e in formulario.etapas] + ["Resumo"])
        self.etapas.grid(row=1, column=0, sticky="ew", padx=32, pady=(4, 0))
        self.instrucao = tema.rotulo(self, "", 10)
        self.instrucao.grid(row=2, column=0, sticky="w", padx=32, pady=(4, 0))
        self.corpo = customtkinter.CTkFrame(self, fg_color="transparent")
        self.corpo.grid(row=3, column=0, sticky="nsew", padx=32, pady=(4, 0))

        rodape = customtkinter.CTkFrame(self, fg_color="transparent")
        rodape.grid(row=4, column=0, sticky="ew", padx=32, pady=(8, 14))
        self.b_voltar = tema.botao(rodape, "Cancelar", self.voltar, tipo="secundario", width=120)
        self.b_voltar.pack(side="left")
        self.aviso = tema.rotulo(rodape, "", 9)
        self.aviso.pack(side="left", padx=14)
        self.b_avancar = tema.botao(rodape, "Avançar  ›", self.avancar, width=190)
        self.b_avancar.pack(side="right")
        self.reiniciar()
        self.app.bind_all("<Control-v>", self._colar, add="+")  # o CTkFrame não aceita bind_all

    # --- estado ---
    def reiniciar(self):
        """Formulário em branco, com o solicitante e o computador já preenchidos."""
        self.respostas = {}
        nome = self.app.tela_novo.solicitante.get() if hasattr(self.app, "tela_novo") else ""
        for c in self.formulario.campos():
            if c.tipo == "pessoa" and nome in self.app.nomes:
                self.respostas[c.id] = nome
            if c.tipo == "computador":
                self.respostas[c.id] = informacoes_computador(self.app.verificacao)
        self.etapa = 0
        self.erros = {}
        self.redesenhar_etapa()

    def sair(self):
        """Volta para a escolha. Se já tem algo preenchido, confirma antes de descartar."""
        preenchido = any(not formularios.vazio(v) for k, v in self.respostas.items()
                         if (c := self.formulario.campo(k)) and c.tipo not in ("computador", "pessoa"))
        if self.etapa != "ok" and preenchido and not dialogos.perguntar(
                "Sair do formulário", "O que foi preenchido será descartado. Sair mesmo assim?", sim="Sair"):
            return
        self.reiniciar()
        self.ao_voltar()

    # --- desenho ---
    def _limpar_corpo(self):
        for w in self.corpo.winfo_children():
            w.destroy()
        self.titulos = []
        for i in range(6):
            self.corpo.grid_columnconfigure(i, weight=0, uniform="")

    def redesenhar_etapa(self):
        if self.etapa == "resumo":
            return self.mostrar_resumo()
        if self.etapa == "ok":
            return
        etapa = self.formulario.etapas[self.etapa]
        self._limpar_corpo()
        self.etapas.mostrar(self.etapa)
        self.instrucao.configure(text=etapa.instrucao)
        self.campos_tela = {}
        for col, grupo in enumerate(etapa.grupos):
            self.corpo.grid_columnconfigure(col, weight=1, uniform="grupos")
            coluna = customtkinter.CTkFrame(self.corpo, fg_color="transparent")
            coluna.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 14, 14 if col < len(etapa.grupos) - 1 else 0))
            coluna.grid_columnconfigure(0, weight=1)
            titulo = tema.TituloSecao(coluna, grupo.titulo)
            titulo.grid(row=0, column=0, sticky="w", pady=(2, 0))
            self.titulos.append(titulo)
            linha = 1
            for campo in grupo.campos:
                if not formularios.visivel(campo, self.respostas):
                    continue
                w = CLASSES[campo.tipo](coluna, campo, self)
                w.grid(row=linha, column=0, sticky="nsew")
                if campo.tipo == "texto_longo":
                    coluna.grid_rowconfigure(linha, weight=1)
                w.mostrar_erro(self.erros.get(campo.id, ""))
                self.campos_tela[campo.id] = w
                linha += 1
        self.corpo.grid_rowconfigure(0, weight=1)
        self._mostrar_botoes()
        self.b_voltar.configure(text="Cancelar" if self.etapa == 0 else "‹  Voltar")
        ultima = self.etapa == len(self.formulario.etapas) - 1
        self.b_avancar.configure(text="Revisar chamado  ›" if ultima else "Avançar  ›")
        self.aviso.configure(text="")

    def _mostrar_botoes(self):
        """Repõe Voltar e Avançar (a confirmação os esconde)."""
        if not self.b_voltar.winfo_manager():
            self.b_voltar.pack(side="left", before=self.aviso)
            self.b_avancar.pack(side="right")

    def mostrar_resumo(self):
        self._limpar_corpo()
        self.etapas.mostrar(len(self.formulario.etapas))
        self.instrucao.configure(text="Confira antes de enviar. É assim que o TI vai receber o seu chamado.")
        partes = formularios.resumo(self.formulario, self.respostas)
        for col, (titulo, linhas) in enumerate(partes):
            self.corpo.grid_columnconfigure(col, weight=1, uniform="resumo")
            bloco = customtkinter.CTkFrame(self.corpo, fg_color="transparent", border_width=1, corner_radius=4,
                                           border_color=tema.COR["campo_borda"])
            bloco.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0), pady=(4, 0))
            bloco.grid_columnconfigure(1, weight=1)
            topo = customtkinter.CTkFrame(bloco, fg_color="transparent")
            topo.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 6))
            tema.rotulo(topo, f"{col + 1}  {titulo}", 12, "texto", "bold").pack(side="left")
            customtkinter.CTkButton(topo, text="Editar", width=10, height=24, fg_color="transparent",
                                    hover_color=tema.COR["secundario_hover"], text_color=tema.COR["texto"],
                                    font=tema.fonte(10, "bold"), command=lambda n=col: self.ir_para(n)).pack(side="right")
            for i, (nome, texto) in enumerate(linhas, 1):
                tema.rotulo(bloco, nome, 9).grid(row=i, column=0, sticky="nw", padx=(12, 8), pady=1)
                tema.rotulo(bloco, texto, 10, "texto", wraplength=230).grid(row=i, column=1, sticky="w",
                                                                           padx=(0, 10), pady=1)
        self.corpo.grid_rowconfigure(0, weight=1)
        self.b_voltar.configure(text="‹  Voltar")
        self.b_avancar.configure(text="Enviar chamado")
        self.aviso.configure(text=self.formulario.aviso_envio)

    def mostrar_confirmacao(self, protocolo):
        self.etapa = "ok"
        self._limpar_corpo()
        self.instrucao.configure(text="")
        self.corpo.grid_columnconfigure(0, weight=1)
        caixa = customtkinter.CTkFrame(self.corpo, fg_color="transparent", border_width=1, corner_radius=4,
                                       border_color=tema.COR["borda"])
        caixa.grid(row=0, column=0, pady=40)
        tema.rotulo(caixa, "Chamado registrado", 14, "texto", "bold").pack(pady=(24, 0), padx=60)
        tema.rotulo(caixa, protocolo, 34, "texto", "bold").pack(pady=4)
        tema.rotulo(caixa, self.formulario.texto_confirmacao, 10, wraplength=420).pack(padx=40)
        botoes = customtkinter.CTkFrame(caixa, fg_color="transparent")
        botoes.pack(pady=(16, 24))
        tema.botao(botoes, "Ver chamado", lambda: self.ver_chamado(protocolo), tipo="secundario",
                   width=140).pack(side="left", padx=6)
        tema.botao(botoes, "Abrir outro", self.sair, width=140).pack(side="left", padx=6)
        self.b_voltar.pack_forget()
        self.b_avancar.pack_forget()
        self.aviso.configure(text="")

    def ver_chamado(self, protocolo):
        self.sair()
        self.app.mostrar_tela("Chamados")
        if self.app.tela_chamados.tabela.exists(protocolo):
            self.app.tela_chamados.tabela.selection_set(protocolo)
            self.app.tela_chamados.tabela.see(protocolo)

    # --- navegação ---
    def ir_para(self, n):
        self.etapa, self.erros = n, {}
        self.redesenhar_etapa()

    def voltar(self):
        if self.etapa == "resumo":
            return self.ir_para(len(self.formulario.etapas) - 1)
        if self.etapa == 0:
            return self.sair()
        self.ir_para(self.etapa - 1)

    def avancar(self):
        if self.etapa == "resumo":
            return self.enviar()
        self.erros = formularios.validar_etapa(self.formulario, self.etapa, self.respostas)
        if self.erros:
            for id_campo, w in self.campos_tela.items():
                w.mostrar_erro(self.erros.get(id_campo, ""))
            self.aviso.configure(text=f"Confira os campos marcados ({len(self.erros)}).", text_color=tema.COR["perigo"])
            return
        self.aviso.configure(text_color=tema.COR["texto_2"])
        if self.etapa == len(self.formulario.etapas) - 1:
            self.etapa = "resumo"
            self.mostrar_resumo()
        else:
            self.ir_para(self.etapa + 1)

    def enviar(self):
        erros = formularios.validar(self.formulario, self.respostas)
        if erros:
            primeira = next(i for i, e in enumerate(self.formulario.etapas)
                            if any(c.id in erros for g in e.grupos for c in g.campos))
            self.ir_para(primeira)
            return self.avancar()
        self.b_avancar.configure(state="disabled")
        try:
            protocolo, falhas = registrar_formulario(self.formulario, dict(self.respostas), URGENCIA_PADRAO)
        except ErroIntegracao as e:
            logging.error("Formulário %s: %s", self.formulario.id, e)
            dialogos.mensagem("Registrar chamado", str(e))
            return
        finally:
            self.b_avancar.configure(state="normal")
        if falhas:
            dialogos.mensagem("Anexos", f"O chamado {protocolo} foi registrado, mas estes arquivos não puderam ser "
                                        f"copiados para a rede: {', '.join(falhas)}.\n\nMande-os ao TI por outro meio.")
        self.app.avisar(f"Chamado {protocolo} registrado. " + self._encaminhar(protocolo))
        self.app.tela_chamados.recarregar()
        self.mostrar_confirmacao(protocolo)

    def _encaminhar(self, protocolo):
        """
        Com responsável padrão para a categoria do formulário (ex.: TI), o chamado já sai com ele e
        a tarefa é criada no FlowUp, como no chamado regular. Sem padrão, fica para a triagem.
        """
        responsavel = responsavel_padrao(self.formulario.categoria)
        if responsavel not in self.app.nomes_map:
            return "Aguardando triagem."
        solicitante = self.respostas.get("solicitante") or ""
        status = self.app.status_nomes[0] if self.app.status_nomes else ""
        atualizar_chamado_db(protocolo, solicitante, responsavel, datetime.now().strftime("%Y-%m-%d"), status, "",
                             usuario_atual())
        try:
            return f"Responsável: {responsavel}. " + sincronizar_tarefa(protocolo, self.app.nomes_map)
        except ErroIntegracao as e:
            logging.error("Integração (%s): %s", protocolo, e)
            return (f"Responsável: {responsavel}. Tarefa pendente no FlowUp: abra o chamado em Chamados e salve "
                    "de novo para tentar outra vez.")

    def _colar(self, evento):
        """Ctrl+V na etapa dos anexos cola o print copiado."""
        if not self.winfo_ismapped() or isinstance(evento.widget, (tk.Entry, tk.Text)):
            return None
        anexos = next((w for w in getattr(self, "campos_tela", {}).values() if isinstance(w, CampoAnexos)), None)
        if anexos:
            anexos.colar()
            return "break"
        return None
