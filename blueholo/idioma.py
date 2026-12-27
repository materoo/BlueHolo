import os

from blueholo.ingles import TEXTOS

PORTUGUES = "pt"
INGLES = "en"
IDIOMAS = {PORTUGUES: "Português", INGLES: "English"}

_atual = PORTUGUES


def atual():
    return _atual


def definir(idioma):
    global _atual
    _atual = idioma if idioma in IDIOMAS else PORTUGUES


def do_sistema():
    for variavel in ("LC_ALL", "LC_MESSAGES", "LANG"):
        valor = os.environ.get(variavel)
        if valor:
            codigo = valor.split(".")[0].lower()
            neutro = codigo.startswith("pt") or codigo in ("c", "posix")
            return PORTUGUES if neutro else INGLES
    return PORTUGUES


def t(texto, **valores):
    if _atual == INGLES:
        texto = TEXTOS.get(texto, texto)
    return texto.format(**valores) if valores else texto
