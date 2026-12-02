"""Chamado regular (aba "Novo chamado"): abertura e encaminhamento na mesma tela, sem rolagem."""

import logging
import os
import shutil
from datetime import date
from tkinter import filedialog

import customtkinter

from chamados.categorias import FERRAMENTAS
from chamados.config import PASTA_ANEXOS, URGENCIA_PADRAO, carregar_config_flowup, usuario_atual
from chamados.database import atualizar_caminho_imagem_db, atualizar_chamado_db, registrar_chamado_db
from chamados.equipe import responsavel_padrao
from chamados.servico import ErroIntegracao, sincronizar_tarefa
from chamados.interface import dialogos, tema
from chamados.interface.comum import SEM_RESPONSAVEL, Trilha, seletor_data


class TelaNovoChamado(customtkinter.CTkFrame):
    """
    Abertura e encaminhamento lado a lado, sem rolagem: tudo cabe na janela mínima (1180 x 700).

    Colunas: Solicitação (quem pede e o quê) e Encaminhamento (para quem e quando).
    Campos curtos relacionados dividem a linha (Categoria e Assunto; Data, Status e Urgência)
    e a descrição ocupa a altura que sobra. As observações da triagem ficam só nos detalhes
    do chamado (aba Chamados).
    """

    def __init__(self, master, app):
        super().__init__(master, fg_color=tema.COR["fundo"], corner_radius=0)
        self.app = app
        self.caminho_anexo = None
        self.grid_columnconfigure((0, 1), weight=1, uniform="col")
        self.grid_rowconfigure(1, weight=1)
        # Volta para a escolha do tipo de chamado
        Trilha(self, "Chamado regular", lambda: app.abrir_novo("escolha")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=32, pady=(10, 0))

        # --- Solicitação ---
        esq = customtkinter.CTkFrame(self, fg_color="transparent")
        esq.grid(row=1, column=0, sticky="nsew", padx=(32, 16), pady=(8, 8))
        esq.grid_columnconfigure((0, 1), weight=1, uniform="esq")
        self.titulos = [tema.TituloSecao(esq, "Solicitação")]
        self.titulos[0].grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.solicitante = self._campo_lista(esq, 1, 0, "Solicitante", [], colunas=2)
        self.software = self._campo_lista(esq, 3, 0, "Categoria", list(FERRAMENTAS), self._trocar_software)
        self.ferramenta = self._campo_lista(esq, 3, 1, "Assunto", FERRAMENTAS["Revit"])
        tema.rotulo(esq, "Tema").grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 2))
        self.tema = tema.campo(esq, placeholder_text="Resumo do pedido em poucas palavras")
        self.tema.grid(row=6, column=0, columnspan=2, sticky="ew")
        tema.rotulo(esq, "Descrição").grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 2))
        self.descricao = tema.caixa_texto(esq, 90)
        self.descricao.grid(row=8, column=0, columnspan=2, sticky="nsew")
        esq.grid_rowconfigure(8, weight=1)
        linha_anexo = customtkinter.CTkFrame(esq, fg_color="transparent")
        linha_anexo.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        tema.botao(linha_anexo, "Anexar imagem", self._anexar, tipo="secundario", width=170).pack(side="left")
        self.rotulo_anexo = tema.rotulo(linha_anexo, "Nenhuma imagem (opcional)", 9)
        self.rotulo_anexo.pack(side="left", padx=12)

        # --- Encaminhamento ---
        dir_ = customtkinter.CTkFrame(self, fg_color="transparent")
        dir_.grid(row=1, column=1, sticky="nsew", padx=(16, 32), pady=(8, 8))
        dir_.grid_columnconfigure(0, weight=1)
        self.titulos.append(tema.TituloSecao(dir_, "Encaminhamento"))
        self.titulos[1].grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.responsavel = self._campo_lista(dir_, 1, 0, "Responsável", [SEM_RESPONSAVEL])
        # Data de entrega, status e urgência na mesma linha
        linha = customtkinter.CTkFrame(dir_, fg_color="transparent")
        linha.grid(row=3, column=0, sticky="ew")
        linha.grid_columnconfigure((1, 2), weight=1)
        tema.rotulo(linha, "Data de entrega").grid(row=0, column=0, sticky="w", pady=(8, 2))
        self.entrega = seletor_data(linha)
        self.entrega.grid(row=1, column=0, sticky="w")
        self.urgencias = list(carregar_config_flowup()["prioridades"])
        self.status = self._campo_na_linha(linha, 1, "Status inicial", app.status_nomes)
        self.urgencia = self._campo_na_linha(linha, 2, "Urgência", self.urgencias, URGENCIA_PADRAO)
        tema.rotulo(dir_, "Com um responsável escolhido, a tarefa é criada no FlowUp ao registrar, já com a "
                          "descrição do chamado. Sem responsável, o chamado fica aguardando triagem. Pedidos de TI e "
                          "de BIM já vêm com o responsável da equipe, que pode ser trocado.", 9,
                    wraplength=480).grid(row=4, column=0, sticky="w", pady=(10, 0))

        # --- Ações: logo abaixo do encaminhamento, a última coisa preenchida ---
        acoes = customtkinter.CTkFrame(dir_, fg_color="transparent")
        acoes.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        tema.botao(acoes, "Registrar chamado", self.registrar, width=220).pack(side="left")
        tema.botao(acoes, "Limpar", self.limpar, tipo="secundario", width=120).pack(side="left", padx=12)
        self.mensagem = tema.rotulo(acoes, "", 10)
        self.mensagem.pack(side="left", padx=8)

    def _campo_lista(self, pai, linha, coluna, texto, valores, comando=None, colunas=1):
        """Lista com rótulo em cima. Na segunda coluna, ganha um espaço à esquerda."""
        espaco = (12, 0) if coluna else (0, 0)
        tema.rotulo(pai, texto).grid(row=linha, column=coluna, columnspan=colunas, sticky="w", padx=espaco,
                                     pady=(8, 2))
        widget = tema.lista(pai, valores, command=comando, state="readonly")
        widget.grid(row=linha + 1, column=coluna, columnspan=colunas, sticky="ew", padx=espaco)
        if valores:
            widget.set(valores[0])
        return widget

    def _campo_na_linha(self, linha, coluna, texto, valores, inicial=None):
        """Lista com rótulo, para ficar ao lado de outros campos na mesma linha."""
        tema.rotulo(linha, texto).grid(row=0, column=coluna, sticky="w", padx=(16, 0), pady=(8, 2))
        widget = tema.lista(linha, valores, state="readonly")
        widget.grid(row=1, column=coluna, sticky="ew", padx=(16, 0))
        if valores:
            widget.set(inicial if inicial in valores else valores[0])
        return widget

    def atualizar_nomes(self, nomes):
        self.solicitante.configure(values=nomes)
        self.responsavel.configure(values=[SEM_RESPONSAVEL] + nomes)
        if self.solicitante.get() not in nomes:
            self.solicitante.set("Selecione seu nome")
        self.responsavel.set(SEM_RESPONSAVEL)
        self._responsavel_auto = SEM_RESPONSAVEL
        self._aplicar_responsavel_padrao()

    def _trocar_software(self, software):
        opcoes = FERRAMENTAS.get(software, ["Outros"])
        self.ferramenta.configure(values=opcoes)
        self.ferramenta.set(opcoes[0])
        self._aplicar_responsavel_padrao()

    def _aplicar_responsavel_padrao(self):
        """
        Preenche o Responsável com o padrão da equipe da categoria (TI ou BIM, pelo e-mail do
        config.json). Só troca o que o próprio programa preencheu: quem escolheu outra pessoa à mão
        continua com ela ao mudar a categoria.
        """
        atual = self.responsavel.get()
        if atual not in (SEM_RESPONSAVEL, getattr(self, "_responsavel_auto", SEM_RESPONSAVEL)):
            return
        padrao = responsavel_padrao(self.software.get())
        if padrao not in self.app.nomes_map:
            padrao = SEM_RESPONSAVEL
        self._responsavel_auto = padrao
        self.responsavel.set(padrao)

    def _anexar(self):
        caminho = filedialog.askopenfilename(title="Selecionar imagem",
                                             filetypes=[("Imagens", "*.png *.jpg *.jpeg *.gif *.bmp")])
        self.caminho_anexo = caminho or None
        self.rotulo_anexo.configure(text=os.path.basename(caminho) if caminho else "Nenhuma imagem (opcional)")

    def limpar(self):
        self.tema.delete(0, "end")
        self.descricao.delete("1.0", "end")
        self.responsavel.set(SEM_RESPONSAVEL)
        self._aplicar_responsavel_padrao()
        self.status.set(self.app.status_nomes[0])
        self.urgencia.set(URGENCIA_PADRAO if URGENCIA_PADRAO in self.urgencias else self.urgencias[0])
        self.entrega.set_date(date.today())
        self.caminho_anexo = None
        self.rotulo_anexo.configure(text="Nenhuma imagem (opcional)")

    def _copiar_anexo(self, protocolo):
        os.makedirs(PASTA_ANEXOS, exist_ok=True)
        nome = f"{protocolo}_{os.path.basename(self.caminho_anexo)}"
        shutil.copy(self.caminho_anexo, os.path.join(PASTA_ANEXOS, nome))
        return os.path.join("anexos", nome)

    def registrar(self):
        nome = self.solicitante.get()
        tema_txt = self.tema.get().strip()
        if nome not in self.app.nomes_map or not tema_txt:
            dialogos.mensagem("Campos obrigatórios", "Escolha o seu nome na lista e preencha o tema do chamado.")
            return
        responsavel = self.responsavel.get()
        responsavel = "" if responsavel == SEM_RESPONSAVEL else responsavel

        protocolo = registrar_chamado_db(nome, self.software.get(), self.ferramenta.get(), tema_txt,
                                         self.descricao.get("1.0", "end-1c").strip(), urgencia=self.urgencia.get())
        if not protocolo:
            dialogos.mensagem("Erro no banco de dados",
                                 "Não foi possível registrar o chamado. Confira o acesso à pasta da rede.")
            return

        if self.caminho_anexo:
            try:
                atualizar_caminho_imagem_db(protocolo, self._copiar_anexo(protocolo))
            except OSError as e:
                logging.error("Anexo do %s não copiado: %s", protocolo, e)
                dialogos.mensagem("Anexo", f"O chamado {protocolo} foi registrado, mas a imagem não pôde "
                                                f"ser copiada para a rede.\n\n{e}")

        texto = f"Chamado {protocolo} registrado."
        if responsavel:
            entrega = self.entrega.get_date().strftime("%Y-%m-%d")
            atualizar_chamado_db(protocolo, nome, responsavel, entrega, self.status.get(), "", usuario_atual())
            try:
                texto += " " + sincronizar_tarefa(protocolo, self.app.nomes_map)
            except ErroIntegracao as e:
                logging.error("Integração (%s): %s", protocolo, e)
                dialogos.mensagem("Erro de integração",
                                     f"O chamado {protocolo} foi registrado, mas a tarefa não foi criada no FlowUp:"
                                     f"\n\n{e}\n\nAbra o chamado em Chamados e salve de novo para tentar outra vez.")
                texto += " Tarefa pendente no FlowUp."
        self.mensagem.configure(text=texto)
        self.limpar()
        self.app.tela_chamados.recarregar()
