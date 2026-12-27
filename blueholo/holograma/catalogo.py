import hashlib
import json
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QImageReader

from blueholo.holograma.malha import ErroDeModelo, carregar_malha
from blueholo.idioma import t

PASTA_PADRAO = Path(__file__).resolve().parent.parent / "modelos"
LIMITE_DE_BYTES = 30 * 1024 * 1024
LIMITE_DE_PIXELS = 4096


@lru_cache(maxsize=1)
def _catalogo():
    return json.loads((PASTA_PADRAO / "catalogo.json").read_text(encoding="utf-8"))


def creditos():
    return list(_catalogo().values())


def modelo_padrao(tipo):
    dados = _catalogo()[tipo.name]
    return {
        "formato": "glb",
        "caminho": str(PASTA_PADRAO / dados["arquivo"]),
        "rotacao": dados["rotacao"],
    }


@lru_cache(maxsize=32)
def modelo_proprio(caminho):
    if not caminho.is_file():
        return None
    if caminho.suffix == ".glb":
        return {"formato": "glb", "caminho": str(caminho), "rotacao": [0, 0, 0]}
    tamanho = QImageReader(str(caminho)).size()
    if tamanho.isEmpty():
        return None
    maior = max(tamanho.width(), tamanho.height())
    return {
        "formato": "png",
        "caminho": str(caminho),
        "url": QUrl.fromLocalFile(str(caminho)).toString(),
        "largura": tamanho.width() / maior,
        "altura": tamanho.height() / maior,
    }


def importar(origem, pasta):
    formato = origem.suffix.lower()
    if formato not in (".png", ".glb"):
        raise ErroDeModelo("Escolha um arquivo PNG ou GLB.")
    try:
        if origem.stat().st_size > LIMITE_DE_BYTES:
            raise ErroDeModelo("O arquivo passa de 30 MB.")
        conteudo = origem.read_bytes()
    except OSError as erro:
        raise ErroDeModelo("Não foi possível ler o arquivo.") from erro
    if formato == ".glb":
        carregar_malha(conteudo)
    else:
        _validar_png(origem)
    nome = hashlib.sha256(conteudo).hexdigest()[:24] + formato
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_bytes(conteudo)
    except OSError as erro:
        raise ErroDeModelo("Não foi possível salvar a cópia do arquivo.") from erro
    modelo_proprio.cache_clear()
    return nome


def _validar_png(origem):
    leitor = QImageReader(str(origem), b"png")
    leitor.setAutoDetectImageFormat(False)
    tamanho = leitor.size()
    if max(tamanho.width(), tamanho.height()) > LIMITE_DE_PIXELS:
        raise ErroDeModelo(
            t("A imagem passa de {limite} pixels de lado.", limite=LIMITE_DE_PIXELS)
        )
    if leitor.read().isNull():
        raise ErroDeModelo("O arquivo PNG está danificado.")
