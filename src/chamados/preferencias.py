"""
Preferências de cada pessoa (tema e zoom), gravadas no computador dela.

Ficam em %LOCALAPPDATA%\\ControleChamados\\preferencias.json, fora da pasta da rede:
cada um escolhe o próprio tema e zoom sem afetar os outros.
"""

import json
import os
import tempfile

ARQUIVO_PREF = os.path.join(os.getenv("LOCALAPPDATA") or tempfile.gettempdir(), "ControleChamados",
                            "preferencias.json")

ZOOM_MIN, ZOOM_MAX = 0.7, 1.8


def ler_preferencias():
    try:
        with open(ARQUIVO_PREF, encoding="utf-8") as f:
            dados = json.load(f)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def salvar_preferencia(chave, valor):
    pref = ler_preferencias()
    pref[chave] = valor
    try:
        os.makedirs(os.path.dirname(ARQUIVO_PREF), exist_ok=True)
        with open(ARQUIVO_PREF, "w", encoding="utf-8") as f:
            json.dump(pref, f)
    except OSError:
        pass


def zoom_salvo():
    """Zoom gravado, dentro dos limites; 1.0 se não houver ou estiver inválido."""
    try:
        return min(ZOOM_MAX, max(ZOOM_MIN, float(ler_preferencias().get("zoom", 1.0))))
    except (TypeError, ValueError):
        return 1.0


def tema_salvo():
    return "escuro" if ler_preferencias().get("tema") == "escuro" else "claro"
