"""
Janela do Controle de Chamados: uma janela do Windows com o motor do Edge (WebView2)
mostrando as telas em HTML, CSS e JavaScript (pasta web/).

O desenho fica todo no HTML; as regras continuam no núcleo (servico, database,
formularios, equipe, verificacao). A classe Api é a ponte: cada método público vira
uma função em window.pywebview.api no JavaScript. O pywebview roda cada chamada numa
linha de execução própria, então a rede (FlowUp, pasta Z:) não trava a janela.

Por que pywebview: design/decisoes/0005-interface-pywebview.md
"""

import base64
import csv
import functools
import io
import logging
import os
import platform
import tempfile
import threading
import time
import traceback
import unicodedata
from datetime import date, datetime

import webview

from chamados import formularios, preferencias, verificacao
from chamados.categorias import FERRAMENTAS
from chamados.config import (EM_TESTES, FLOWUP_PADRAO, PASTA_ANEXOS, URGENCIA_PADRAO, VERSAO, carregar_config_flowup,
                             recurso, resolver_caminho_dados, usuario_atual)
from chamados.database import (atualizar_caminho_imagem_db, atualizar_chamado_db, buscar_chamado_por_protocolo,
                               buscar_todos_os_chamados, criar_tabela, registrar_chamado_db)
from chamados.equipe import carregar_equipe, responsavel_padrao
from chamados.servico import (ErroIntegracao, carregar_status, excluir_chamado, registrar_formulario,
                              sincronizar_tarefa)

PASTA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
TITULO = f"Controle de Chamados (v{VERSAO})" + ("  [TESTES]" if EM_TESTES else "")  # instancia.py procura este título
SEM_RESPONSAVEL = "Sem responsável (definir depois)"
EXTENSOES_IMAGEM = (".png", ".jpg", ".jpeg", ".gif", ".bmp")
TIPOS_IMAGEM = ("Imagens (*.png;*.jpg;*.jpeg;*.gif;*.bmp)",)
TIPOS_ANEXO = ("Imagens e vídeos (*.png;*.jpg;*.jpeg;*.gif;*.bmp;*.mp4;*.avi;*.mov;*.wmv)", "Todos os arquivos (*.*)")

ETAPAS_CARREGAMENTO = {
    "sistema": "Verificando o computador", "ambiente": "Conferindo o ambiente",
    "pasta_dados": "Conectando à pasta da rede", "gravacao": "Conferindo permissão de gravação",
    "banco": "Abrindo o banco de chamados", "lista_equipe": "Lendo a lista da equipe",
    "configuracao": "Lendo a configuração", "conexao_flowup": "Testando a conexão com o FlowUp",
}
TAMANHO_CARREGAMENTO = (560, 340)
ESPERA_PRINCIPAL = 15  # segundos que a tela de carregamento espera a principal montar, depois da carga
FUNDO_JANELA = {"claro": "#10475C", "escuro": "#08141A"}  # cor da janela antes de a página aparecer


# ---------------------------------------------------------------------------
# Funções de apoio
# ---------------------------------------------------------------------------
def chave_ordenacao(texto):
    """Texto sem acento e em minúsculas, para ordenar e buscar nomes."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).lower()


def data_brasil(iso):
    """'2026-10-17' -> '17/10/2026'; '2026-10-17 09:30:00' -> '17/10/2026 09:30'."""
    if not iso:
        return ""
    try:
        if len(iso) > 10:
            return datetime.strptime(iso[:16], "%Y-%m-%d %H:%M").strftime("%d/%m/%Y %H:%M")
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return iso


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


def formulario_json(f):
    """Definição do formulário para a tela (o mesmo código desenha qualquer formulário)."""
    def campo(c):
        return {"id": c.id, "tipo": c.tipo, "rotulo": c.rotulo, "obrigatorio": c.obrigatorio,
                "opcoes": [list(o) if isinstance(o, tuple) else o for o in c.opcoes],
                "ajuda": c.ajuda, "exemplo": c.exemplo, "minimo": c.minimo, "maximo": c.maximo,
                "mostrar_se": {k: list(v) for k, v in (c.mostrar_se or {}).items()}}
    return {"id": f.id, "nome": f.nome, "descricao": f.descricao, "exemplos": list(f.exemplos), "icone": f.icone,
            "aviso_envio": f.aviso_envio, "texto_confirmacao": f.texto_confirmacao,
            "etapas": [{"titulo": e.titulo, "instrucao": e.instrucao,
                        "grupos": [{"titulo": g.titulo, "campos": [campo(c) for c in g.campos]} for g in e.grupos]}
                       for e in f.etapas]}


def itens_json(itens):
    return [{"nome": i.nome, "situacao": i.situacao, "detalhe": i.detalhe, "dica": i.dica} for i in itens]


def miniatura(caminho, largura=840, altura=240):
    """Miniatura da imagem em PNG (data URI) para o painel de detalhes; None se não abrir."""
    try:
        from PIL import Image
        with Image.open(caminho) as im:
            im.thumbnail((largura, altura))
            saida = io.BytesIO()
            im.convert("RGBA" if im.mode in ("P", "LA", "RGBA") else "RGB").save(saida, "PNG")
        return "data:image/png;base64," + base64.b64encode(saida.getvalue()).decode("ascii")
    except Exception as e:
        logging.error("Erro ao abrir imagem %s: %s", caminho, e)
        return None


def imagem_assets(nome):
    try:
        with open(recurso(nome), "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return ""


def _registrar_falhas(metodo):
    """Erro dentro de uma chamada do JavaScript vai para o log com o detalhe (a tela mostra a mensagem)."""
    @functools.wraps(metodo)
    def envolvido(*args, **kwargs):
        try:
            return metodo(*args, **kwargs)
        except Exception:
            logging.error("Erro em %s:\n%s", metodo.__name__, traceback.format_exc())
            raise
    return envolvido


# ---------------------------------------------------------------------------
# Ponte com o JavaScript
# ---------------------------------------------------------------------------
class Api:
    """
    Métodos chamados pelas telas (window.pywebview.api.<nome> no JavaScript).
    Todo atributo começa com _: o pywebview expõe ao JavaScript o que for público.
    """

    def __init__(self):
        self._janela = None             # janela principal (montada escondida durante a carga)
        self._carregamento = None       # janela pequena da tela de carregamento
        self._principal_pronta = None   # momento em que a principal terminou de montar as telas
        self._carregado_em = None       # momento em que a carga dos dados terminou
        self._aberta = False
        self._trava_abertura = threading.Lock()
        self._etapa = (0.02, "Iniciando")
        self._etapa_inicio = time.monotonic()
        self._resultado = None
        self._verificacao = []
        self._nomes_map = {}
        self._status_nomes, self._status_final = [], ""

    # --- carga inicial (roda em segundo plano assim que a janela abre) ---
    def _carregar(self):
        try:
            def avancar(i, total, nome):
                self._etapa = (0.05 + 0.55 * i / total, ETAPAS_CARREGAMENTO.get(nome, "Verificando"))
                self._etapa_inicio = time.monotonic()

            # Reserva a verificação até a janela de resultado (se aparecer) ser fechada
            verificacao.iniciar_verificacao()
            self._verificacao = verificacao.verificar_tudo(avancar)
            situacao = {it.nome: it.situacao for it in self._verificacao}
            if situacao.get("Pasta da rede") == verificacao.ERRO:
                raise RuntimeError("pasta da rede inacessível")

            self._etapa, self._etapa_inicio = (0.65, "Preparando o banco de chamados"), time.monotonic()
            criar_tabela()
            flowup_ok = situacao.get("Conexão com o FlowUp") == verificacao.OK
            self._etapa, self._etapa_inicio = (0.8, "Atualizando a equipe pelo FlowUp" if flowup_ok
                                               else "Carregando a lista da equipe"), time.monotonic()
            sincronizar = flowup_ok and bool(carregar_config_flowup().get("sincronizar_equipe", True))
            self._nomes_map, msg = carregar_equipe(sincronizar=sincronizar, timeout=verificacao.TIMEOUT_REDE)
            if flowup_ok:
                self._etapa, self._etapa_inicio = (0.92, "Lendo os status do quadro no FlowUp"), time.monotonic()
                self._status_nomes, self._status_final = carregar_status(timeout=verificacao.TIMEOUT_REDE)
            self._etapa = (0.97, msg)
            self._resultado = ("ok", None)
        except Exception as e:
            logging.error("Falha ao carregar os dados: %s", e, exc_info=True)
            self._resultado = ("erro", e)
        if not self._status_nomes:
            self._status_nomes = list(FLOWUP_PADRAO["status"])
            self._status_final = FLOWUP_PADRAO["status_final"]
        self._carregado_em = time.monotonic()

    def progresso(self):
        """
        Etapa atual da carga. carregado: os dados estão prontos (a janela principal já pode montar
        as telas). pronto: a principal também terminou de montar, e a tela de carregamento pode
        dar lugar a ela. Se a principal não avisar em ESPERA_PRINCIPAL segundos, abre assim mesmo.
        """
        fracao, texto = self._etapa
        carregado = self._resultado is not None
        pronto = carregado and (self._principal_pronta is not None
                                or time.monotonic() - (self._carregado_em or time.monotonic()) > ESPERA_PRINCIPAL)
        return {"fracao": fracao, "texto": texto, "parado": round(time.monotonic() - self._etapa_inicio),
                "carregado": carregado, "pronto": pronto}

    def janela_pronta(self):
        """A janela principal (ainda escondida) terminou de montar as telas."""
        self._principal_pronta = time.monotonic()

    def abrir_principal(self):
        """Fecha a tela de carregamento e mostra a janela principal, já montada."""
        with self._trava_abertura:
            if self._aberta:
                return
            self._aberta = True
        if self._janela:
            self._janela.show()
            self._janela.run_js("typeof App !== 'undefined' && App.aoAbrir()")  # const App não fica em window
        if self._carregamento:
            self._carregamento.destroy()

    def _carregamento_fechado(self):
        """Tela de carregamento fechada pela pessoa (Alt+F4) antes de terminar: encerra o programa."""
        with self._trava_abertura:
            if self._aberta:
                return
            self._aberta = True
        logging.info("Abertura cancelada: a tela de carregamento foi fechada antes de terminar.")
        if self._janela:
            self._janela.destroy()

    @_registrar_falhas
    def dados_iniciais(self):
        """Tudo o que as telas precisam para abrir, de uma vez só."""
        situacao, erro = self._resultado or ("erro", RuntimeError("carga não terminou"))
        itens = self._verificacao or []
        if situacao == "erro" and not any(i.situacao == verificacao.ERRO for i in itens):
            itens = itens + [verificacao.Item("Abertura", verificacao.ERRO, str(erro))]
        erros = [i for i in itens if i.situacao == verificacao.ERRO]
        avisos = [i for i in itens if i.situacao == verificacao.AVISO]
        if not erros:
            verificacao.concluir_verificacao()
        cfg = carregar_config_flowup()
        return {
            "versao": VERSAO,
            "em_testes": EM_TESTES,
            "usuario": usuario_atual(),
            "tema": preferencias.tema_salvo(),
            "zoom": preferencias.zoom_salvo(),
            "zoom_min": preferencias.ZOOM_MIN,
            "zoom_max": preferencias.ZOOM_MAX,
            "nomes": sorted(self._nomes_map, key=chave_ordenacao),
            "status": self._status_nomes,
            "status_final": self._status_final,
            "urgencias": list(cfg["prioridades"]),
            "urgencia_padrao": URGENCIA_PADRAO,
            "categorias": FERRAMENTAS,
            "sem_responsavel": SEM_RESPONSAVEL,
            "formularios": [formulario_json(f) for f in formularios.lista()],
            "computador": informacoes_computador(self._verificacao),
            "hoje": date.today().isoformat(),
            "verificacao": {"itens": itens_json(itens), "erros": len(erros), "avisos": [a.nome for a in avisos],
                            "relatorio": verificacao.relatorio_texto(itens)},
        }

    def marca(self):
        """Marca do programa (data URI), para o topo da janela principal."""
        return {"negativa": imagem_assets("marca_chamados_negativa.png"), "em_testes": EM_TESTES, "versao": VERSAO}

    def salvar_preferencia(self, chave, valor):
        if chave in ("tema", "zoom"):
            preferencias.salvar_preferencia(chave, valor)

    def registrar_erro_js(self, texto):
        logging.error("Erro na tela (JavaScript): %s", str(texto)[:2000])

    # --- verificação do computador ---
    @_registrar_falhas
    def verificar_computador(self):
        """Roda a verificação. Só uma por vez: vale até a janela de resultado ser fechada."""
        if not verificacao.iniciar_verificacao():
            return {"em_andamento": True, "mensagem": verificacao.MENSAGEM_EM_ANDAMENTO}
        try:
            itens = verificacao.verificar_tudo()
        except Exception as e:  # sem isso a verificação ficaria presa como "em andamento"
            logging.error("Falha na verificação do computador: %s", e, exc_info=True)
            itens = [verificacao.Item("Verificação", verificacao.ERRO, str(e))]
        self._verificacao = itens
        return {"itens": itens_json(itens), "relatorio": verificacao.relatorio_texto(itens)}

    def concluir_verificacao(self):
        verificacao.concluir_verificacao()

    # --- arquivos ---
    def _dialogo(self, tipo, **kw):
        if not self._janela:
            return None
        return self._janela.create_file_dialog(tipo, **kw)

    def escolher_imagem(self):
        r = self._dialogo(webview.FileDialog.OPEN, file_types=TIPOS_IMAGEM)
        return r[0] if r else None

    def escolher_anexos(self):
        return list(self._dialogo(webview.FileDialog.OPEN, allow_multiple=True, file_types=TIPOS_ANEXO) or [])

    @_registrar_falhas
    def colar_print(self):
        """Grava a imagem da área de transferência (print) num arquivo temporário. None se não houver imagem."""
        try:
            from PIL import ImageGrab
            imagem = ImageGrab.grabclipboard()
        except Exception as e:
            logging.warning("Área de transferência sem imagem legível: %s", e)
            imagem = None
        if imagem is None or isinstance(imagem, list):
            return None
        pasta = tempfile.mkdtemp(prefix="chamados_print_")
        caminho = os.path.join(pasta, f"print-{datetime.now():%H%M%S}.png")
        imagem.save(caminho)
        return caminho

    def abrir_arquivo(self, caminho):
        """Abre o anexo no programa padrão do Windows (caminho relativo à pasta de dados ou absoluto)."""
        caminho = resolver_caminho_dados(caminho)
        if caminho and os.path.isfile(caminho) and hasattr(os, "startfile"):
            os.startfile(caminho)
            return True
        return False

    # --- novo chamado ---
    def responsavel_padrao(self, categoria):
        """Responsável padrão da equipe da categoria, se estiver na lista da equipe; "" se não houver."""
        nome = responsavel_padrao(categoria)
        return nome if nome in self._nomes_map else ""

    @_registrar_falhas
    def registrar_regular(self, d):
        """Registra o chamado regular. Com responsável, já cria a tarefa no FlowUp."""
        nome, tema = d.get("solicitante") or "", (d.get("tema") or "").strip()
        if nome not in self._nomes_map or not tema:
            return {"erro": {"titulo": "Campos obrigatórios",
                             "texto": "Escolha o seu nome na lista e preencha o tema do chamado."}}
        responsavel = d.get("responsavel") or ""
        responsavel = "" if responsavel == SEM_RESPONSAVEL else responsavel

        protocolo = registrar_chamado_db(nome, d.get("categoria") or "", d.get("assunto") or "", tema,
                                         (d.get("descricao") or "").strip(), urgencia=d.get("urgencia") or None)
        if not protocolo:
            return {"erro": {"titulo": "Erro no banco de dados",
                             "texto": "Não foi possível registrar o chamado. Confira o acesso à pasta da rede."}}
        avisos = []
        anexo = d.get("anexo")
        if anexo:
            try:
                import shutil
                os.makedirs(PASTA_ANEXOS, exist_ok=True)
                nome_anexo = f"{protocolo}_{os.path.basename(anexo)}"
                shutil.copy(anexo, os.path.join(PASTA_ANEXOS, nome_anexo))
                atualizar_caminho_imagem_db(protocolo, os.path.join("anexos", nome_anexo))
            except OSError as e:
                logging.error("Anexo do %s não copiado: %s", protocolo, e)
                avisos.append({"titulo": "Anexo", "texto": f"O chamado {protocolo} foi registrado, mas a imagem "
                                                         f"não pôde ser copiada para a rede.\n\n{e}"})
        texto = f"Chamado {protocolo} registrado."
        if responsavel:
            atualizar_chamado_db(protocolo, nome, responsavel, d.get("entrega") or date.today().isoformat(),
                                 d.get("status") or "", "", usuario_atual())
            try:
                texto += " " + sincronizar_tarefa(protocolo, self._nomes_map)
            except ErroIntegracao as e:
                logging.error("Integração (%s): %s", protocolo, e)
                avisos.append({"titulo": "Erro de integração",
                               "texto": f"O chamado {protocolo} foi registrado, mas a tarefa não foi criada no "
                                        f"FlowUp:\n\n{e}\n\nAbra o chamado em Chamados e salve de novo para tentar "
                                        "outra vez."})
                texto += " Tarefa pendente no FlowUp."
        return {"protocolo": protocolo, "texto": texto, "avisos": avisos}

    # --- formulários em etapas ---
    def _formulario(self, id_formulario):
        formulario = formularios.FORMULARIOS.get(id_formulario)
        if not formulario:
            raise ValueError(f"Formulário desconhecido: {id_formulario}")
        return formulario

    def validar_etapa(self, id_formulario, indice, respostas):
        return formularios.validar_etapa(self._formulario(id_formulario), int(indice), respostas or {})

    def resumo(self, id_formulario, respostas):
        return formularios.resumo(self._formulario(id_formulario), respostas or {})

    @_registrar_falhas
    def enviar_formulario(self, id_formulario, respostas):
        """Valida tudo, registra e encaminha. Erros de validação voltam com a etapa a corrigir."""
        formulario = self._formulario(id_formulario)
        respostas = dict(respostas or {})
        erros = formularios.validar(formulario, respostas)
        if erros:
            etapa = next(i for i, e in enumerate(formulario.etapas)
                         if any(c.id in erros for g in e.grupos for c in g.campos))
            return {"erros": erros, "etapa": etapa}
        try:
            protocolo, falhas = registrar_formulario(formulario, respostas, URGENCIA_PADRAO)
        except ErroIntegracao as e:
            logging.error("Formulário %s: %s", formulario.id, e)
            return {"erro": {"titulo": "Registrar chamado", "texto": str(e)}}
        aviso = f"Chamado {protocolo} registrado. " + self._encaminhar(formulario, protocolo, respostas)
        return {"protocolo": protocolo, "aviso": aviso, "falhas": falhas}

    def _encaminhar(self, formulario, protocolo, respostas):
        """
        Com responsável padrão para a categoria do formulário (ex.: TI), o chamado já sai com ele e
        a tarefa é criada no FlowUp, como no chamado regular. Sem padrão, fica para a triagem.
        """
        responsavel = responsavel_padrao(formulario.categoria)
        if responsavel not in self._nomes_map:
            return "Aguardando triagem."
        status = self._status_nomes[0] if self._status_nomes else ""
        atualizar_chamado_db(protocolo, respostas.get("solicitante") or "", responsavel,
                             date.today().isoformat(), status, "", usuario_atual())
        try:
            return f"Responsável: {responsavel}. " + sincronizar_tarefa(protocolo, self._nomes_map)
        except ErroIntegracao as e:
            logging.error("Integração (%s): %s", protocolo, e)
            return (f"Responsável: {responsavel}. Tarefa pendente no FlowUp: abra o chamado em Chamados e salve "
                    "de novo para tentar outra vez.")

    # --- lista de chamados ---
    def _filtrados(self, filtros):
        filtros = filtros or {}
        status, categoria = filtros.get("status") or "", filtros.get("categoria") or ""
        pessoa, busca = filtros.get("pessoa") or "", chave_ordenacao((filtros.get("busca") or "").strip())
        resultado = []
        for c in buscar_todos_os_chamados(filtro_status=status or None, filtro_software=categoria or None):
            if pessoa and pessoa not in (c["nome_solicitante"], c["responsavel"]):
                continue
            if busca and busca not in chave_ordenacao(f"{c['protocolo']} {c['tema']}"):
                continue
            resultado.append(c)
        return resultado

    @_registrar_falhas
    def listar_chamados(self, filtros):
        return [{"protocolo": c["protocolo"], "tema": c.get("tema") or "", "solicitante": c.get("nome_solicitante") or "",
                 "responsavel": c.get("responsavel") or "", "status": c.get("status") or "",
                 "abertura": data_brasil(c.get("data_hora")), "final": c.get("status") == self._status_final}
                for c in self._filtrados(filtros)]

    @_registrar_falhas
    def detalhe(self, protocolo):
        c = buscar_chamado_por_protocolo(protocolo)
        if not c:
            return None
        relato = None
        formulario, respostas = formularios.desserializar(c.get("respostas"))
        if formulario:
            anexos = [a for campo in formulario.campos() if campo.tipo == "anexos" for a in respostas.get(campo.id) or []]
            relato = {"nome": formulario.nome,
                      "etapas": [{"titulo": t, "itens": itens} for t, itens in formularios.resumo(formulario, respostas)
                                 if itens],
                      "anexos": [{"nome": os.path.basename(a), "caminho": a} for a in anexos]}
        imagem = resolver_caminho_dados(c.get("caminho_imagem"))
        tem_imagem = bool(imagem) and os.path.isfile(imagem)
        return {
            "protocolo": c["protocolo"], "tema": c.get("tema") or "", "categoria": c.get("software") or "",
            "assunto": c.get("ferramenta") or "", "solicitante": c.get("nome_solicitante") or "",
            "abertura": data_brasil(c.get("data_hora")), "descricao": c.get("descricao") or "",
            "designado_por": c.get("designado_por") or c.get("nome_solicitante") or "",
            "responsavel": c.get("responsavel") or "", "entrega": c.get("data_entrega") or date.today().isoformat(),
            "status": c.get("status") or (self._status_nomes[0] if self._status_nomes else ""),
            "urgencia": c.get("urgencia") or "", "observacoes": c.get("observacoes") or "",
            "tarefa": c.get("flowup_task_id"), "relato": relato,
            "imagem": miniatura(imagem) if tem_imagem else None,
            "caminho_imagem": c.get("caminho_imagem") if tem_imagem else None,
        }

    @_registrar_falhas
    def salvar_chamado(self, protocolo, d):
        responsavel = d.get("responsavel") or ""
        if responsavel not in self._nomes_map:
            return {"erro": {"titulo": "Responsável",
                             "texto": "Escolha o responsável na lista. A tarefa do FlowUp precisa de um."}}
        ok = atualizar_chamado_db(protocolo, d.get("designado_por") or "", responsavel,
                                  d.get("entrega") or date.today().isoformat(), d.get("status") or "",
                                  (d.get("observacoes") or "").strip(), usuario_atual(),
                                  urgencia=d.get("urgencia") or None)
        if not ok:
            return {"erro": {"titulo": "Erro no banco de dados", "texto": "Não foi possível salvar o chamado."}}
        prefixo = f"Chamado {protocolo} salvo."
        try:
            return {"aviso": f"{prefixo} {sincronizar_tarefa(protocolo, self._nomes_map)}"}
        except ErroIntegracao as e:
            logging.error("Integração (%s): %s", protocolo, e)
            return {"aviso": f"{prefixo} Tarefa do FlowUp pendente.",
                    "erro": {"titulo": "Erro de integração",
                             "texto": f"{prefixo} Mas a integração com o FlowUp falhou:\n\n{e}\n\n"
                                      "Depois de resolver, salve de novo para tentar outra vez."}}

    @_registrar_falhas
    def excluir_chamado(self, protocolo):
        try:
            return {"aviso": excluir_chamado(protocolo)}
        except ErroIntegracao as e:
            return {"erro": {"titulo": "Excluir chamado", "texto": str(e)}}

    @_registrar_falhas
    def exportar_csv(self, filtros):
        dados = self._filtrados(filtros)
        if not dados:
            return {"erro": {"titulo": "Exportar", "texto": "Não há chamados com os filtros atuais."}}
        r = self._dialogo(webview.FileDialog.SAVE, save_filename="chamados.csv", file_types=("Arquivo CSV (*.csv)",))
        caminho = r if isinstance(r, str) else (r[0] if r else None)
        if not caminho:
            return {}
        if not caminho.lower().endswith(".csv"):
            caminho += ".csv"
        try:
            with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                cab = list(dados[0].keys())
                w.writerow(cab)
                for c in dados:
                    w.writerow([c[k] for k in cab])
        except OSError as e:
            return {"erro": {"titulo": "Exportar", "texto": f"Não foi possível salvar o arquivo:\n{e}"}}
        return {"aviso": f"{len(dados)} chamado(s) exportado(s)."}


# ---------------------------------------------------------------------------
# Abertura
# ---------------------------------------------------------------------------
def _tela_do_mouse():
    """
    Monitor onde está o mouse (onde a pessoa abriu o programa). As janelas abrem no centro dele:
    sem o monitor, a janela sem borda da tela de carregamento abriria no canto da tela.
    """
    try:
        import ctypes.wintypes
        telas = webview.screens
        ponto = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(ponto))
        for tela in telas:
            if tela.x <= ponto.x < tela.x + tela.width and tela.y <= ponto.y < tela.y + tela.height:
                return tela
        return telas[0]
    except Exception:
        return None


def _tamanho_inicial(tela):
    """Janela grande, mas que cabe na tela (com folga para a barra de tarefas)."""
    if tela is None:
        return 1400, 860
    return min(1480, tela.width - 60), min(920, tela.height - 100)


def pagina_carregamento(tema):
    """HTML da tela de carregamento, com o tema da pessoa, a marca e a assinatura já no lugar."""
    import html
    with open(os.path.join(PASTA_WEB, "carregamento.html"), encoding="utf-8") as f:
        conteudo = f.read()
    assinatura = f"Cadari Engenharia  |  versão {VERSAO}" + ("  |  AMBIENTE DE TESTES" if EM_TESTES else "")
    return (conteudo.replace("{{tema}}", tema)
            .replace("{{marca}}", imagem_assets("marca_chamados_negativa.png"))
            .replace("{{assinatura}}", html.escape(assinatura))
            .replace("{{testes}}", "testes" if EM_TESTES else ""))


def abrir():
    """
    Abre o programa e só volta quando a janela principal é fechada.

    Primeiro aparece a tela de carregamento: pequena, de tamanho fixo, sem barra de título e com
    o tema da pessoa. Enquanto isso a janela principal monta as telas escondida e só aparece
    pronta (Api.abrir_principal).
    """
    api = Api()
    tema = preferencias.tema_salvo()
    tela = _tela_do_mouse()
    largura, altura = TAMANHO_CARREGAMENTO
    # Mesmo título da principal: abrir o programa de novo traz esta janela para frente (instancia.py)
    api._carregamento = webview.create_window(
        TITULO, html=pagina_carregamento(tema), js_api=api, width=largura, height=altura, screen=tela,
        resizable=False, frameless=True, easy_drag=False, background_color=FUNDO_JANELA.get(tema, "#10475C"))
    api._carregamento.events.closed += api._carregamento_fechado
    api._carregamento.events.maximized += api._carregamento.restore  # Win+↑ não aumenta a tela de carregamento

    largura, altura = _tamanho_inicial(tela)
    api._janela = webview.create_window(
        TITULO, url=os.path.join(PASTA_WEB, "index.html"), js_api=api, width=largura, height=altura, screen=tela,
        min_size=(1024, 640), hidden=True, background_color=FUNDO_JANELA.get(tema, "#10475C"), text_select=True)
    # A carga começa junto com as janelas: a tela de carregamento acompanha pelo progresso()
    threading.Thread(target=api._carregar, daemon=True).start()
    webview.start(gui="edgechromium", icon=recurso("icone.ico"), debug=os.environ.get("CHAMADOS_DEBUG") == "1")


def aviso_sem_janela(titulo, texto):
    """Caixa de aviso com a identidade visual, quando a janela principal não vai abrir."""
    import html
    pagina = os.path.join(PASTA_WEB, "aviso.html")
    with open(pagina, encoding="utf-8") as f:
        conteudo = f.read()
    conteudo = (conteudo.replace("{{titulo}}", html.escape(titulo))
                .replace("{{texto}}", html.escape(texto).replace("\n", "<br>"))
                .replace("{{tema}}", preferencias.tema_salvo()))

    class Fechar:
        def __init__(self):
            self._janela = None

        def fechar(self):
            self._janela.destroy()

    api = Fechar()
    api._janela = webview.create_window(titulo, html=conteudo, js_api=api, width=520, height=300, resizable=False,
                                        background_color="#10475C", on_top=True)
    webview.start(gui="edgechromium", icon=recurso("icone.ico"))
