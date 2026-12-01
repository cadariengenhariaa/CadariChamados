"""
Formulários de abertura definidos por dados.

Cada formulário (ex.: relatar_problema.py) é só uma definição: etapas, grupos e campos.
Este módulo faz o resto, sem depender da interface: decide quais campos aparecem, valida,
monta o texto e o HTML da descrição e converte as respostas nos dados do chamado.
A tela genérica que desenha qualquer formulário fica em interface/formulario.py.

Para criar um formulário novo: docs/formularios.md.
"""

import html
import json
from dataclasses import dataclass
from datetime import datetime

# Tipos de campo que a tela sabe desenhar
TIPOS = {
    "texto": "linha de texto",
    "texto_longo": "caixa de texto",
    "lista": "lista suspensa",
    "escolha": "botões lado a lado (uma opção)",
    "etiquetas": "etiquetas (uma opção)",
    "opcoes_detalhadas": "opções com explicação (uma opção)",
    "multipla": "caixas de marcar (várias opções)",
    "data": "data",
    "pessoa": "pessoa da lista da equipe",
    "passos": "lista numerada de passos",
    "anexos": "imagens e vídeos anexados",
    "computador": "informações do computador (automático)",
}
TIPOS_DE_OPCAO = ("lista", "escolha", "etiquetas", "opcoes_detalhadas", "multipla")


@dataclass
class Campo:
    """Um campo do formulário. `id` vira a chave da resposta gravada no banco."""
    id: str
    tipo: str
    rotulo: str
    obrigatorio: bool = False
    opcoes: tuple = ()          # textos; em opcoes_detalhadas, pares (texto, explicação)
    ajuda: str = ""             # linha pequena abaixo do rótulo
    exemplo: str = ""           # texto cinza dentro do campo vazio
    mostrar_se: dict = None     # {"outro_campo": ("valor1", "valor2")}: só aparece com essas respostas
    minimo: int = 0             # passos: quantidade mínima preenchida
    maximo: int = 0             # texto: limite de caracteres (0 = sem limite)
    rotulo_resumo: str = ""     # nome curto no resumo e na descrição da tarefa

    @property
    def nome_resumo(self):
        return self.rotulo_resumo or self.rotulo

    def textos_opcoes(self):
        return [o[0] if isinstance(o, tuple) else o for o in self.opcoes]


@dataclass
class Grupo:
    """Bloco com título dentro de uma etapa; na tela, cada grupo vira uma coluna."""
    titulo: str
    campos: list


@dataclass
class Etapa:
    titulo: str
    instrucao: str
    grupos: list


@dataclass
class Formulario:
    id: str
    versao: int
    nome: str
    descricao: str
    categoria: str              # vai para a coluna "software" (filtro de categorias da lista)
    assunto: str                # vai para a coluna "ferramenta"
    campo_titulo: str           # resposta que vira o tema do chamado e o título da tarefa
    etapas: list
    exemplos: tuple = ()        # etiquetas mostradas no cartão da tela de escolha
    icone: str = "alerta"       # desenho do cartão (interface/formulario.py)
    urgencia: tuple = None      # (id_do_campo, {resposta: urgência})
    aviso_envio: str = ""       # texto ao lado de Enviar chamado, no resumo
    texto_confirmacao: str = ""

    def campos(self):
        for etapa in self.etapas:
            for grupo in etapa.grupos:
                yield from grupo.campos

    def campo(self, id_campo):
        return next((c for c in self.campos() if c.id == id_campo), None)


# ---------------------------------------------------------------------------
# Regras
# ---------------------------------------------------------------------------
def vazio(valor):
    if valor is None:
        return True
    if isinstance(valor, str):
        return not valor.strip()
    if isinstance(valor, (list, tuple, dict)):
        return not any(not vazio(v) for v in (valor.values() if isinstance(valor, dict) else valor))
    return False


def visivel(campo, respostas):
    """O campo aparece se todas as condições de mostrar_se forem atendidas."""
    for outro, valores in (campo.mostrar_se or {}).items():
        if respostas.get(outro) not in valores:
            return False
    return True


def mensagem_obrigatorio(campo):
    if campo.tipo == "passos":
        return f"Descreva pelo menos {max(1, campo.minimo)} passos até o problema aparecer."
    if campo.tipo == "pessoa":
        return "Escolha um nome da lista."
    if campo.tipo == "data":
        return "Escolha uma data."
    if campo.tipo in TIPOS_DE_OPCAO:
        return "Escolha uma opção."
    return "Preencha este campo."


def validar_campo(campo, valor):
    """Devolve a mensagem de erro do campo ou "" se estiver certo."""
    if campo.tipo == "passos":
        preenchidos = [p for p in (valor or []) if str(p).strip()]
        if campo.obrigatorio and len(preenchidos) < max(1, campo.minimo):
            return mensagem_obrigatorio(campo)
        return ""
    if campo.obrigatorio and vazio(valor):
        return mensagem_obrigatorio(campo)
    if campo.maximo and isinstance(valor, str) and len(valor.strip()) > campo.maximo:
        return f"Use no máximo {campo.maximo} caracteres."
    if valor and campo.tipo in ("lista", "escolha", "etiquetas", "opcoes_detalhadas") and campo.opcoes:
        if valor not in campo.textos_opcoes():
            return "Escolha uma opção da lista."
    return ""


def validar_etapa(formulario, indice, respostas):
    """Erros da etapa: {id_do_campo: mensagem}. Campos escondidos não são cobrados."""
    erros = {}
    for grupo in formulario.etapas[indice].grupos:
        for campo in grupo.campos:
            if visivel(campo, respostas):
                msg = validar_campo(campo, respostas.get(campo.id))
                if msg:
                    erros[campo.id] = msg
    return erros


def validar(formulario, respostas):
    erros = {}
    for i in range(len(formulario.etapas)):
        erros.update(validar_etapa(formulario, i, respostas))
    return erros


def limpar_escondidos(formulario, respostas):
    """Tira as respostas de campos que deixaram de aparecer (ex.: trocou Programa por Equipamento)."""
    return {k: v for k, v in respostas.items()
            if (c := formulario.campo(k)) is None or visivel(c, respostas)}


# ---------------------------------------------------------------------------
# Texto das respostas
# ---------------------------------------------------------------------------
def data_br(valor):
    try:
        return datetime.strptime(str(valor)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(valor)


def texto_valor(campo, valor):
    """Resposta como texto de uma linha (listas viram itens separados por vírgula)."""
    if vazio(valor):
        return ""
    if campo.tipo == "data":
        return data_br(valor)
    if campo.tipo == "passos":
        return "\n".join(f"{i}. {p.strip()}" for i, p in enumerate([p for p in valor if str(p).strip()], 1))
    if campo.tipo == "anexos":
        import os
        return ", ".join(os.path.basename(str(a)) for a in valor)
    if campo.tipo == "computador":
        return " · ".join(f"{k}: {v}" for k, v in valor.items() if v)
    if isinstance(valor, (list, tuple)):
        return ", ".join(str(v) for v in valor)
    return str(valor).strip()


def resumo(formulario, respostas):
    """[(título da etapa, [(nome do campo, texto)])], só com o que foi respondido."""
    saida = []
    for etapa in formulario.etapas:
        linhas = []
        for grupo in etapa.grupos:
            for campo in grupo.campos:
                if visivel(campo, respostas):
                    texto = texto_valor(campo, respostas.get(campo.id))
                    if texto:
                        linhas.append((campo.nome_resumo, texto))
        saida.append((etapa.titulo, linhas))
    return saida


def descricao_texto(formulario, respostas):
    """Descrição em texto simples, gravada na coluna descricao (lida também pelos exes antigos)."""
    partes = [f"{formulario.nome.upper()}"]
    for titulo, linhas in resumo(formulario, respostas):
        if not linhas:
            continue
        partes.append(f"\n{titulo}")
        for nome, texto in linhas:
            if "\n" in texto:
                partes.append(f"{nome}:\n{texto}")
            else:
                partes.append(f"{nome}: {texto}")
    return "\n".join(partes).strip()


def descricao_html(formulario, respostas):
    """Mesmo conteúdo da descrição em HTML simples, para a tarefa do FlowUp."""
    blocos = [f"<p><b>{html.escape(formulario.nome)}</b></p>"]
    for titulo, linhas in resumo(formulario, respostas):
        if not linhas:
            continue
        itens = "".join(f"<b>{html.escape(nome)}:</b> " + html.escape(texto).replace("\n", "<br>") + "<br>"
                        for nome, texto in linhas)
        blocos.append(f"<p><u>{html.escape(titulo)}</u><br>{itens}</p>")
    return "".join(blocos)


def dados_chamado(formulario, respostas, urgencia_padrao=None):
    """Valores das colunas fixas do chamado: tema, categoria, assunto, descrição e urgência."""
    urgencia = urgencia_padrao
    if formulario.urgencia:
        id_campo, mapa = formulario.urgencia
        urgencia = mapa.get(respostas.get(id_campo), urgencia_padrao)
    return {
        "tema": str(respostas.get(formulario.campo_titulo) or "").strip(),
        "software": formulario.categoria,
        "ferramenta": formulario.assunto,
        "descricao": descricao_texto(formulario, respostas),
        "urgencia": urgencia,
    }


# ---------------------------------------------------------------------------
# Gravação (coluna respostas do banco)
# ---------------------------------------------------------------------------
def serializar(formulario, respostas):
    return json.dumps({"formulario": formulario.id, "versao": formulario.versao, "respostas": respostas},
                      ensure_ascii=False)


def desserializar(texto):
    """Devolve (formulario ou None, respostas). Formulário desconhecido mantém as respostas."""
    try:
        dados = json.loads(texto or "")
    except (TypeError, ValueError):
        return None, {}
    if not isinstance(dados, dict):
        return None, {}
    return FORMULARIOS.get(dados.get("formulario")), dados.get("respostas") or {}


# ---------------------------------------------------------------------------
# Catálogo: os formulários que aparecem na tela de escolha, na ordem dos cartões
# ---------------------------------------------------------------------------
def _catalogo():
    from chamados.formularios import relatar_problema
    return [relatar_problema.FORMULARIO]


FORMULARIOS = {}


def registrar(formulario):
    """Confere a definição e a coloca no catálogo. Erro de definição aparece já na abertura."""
    ids = [c.id for c in formulario.campos()]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Formulário {formulario.id}: campos com id repetido.")
    for c in formulario.campos():
        if c.tipo not in TIPOS:
            raise ValueError(f"Formulário {formulario.id}: tipo desconhecido '{c.tipo}' no campo {c.id}.")
        if c.tipo in TIPOS_DE_OPCAO and not c.opcoes:
            raise ValueError(f"Formulário {formulario.id}: o campo {c.id} precisa de opções.")
        for outro in (c.mostrar_se or {}):
            if outro not in ids:
                raise ValueError(f"Formulário {formulario.id}: {c.id} depende de {outro}, que não existe.")
    if formulario.campo_titulo not in ids:
        raise ValueError(f"Formulário {formulario.id}: campo_titulo {formulario.campo_titulo} não existe.")
    FORMULARIOS[formulario.id] = formulario
    return formulario


def lista():
    return list(FORMULARIOS.values())


for _f in _catalogo():
    registrar(_f)
