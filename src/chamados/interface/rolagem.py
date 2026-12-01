"""
Área com rolagem que só aparece quando precisa.

Com a janela grande ou o zoom normal, as telas ocupam o espaço todo e esticam como antes
(a Descrição cresce, a lista de chamados vai até o fim). Quando o zoom aumenta ou a janela
diminui e o conteúdo não cabe mais, aparece a barra de rolagem à direita e a rolagem do mouse
passa a mover a tela, em vez de os campos ficarem cortados embaixo.
"""

import tkinter as tk
from tkinter import ttk

import customtkinter

from chamados.interface import tema

# Widgets que já rolam sozinhos: a rolagem do mouse em cima deles fica com eles
_ROLAM_SOZINHOS = (ttk.Treeview, tk.Text, tk.Listbox, customtkinter.CTkScrollableFrame,
                   customtkinter.CTkTextbox, customtkinter.CTkComboBox)


class AreaRolavel(customtkinter.CTkFrame):
    """Moldura com `interior` (onde as telas são colocadas) e rolagem vertical automática."""

    def __init__(self, master, **kw):
        super().__init__(master, corner_radius=0, **kw)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, yscrollincrement=40)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.barra = customtkinter.CTkScrollbar(self, command=self.canvas.yview, width=14)
        self.canvas.configure(yscrollcommand=self.barra.set)
        self.interior = customtkinter.CTkFrame(self.canvas, fg_color=kw.get("fg_color", "transparent"),
                                               corner_radius=0)
        self._janela = self.canvas.create_window(0, 0, window=self.interior, anchor="nw")
        self._medida = None
        self.canvas.bind("<Configure>", lambda e: self.ajustar())
        self.interior.bind("<Configure>", lambda e: self.ajustar())
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(evento, self._rolar, add="+")
        self.colorir()
        self._vigiar()

    def colorir(self):
        """O canvas não é CustomTkinter: a cor de fundo é refeita ao trocar o tema."""
        self.canvas.configure(bg=tema.cor("fundo"))

    def ajustar(self):
        """Interior com a largura da área e a altura que for maior: a da área ou a do conteúdo."""
        largura, altura = self.canvas.winfo_width(), self.canvas.winfo_height()
        precisa = self.interior.winfo_reqheight()
        medida = (largura, altura, precisa)
        if largura <= 1:
            return
        if medida != self._medida:
            self._medida = medida
            self.canvas.itemconfigure(self._janela, width=largura, height=max(altura, precisa))
            self.canvas.configure(scrollregion=(0, 0, largura, max(altura, precisa)))
        if precisa > altura + 1:
            if not self.barra.winfo_manager():
                self.barra.grid(row=0, column=1, sticky="ns")
        elif self.barra.winfo_manager() or self.barra.winfo_ismapped():
            # Na troca de tela com zoom o Tk às vezes deixa a barra desenhada mesmo fora da grade;
            # recolocar e tirar de novo a apaga de vez.
            self.barra.grid(row=0, column=1, sticky="ns")
            self.barra.grid_remove()
            self.canvas.yview_moveto(0)

    def topo(self):
        """Volta ao início (ao trocar de tela)."""
        self.canvas.yview_moveto(0)
        self._medida = None
        self.after_idle(self.ajustar)

    def _vigiar(self):
        # A altura necessária muda sem aviso (etapa do formulário, campo que aparece, zoom);
        # conferir de tempos em tempos é barato, porque ajustar() só age quando algo mudou.
        if self.winfo_exists():
            self.ajustar()
            self.after(250, self._vigiar)

    def _rolar(self, evento):
        if evento.state & 0x4 or not self.barra.winfo_ismapped():  # Ctrl + rolagem é o zoom
            return None
        w = evento.widget
        if isinstance(w, str):
            try:
                w = self.nametowidget(w)
            except KeyError:
                return None
        dentro = False
        while w is not None:
            if isinstance(w, _ROLAM_SOZINHOS):
                return None
            if w is self:
                dentro = True
                break
            w = getattr(w, "master", None)
        if not dentro:
            return None
        if evento.num == 4 or evento.delta > 0:
            self.canvas.yview_scroll(-1, "units")
        else:
            self.canvas.yview_scroll(1, "units")
        return None
