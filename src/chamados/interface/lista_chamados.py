"""Aba "Chamados": lista com filtros e painel de detalhes (relato, triagem, excluir e exportar)."""

import csv
import logging
import os
from datetime import date, datetime
from tkinter import filedialog, ttk

import customtkinter

from chamados import formularios
from chamados.categorias import FERRAMENTAS
from chamados.config import carregar_config_flowup, resolver_caminho_dados, usuario_atual
from chamados.database import atualizar_chamado_db, buscar_chamado_por_protocolo, buscar_todos_os_chamados
from chamados.servico import ErroIntegracao, excluir_chamado, sincronizar_tarefa
from chamados.interface import dialogos, tema
from chamados.interface.comum import chave_ordenacao, data_brasil, seletor_data


class TelaChamados(customtkinter.CTkFrame):
    COLUNAS = (("protocolo", "Protocolo", 90), ("tema", "Tema", 220), ("nome_solicitante", "Solicitante", 150),
               ("responsavel", "Responsável", 150), ("status", "Status", 120), ("data_hora", "Abertura", 150))

    def __init__(self, master, app):
        super().__init__(master, fg_color=tema.COR["fundo"], corner_radius=0)
        self.app = app
        self.atual = None
        self.dados = []
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        # --- Filtros ---
        # Em grade: com zoom alto ou janela estreita os filtros encolhem e o Exportar CSV continua visível
        filtros = customtkinter.CTkFrame(self, fg_color=tema.COR["painel"], corner_radius=0)
        filtros.grid(row=0, column=0, columnspan=2, sticky="ew")
        filtros.grid_columnconfigure((0, 1, 2, 3), weight=1)
        filtros.grid_columnconfigure(5, weight=3)
        self.busca = tema.campo(filtros, placeholder_text="Protocolo ou tema", width=170)
        self.busca.grid(row=0, column=0, sticky="ew", padx=(32, 8), pady=12)
        self.busca.bind("<Return>", lambda e: self.recarregar())
        self.f_status = tema.lista(filtros, ["Todos os status"] + app.status_nomes, width=160, state="readonly")
        self.f_status.set("Todos os status")
        self.f_status.grid(row=0, column=1, sticky="ew", padx=8)
        self.f_software = tema.lista(filtros, ["Todas as categorias"] + list(FERRAMENTAS), width=160, state="readonly")
        self.f_software.set("Todas as categorias")
        self.f_software.grid(row=0, column=2, sticky="ew", padx=8)
        self.f_pessoa = tema.lista(filtros, ["Todas as pessoas"], width=160, state="readonly")
        self.f_pessoa.set("Todas as pessoas")
        self.f_pessoa.grid(row=0, column=3, sticky="ew", padx=8)
        tema.botao(filtros, "Filtrar", self.recarregar, width=90).grid(row=0, column=4, padx=8)
        tema.botao(filtros, "Exportar CSV", self.exportar, tipo="secundario", width=130).grid(row=0, column=6,
                                                                                            padx=(8, 32))

        # --- Lista ---
        caixa = customtkinter.CTkFrame(self, fg_color="transparent", width=600)
        caixa.grid(row=1, column=0, sticky="nsew", padx=(32, 12), pady=16)
        caixa.grid_propagate(False)  # a largura vem da janela, não da soma das colunas da tabela
        caixa.grid_rowconfigure(0, weight=1)
        caixa.grid_columnconfigure(0, weight=1)
        self.tabela = ttk.Treeview(caixa, columns=[c[0] for c in self.COLUNAS], show="headings",
                                   style="Cadari.Treeview", selectmode="browse")
        for chave, titulo, largura in self.COLUNAS:
            self.tabela.heading(chave, text=titulo, anchor="w")
            self.tabela.column(chave, width=largura, anchor="w", stretch=True)
        rolagem = ttk.Scrollbar(caixa, orient="vertical", command=self.tabela.yview,
                                style="Cadari.Vertical.TScrollbar")
        self.tabela.configure(yscrollcommand=rolagem.set)
        self.tabela.grid(row=0, column=0, sticky="nsew")
        rolagem.grid(row=0, column=1, sticky="ns")
        self.tabela.bind("<<TreeviewSelect>>", self._selecionar)
        self.tabela.bind("<Configure>", lambda e: self._colunas_visiveis(e.width))
        self.contagem = tema.rotulo(caixa, "", 9)
        self.contagem.grid(row=1, column=0, sticky="w", pady=(6, 0))

        # --- Detalhes ---
        self.detalhe = customtkinter.CTkScrollableFrame(self, fg_color=tema.COR["painel"], corner_radius=0)
        self.detalhe.grid(row=1, column=1, sticky="nsew", padx=(12, 32), pady=16)
        self.detalhe.grid_columnconfigure(0, weight=1)
        self._montar_detalhe()

    def _montar_detalhe(self):
        """
        Painel de detalhes agrupado: o chamado (título, resumo, descrição e imagem) em cima e a
        triagem embaixo, com Designado por e Responsável na mesma linha e Data, Status e Urgência
        em outra. Na janela maximizada tudo aparece sem rolar.
        """
        d = self.detalhe
        d.grid_columnconfigure(0, weight=1)
        self.titulo = tema.TituloSecao(d, "Selecione um chamado", fundo="painel")
        self.titulo.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))
        self.resumo = tema.rotulo(d, "Escolha um chamado na lista para ver os detalhes.", 10, "texto",
                                  wraplength=460)
        self.resumo.grid(row=1, column=0, sticky="ew", padx=16)
        self.texto_desc = tema.caixa_texto(d, 80)
        self.texto_desc.grid(row=2, column=0, sticky="ew", padx=16, pady=(6, 0))
        # Chamado aberto por formulário: respostas organizadas no lugar do texto corrido
        self.relato = customtkinter.CTkFrame(d, fg_color=tema.COR["fundo"], corner_radius=4, border_width=1,
                                             border_color=tema.COR["campo_borda"])
        self.relato.grid(row=2, column=0, sticky="ew", padx=16, pady=(6, 0))
        self.relato.grid_columnconfigure(1, weight=1)
        self.relato.grid_remove()
        self.imagem = customtkinter.CTkLabel(d, text="", cursor="hand2")
        self.imagem.grid(row=3, column=0, sticky="w", padx=16, pady=(6, 0))
        self.imagem.bind("<Button-1>", lambda e: self._abrir_imagem())
        self.imagem.grid_remove()

        # Quem: designado por e responsável lado a lado
        quem = self._linha(d, 4, 2)
        self.designado = self._lista(quem, 0, "Designado por")
        self.responsavel = self._lista(quem, 1, "Responsável")

        # Quando e como: data de entrega, status e urgência lado a lado
        quando = self._linha(d, 5, 3)
        quando.grid_columnconfigure(0, weight=0)
        tema.rotulo(quando, "Data de entrega").grid(row=0, column=0, sticky="w", pady=(8, 2))
        self.entrega = seletor_data(quando)
        self.entrega.grid(row=1, column=0, sticky="w")
        self.status = self._lista(quando, 1, "Status", self.app.status_nomes)
        self.urgencia = self._lista(quando, 2, "Urgência", list(carregar_config_flowup()["prioridades"]))

        tema.rotulo(d, "Observações da triagem").grid(row=6, column=0, sticky="w", padx=16, pady=(8, 2))
        self.obs = tema.caixa_texto(d, 64)
        self.obs.grid(row=7, column=0, sticky="ew", padx=16)
        self.info_flowup = tema.rotulo(d, "", 9)
        self.info_flowup.grid(row=8, column=0, sticky="w", padx=16, pady=(6, 0))

        acoes = customtkinter.CTkFrame(d, fg_color="transparent")
        acoes.grid(row=9, column=0, sticky="ew", padx=16, pady=(10, 14))
        self.b_salvar = tema.botao(acoes, "Salvar", self.salvar, width=110)
        self.b_salvar.pack(side="left")
        self.b_excluir = tema.botao(acoes, "Excluir", self.excluir, tipo="perigo", width=100)
        self.b_excluir.pack(side="right")
        self._habilitar(False)

    @staticmethod
    def _linha(pai, linha, colunas):
        """Linha do painel com colunas de mesma largura, para campos que andam juntos."""
        quadro = customtkinter.CTkFrame(pai, fg_color="transparent")
        quadro.grid(row=linha, column=0, sticky="ew", padx=16)
        quadro.grid_columnconfigure(tuple(range(colunas)), weight=1, uniform=f"linha{linha}")
        return quadro

    @staticmethod
    def _lista(pai, coluna, texto, valores=None):
        """Lista com rótulo em cima, na coluna indicada da linha."""
        espaco = (12, 0) if coluna else (0, 0)
        tema.rotulo(pai, texto).grid(row=0, column=coluna, sticky="w", padx=espaco, pady=(8, 2))
        w = tema.lista(pai, valores or [], state="readonly")
        w.grid(row=1, column=coluna, sticky="ew", padx=espaco)
        return w

    # --- dados ---
    def atualizar_nomes(self, nomes):
        self.f_pessoa.configure(values=["Todas as pessoas"] + nomes)
        self.designado.configure(values=nomes)
        self.responsavel.configure(values=nomes)

    def _filtrados(self):
        status = self.f_status.get()
        software = self.f_software.get()
        pessoa = self.f_pessoa.get()
        busca = chave_ordenacao(self.busca.get().strip())
        linhas = buscar_todos_os_chamados(filtro_status=None if status.startswith("Todos") else status,
                                          filtro_software=None if software.startswith("Tod") else software)
        resultado = []
        for c in linhas:
            if not pessoa.startswith("Todas") and pessoa not in (c["nome_solicitante"], c["responsavel"]):
                continue
            if busca and busca not in chave_ordenacao(f"{c['protocolo']} {c['tema']}"):
                continue
            resultado.append(c)
        return resultado

    # Com pouco espaço (zoom alto ou janela estreita) as colunas menos importantes saem, nesta ordem
    PRIORIDADE = ("protocolo", "tema", "status", "responsavel", "data_hora", "nome_solicitante")

    def _colunas_visiveis(self, largura):
        """Mostra só as colunas que cabem inteiras, em vez de cortar os títulos."""
        espaco = largura / tema.fator()
        larguras = {c: w for c, _, w in self.COLUNAS}
        cabem, total = set(), 0
        for chave in self.PRIORIDADE:
            total += larguras[chave]
            if total > espaco and len(cabem) >= 2:
                break
            cabem.add(chave)
        mostrar = [c for c, _, _ in self.COLUNAS if c in cabem]
        if mostrar != getattr(self, "_mostrando", None):
            self._mostrando = mostrar
            self.tabela.configure(displaycolumns=mostrar)

    def ajustar_escala(self):
        """
        Larguras que o CustomTkinter não aumenta com o zoom: colunas da tabela e largura mínima do
        painel de detalhes. Sem isso, com zoom alto os títulos das colunas se sobrepõem e Status e
        Urgência ficam espremidos.
        """
        f = tema.fator()
        for chave, _, largura in self.COLUNAS:
            self.tabela.column(chave, width=round(largura * f), minwidth=round(50 * f))
        self.grid_columnconfigure(1, minsize=round(420 * f))

    def recarregar(self, manter=None):
        self.ajustar_escala()
        manter = manter or (self.atual or {}).get("protocolo")
        self.dados = self._filtrados()
        self.tabela.delete(*self.tabela.get_children())
        for c in self.dados:
            valores = [c.get(k) or "" for k, _, _ in self.COLUNAS]
            valores[-1] = data_brasil(c.get("data_hora"))
            self.tabela.insert("", "end", iid=c["protocolo"], values=valores,
                               tags=("final",) if c.get("status") == self.app.status_final else ())
        self.tabela.tag_configure("final", foreground=tema.cor("texto_2"))
        self.contagem.configure(text=f"{len(self.dados)} chamado(s)")
        if manter and self.tabela.exists(manter):
            self.tabela.selection_set(manter)
            self.tabela.see(manter)
        else:
            self._limpar_detalhe()

    def _selecionar(self, _evento=None):
        selecao = self.tabela.selection()
        if selecao:
            self.mostrar(selecao[0])

    def mostrar(self, protocolo):
        c = buscar_chamado_por_protocolo(protocolo)
        if not c:
            return
        self.atual = c
        self._habilitar(True)  # campos desabilitados não aceitam valor novo
        self.titulo.texto = f"Chamado {protocolo}"
        self.titulo.desenhar()
        self.resumo.configure(text=f"{c['tema']}\n{c['software']} | {c['ferramenta']}\nAberto por "
                                   f"{c['nome_solicitante']} em {data_brasil(c['data_hora'])}")
        self.texto_desc.configure(state="normal")
        self.texto_desc.delete("1.0", "end")
        self.texto_desc.insert("1.0", c.get("descricao") or "(sem descrição)")
        self.texto_desc.configure(state="disabled")
        self._mostrar_relato(c.get("respostas"))
        self.designado.set(c.get("designado_por") or c["nome_solicitante"])
        self.responsavel.set(c.get("responsavel") or "Selecione")
        try:
            self.entrega.set_date(datetime.strptime(c["data_entrega"], "%Y-%m-%d").date()
                                  if c.get("data_entrega") else date.today())
        except ValueError:
            self.entrega.set_date(date.today())
        self.status.set(c.get("status") or self.app.status_nomes[0])
        self.urgencia.set(c.get("urgencia") or "")
        self.obs.delete("1.0", "end")
        self.obs.insert("1.0", c.get("observacoes") or "")
        tarefa = c.get("flowup_task_id")
        self.info_flowup.configure(text=f"Tarefa no FlowUp: {tarefa}" if tarefa else
                                   "Sem tarefa no FlowUp. Escolha o responsável e salve para criar.")
        self._mostrar_imagem(c.get("caminho_imagem"))
        self.b_excluir.configure(state="normal")

    def _mostrar_relato(self, texto_respostas):
        """Mostra as respostas do formulário por etapa; chamados regulares ficam com a descrição."""
        for w in self.relato.winfo_children():
            w.destroy()
        formulario, respostas = formularios.desserializar(texto_respostas)
        if not formulario:
            self.relato.grid_remove()
            self.texto_desc.grid()
            return
        self.texto_desc.grid_remove()
        self.relato.grid()
        linha = 0
        tema.rotulo(self.relato, formulario.nome.upper(), 9, "texto_2", "bold").grid(
            row=linha, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 2))
        for titulo, itens in formularios.resumo(formulario, respostas):
            if not itens:
                continue
            linha += 1
            tema.rotulo(self.relato, titulo, 10, "texto", "bold", height=20).grid(row=linha, column=0, columnspan=2,
                                                                                 sticky="w", padx=12, pady=(6, 0))
            for nome, texto in itens:
                linha += 1
                tema.rotulo(self.relato, nome, 9, height=18).grid(row=linha, column=0, sticky="nw", padx=(12, 8),
                                                                  pady=1)
                tema.rotulo(self.relato, texto, 10, "texto", wraplength=250, height=18).grid(
                    row=linha, column=1, sticky="w", padx=(0, 12), pady=1)
        anexos = [a for campo in formulario.campos() if campo.tipo == "anexos" for a in respostas.get(campo.id) or []]
        if anexos:
            linha += 1
            botoes = customtkinter.CTkFrame(self.relato, fg_color="transparent")
            botoes.grid(row=linha, column=0, columnspan=2, sticky="w", padx=8, pady=(4, 0))
            for anexo in anexos:
                customtkinter.CTkButton(botoes, text=os.path.basename(anexo), height=24, width=10, corner_radius=3,
                                        fg_color=tema.COR["painel"], hover_color=tema.COR["selecao"],
                                        text_color=tema.COR["texto"], font=tema.fonte(9),
                                        command=lambda a=anexo: self._abrir_arquivo(resolver_caminho_dados(a))
                                        ).pack(side="left", padx=4)
        tema.rotulo(self.relato, "", 2).grid(row=linha + 1, column=0, pady=(0, 4))

    @staticmethod
    def _abrir_arquivo(caminho):
        if caminho and os.path.isfile(caminho) and hasattr(os, "startfile"):
            os.startfile(caminho)

    def _mostrar_imagem(self, caminho):
        self.caminho_imagem = resolver_caminho_dados(caminho)
        if self.caminho_imagem and os.path.isfile(self.caminho_imagem):
            try:
                from PIL import Image
                im = Image.open(self.caminho_imagem)
                im.thumbnail((420, 120))
                self.imagem.configure(image=customtkinter.CTkImage(im, size=im.size), text="")
                self.imagem.grid()
                return
            except Exception as e:
                logging.error("Erro ao abrir imagem: %s", e)
        self.imagem.configure(image=None, text="")
        self.imagem.grid_remove()  # sem imagem, a linha não ocupa espaço

    def _abrir_imagem(self):
        if getattr(self, "caminho_imagem", None) and os.path.isfile(self.caminho_imagem) and hasattr(os, "startfile"):
            os.startfile(self.caminho_imagem)

    def _limpar_detalhe(self):
        self.atual = None
        self._habilitar(True)
        self.titulo.texto = "SELECIONE UM CHAMADO"
        self.titulo.desenhar()
        self.resumo.configure(text="Escolha um chamado na lista para ver os detalhes.")
        self.texto_desc.configure(state="normal")
        self.texto_desc.delete("1.0", "end")
        self.texto_desc.configure(state="disabled")
        self._mostrar_relato(None)
        self.obs.delete("1.0", "end")
        self.info_flowup.configure(text="")
        self.imagem.configure(image=None, text="")
        self.imagem.grid_remove()
        self._habilitar(False)
        self.b_excluir.configure(state="disabled")

    def _habilitar(self, ativo):
        estado = "normal" if ativo else "disabled"
        for w in (self.designado, self.responsavel, self.status, self.urgencia):
            w.configure(state="readonly" if ativo else "disabled")
        self.b_salvar.configure(state=estado)
        self.entrega.configure(state=estado)
        self.obs.configure(state=estado)

    # --- ações ---
    def salvar(self):
        if not self.atual:
            return
        protocolo = self.atual["protocolo"]
        responsavel = self.responsavel.get()
        if responsavel not in self.app.nomes_map:
            dialogos.mensagem("Responsável", "Escolha o responsável na lista. A tarefa do FlowUp precisa de um.")
            return
        ok = atualizar_chamado_db(protocolo, self.designado.get(), responsavel,
                                  self.entrega.get_date().strftime("%Y-%m-%d"), self.status.get(),
                                  self.obs.get("1.0", "end-1c").strip(), usuario_atual(),
                                  urgencia=self.urgencia.get() or None)
        if not ok:
            dialogos.mensagem("Erro no banco de dados", "Não foi possível salvar o chamado.")
            return
        self._sincronizar(protocolo, f"Chamado {protocolo} salvo.")

    def _sincronizar(self, protocolo, prefixo):
        try:
            self.app.avisar(f"{prefixo} {sincronizar_tarefa(protocolo, self.app.nomes_map)}")
        except ErroIntegracao as e:
            logging.error("Integração (%s): %s", protocolo, e)
            self.app.avisar(f"{prefixo} Tarefa do FlowUp pendente.")
            dialogos.mensagem("Erro de integração", f"{prefixo} Mas a integração com o FlowUp falhou:\n\n{e}\n\n"
                                                       "Depois de resolver, salve de novo para tentar outra vez.")
        self.recarregar(protocolo)

    def excluir(self):
        if not self.atual:
            return
        protocolo = self.atual["protocolo"]
        tarefa = self.atual.get("flowup_task_id")
        texto = f"Excluir definitivamente o chamado {protocolo} ({self.atual['tema']})?"
        if tarefa:
            texto += f"\n\nA tarefa {tarefa} também será excluída do FlowUp."
        if not dialogos.perguntar("Excluir chamado", texto + "\n\nEssa ação não pode ser desfeita.",
                                  sim="Excluir", perigo=True):
            return
        try:
            self.app.avisar(excluir_chamado(protocolo))
        except ErroIntegracao as e:
            dialogos.mensagem("Excluir chamado", str(e))
        self.atual = None
        self.recarregar()

    def exportar(self):
        if not self.dados:
            dialogos.mensagem("Exportar", "Não há chamados com os filtros atuais.")
            return
        caminho = filedialog.asksaveasfilename(defaultextension=".csv", title="Salvar relatório de chamados",
                                               filetypes=[("Arquivo CSV", "*.csv")])
        if not caminho:
            return
        try:
            with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                cab = list(self.dados[0].keys())
                w.writerow(cab)
                for c in self.dados:
                    w.writerow([c[k] for k in cab])
            self.app.avisar(f"{len(self.dados)} chamado(s) exportado(s).")
        except OSError as e:
            dialogos.mensagem("Exportar", f"Não foi possível salvar o arquivo:\n{e}")
