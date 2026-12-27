import base64
import json
import logging
from functools import lru_cache

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PySide6.QtQuick import QQuickImageProvider

from blueholo.holograma.geometria import obter_malha
from blueholo.holograma.malha import ErroDeModelo

CIANO = QColor("#4fe3ff")
LADO = 128
LIMITE_DE_FACES = 12_000

registro_de_log = logging.getLogger(__name__)


def endereco(modelo):
    texto = json.dumps(modelo, sort_keys=True).encode()
    return "image://miniatura/" + base64.urlsafe_b64encode(texto).decode()


@lru_cache(maxsize=16)
def desenhar(identificador):
    imagem = QImage(LADO, LADO, QImage.Format.Format_ARGB32_Premultiplied)
    imagem.fill(Qt.GlobalColor.transparent)
    try:
        modelo = json.loads(base64.urlsafe_b64decode(identificador))
        if modelo["formato"] == "png":
            _desenhar_imagem(imagem, modelo)
        else:
            _desenhar_malha(imagem, modelo)
    except (OSError, ValueError, KeyError, ErroDeModelo) as erro:
        registro_de_log.warning("Miniatura não gerada: %s", erro)
    return imagem


def _rotacao(x, y):
    cx, sx, cy, sy = np.cos(x), np.sin(x), np.cos(y), np.sin(y)
    em_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    em_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return em_x, em_y


def _desenhar_malha(imagem, modelo):
    malha = obter_malha(modelo["caminho"])
    inclinacao, giro = _rotacao(
        np.radians(modelo["rotacao"][0]), np.radians(24 + modelo["rotacao"][1])
    )
    camera, _ = _rotacao(np.radians(15), 0)
    matriz = (camera @ giro @ inclinacao).T
    faces = malha.superficie.reshape(-1, 3, 6)
    faces = faces[:: max(1, -(-len(faces) // LIMITE_DE_FACES))]
    pontos = faces[..., :3] @ matriz
    normais = faces[..., 3:].mean(axis=1) @ matriz
    arestas = malha.arestas.reshape(-1, 2, 3)
    arestas = arestas[:: max(1, -(-len(arestas) // LIMITE_DE_FACES))] @ matriz
    todos = pontos.reshape(-1, 3)[:, :2]
    minimo, maximo = todos.min(axis=0), todos.max(axis=0)
    escala = (LADO - 8) / (maximo - minimo).max()
    centro = (minimo + maximo) / 2

    def projetar(valores):
        plano = (valores[..., :2] - centro) * escala
        return plano * (1, -1) + LADO / 2

    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    pintor.setPen(Qt.PenStyle.NoPen)
    bordas = (1 - np.abs(normais[:, 2]).clip(0, 1)) ** 2
    for triangulo, borda in zip(projetar(pontos).tolist(), bordas.tolist()):
        cor = QColor(CIANO)
        cor.setAlphaF(0.1 + 0.3 * borda)
        pintor.setBrush(cor)
        pintor.drawPolygon(QPolygonF([QPointF(*p) for p in triangulo]))
    cor = QColor(CIANO)
    cor.setAlphaF(0.45)
    pintor.setPen(QPen(cor, 1.6))
    for inicio, fim in projetar(arestas).tolist():
        pintor.drawLine(QPointF(*inicio), QPointF(*fim))
    pintor.end()


def _desenhar_imagem(imagem, modelo):
    original = QImage(modelo["caminho"])
    if original.isNull():
        raise ValueError("imagem ilegível")
    original = original.scaled(
        LADO,
        LADO,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    ).convertToFormat(QImage.Format.Format_ARGB32)
    dados = np.ndarray(
        (original.height(), original.width(), 4),
        np.uint8,
        original.bits(),
        strides=(original.bytesPerLine(), 4, 1),
    )
    luz = 0.35 + 0.65 * (dados[..., :3] @ (0.114, 0.587, 0.299)) / 255
    for canal, valor in enumerate((CIANO.blue(), CIANO.green(), CIANO.red())):
        dados[..., canal] = (luz * valor).astype(np.uint8)
    pintor = QPainter(imagem)
    pintor.drawImage(
        QRectF(
            (LADO - original.width()) / 2,
            (LADO - original.height()) / 2,
            original.width(),
            original.height(),
        ),
        original,
    )
    pintor.end()


class ProvedorDeMiniaturas(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, identificador, tamanho, pedido):
        imagem = desenhar(identificador)
        tamanho.setWidth(imagem.width())
        tamanho.setHeight(imagem.height())
        return imagem
