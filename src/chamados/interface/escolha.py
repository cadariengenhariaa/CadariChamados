"""
Tela de escolha do tipo de chamado (primeira tela da aba "Novo chamado").

Um cartão para o chamado regular e um para cada formulário do catálogo
(chamados.formularios). Formulário novo no catálogo vira cartão novo aqui, sem mudar esta tela.
"""

import tkinter as tk

import customtkinter

from chamados import formularios
from chamados.interface import tema

REGULAR = {
    "id": "regular",
    "nome": "Chamado regular",
    "descricao": "Pedidos e atividades para a equipe em Revit, Dynamo, AutoCAD, Office e outros programas. "
                 "É o formulário que já usamos.",
    "exemplos": ("Criar famílias", "Ajustar template", "Baixar disciplinas"),
    "icone": "pedido",
    "acao": "Abrir chamado",
}


class Icone(tk.Canvas):
    """Desenho simples do cartão: 'pedido' (folha com linhas) ou 'alerta' (triângulo com !)."""

    def __init__(self, pai, tipo):
        super().__init__(pai, width=44, height=44, highlightthickness=0, bd=0)
        self.tipo = tipo
        self.bind("<Configure>", lambda e: self.desenhar())

    def desenhar(self):
        self.delete("all")
        f = tema.fator()
        s = round(44 * f)
        self.configure(width=s, height=s, bg=tema.cor("selecao"))
        cor, w = tema.cor("texto"), max(1, round(1.6 * f))
        p = lambda *xy: [round(v * f) for v in xy]  # noqa: E731
        if self.tipo == "alerta":
            self.create_polygon(*p(22, 11, 33, 31, 11, 31), outline=cor, fill="", width=w, joinstyle="round")
            self.create_line(*p(22, 18, 22, 25), fill=cor, width=w)
            self.create_oval(*p(21, 27, 23, 29), fill=cor, outline=cor)
        else:
            self.create_rectangle(*p(14, 10, 30, 34), outline=cor, width=w)
            for y in (17, 22, 27):
                self.create_line(*p(18, y, 26, y), fill=cor, width=w)


class Cartao(customtkinter.CTkFrame):
    def __init__(self, pai, dados, ao_escolher):
        super().__init__(pai, fg_color=tema.COR["fundo"], border_width=1, border_color=tema.COR["borda"],
                         corner_radius=4, cursor="hand2")
        self.ao_escolher, self.id = ao_escolher, dados["id"]
        self.grid_columnconfigure(0, weight=1)
        self.icone = Icone(self, dados["icone"])
        self.icone.grid(row=0, column=0, sticky="w", padx=22, pady=(22, 0))
        tema.rotulo(self, dados["nome"], 16, "texto", "bold").grid(row=1, column=0, sticky="w", padx=22, pady=(12, 0))
        tema.rotulo(self, dados["descricao"], 10, wraplength=330).grid(row=2, column=0, sticky="w", padx=22,
                                                                       pady=(4, 0))
        exemplos = customtkinter.CTkFrame(self, fg_color="transparent")
        exemplos.grid(row=3, column=0, sticky="w", padx=22, pady=(10, 0))
        for texto in dados["exemplos"]:
            customtkinter.CTkLabel(exemplos, text=texto, fg_color=tema.COR["painel"], corner_radius=3, height=22,
                                   text_color=tema.COR["texto_2"], font=tema.fonte(9)).pack(side="left", padx=(0, 6))
        tema.rotulo(self, f"{dados['acao']}  ›", 11, "texto", "bold").grid(row=4, column=0, sticky="e", padx=22,
                                                                          pady=(12, 18))
        self._ligar(self)

    def _ligar(self, w):
        w.bind("<Button-1>", lambda e: self.ao_escolher(self.id), add="+")
        w.bind("<Enter>", lambda e: self.configure(border_color=tema.COR["texto"]), add="+")
        w.bind("<Leave>", lambda e: self.configure(border_color=tema.COR["borda"]), add="+")
        for filho in w.winfo_children():
            self._ligar(filho)


class TelaEscolha(customtkinter.CTkFrame):
    def __init__(self, master, app, ao_escolher):
        super().__init__(master, fg_color=tema.COR["fundo"], corner_radius=0)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 3), weight=1)
        tema.rotulo(self, "O que você precisa?", 24, "texto", "bold").grid(row=1, column=0)
        tema.rotulo(self, "Escolha o tipo de chamado. Cada um abre o formulário certo para ele.", 11).grid(
            row=2, column=0, pady=(4, 24), sticky="n")
        cartoes = customtkinter.CTkFrame(self, fg_color="transparent")
        cartoes.grid(row=3, column=0, sticky="n")
        opcoes = [REGULAR] + [{"id": f.id, "nome": f.nome, "descricao": f.descricao, "exemplos": f.exemplos,
                               "icone": f.icone, "acao": "Abrir formulário"} for f in formularios.lista()]
        self.icones = []
        for i, dados in enumerate(opcoes):
            cartao = Cartao(cartoes, dados, ao_escolher)
            cartao.grid(row=i // 3, column=i % 3, sticky="nsew", padx=10, pady=10)
            cartao.configure(width=380)
            self.icones.append(cartao.icone)

    def desenhar(self):
        for icone in self.icones:
            icone.desenhar()
