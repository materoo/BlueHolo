import logging
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import Property, QByteArray, Signal
from PySide6.QtGui import QVector3D
from PySide6.QtQml import qmlRegisterType
from PySide6.QtQuick3D import QQuick3DGeometry

from blueholo.holograma.malha import ErroDeModelo, carregar_malha

registro_de_log = logging.getLogger(__name__)
Atributo = QQuick3DGeometry.Attribute


@lru_cache(maxsize=4)
def obter_malha(caminho):
    return carregar_malha(Path(caminho).read_bytes())


class GeometriaHolograma(QQuick3DGeometry):
    mudou = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._arquivo = ""
        self._arestas = False

    @Property(str, notify=mudou)
    def arquivo(self):
        return self._arquivo

    @arquivo.setter
    def arquivo(self, valor):
        if valor != self._arquivo:
            self._arquivo = valor
            self._montar()

    @Property(bool, notify=mudou)
    def arestas(self):
        return self._arestas

    @arestas.setter
    def arestas(self, valor):
        if valor != self._arestas:
            self._arestas = valor
            self._montar()

    def _montar(self):
        self.clear()
        if self._arquivo:
            try:
                malha = obter_malha(self._arquivo)
            except (OSError, ErroDeModelo) as erro:
                registro_de_log.warning("Modelo não carregado: %s", erro)
            else:
                self._preencher(malha.arestas if self._arestas else malha.superficie)
        self.update()
        self.mudou.emit()

    def _preencher(self, vertices):
        if not len(vertices):
            return
        real = Atributo.ComponentType.F32Type
        self.setVertexData(QByteArray(vertices.tobytes()))
        self.setStride(vertices.shape[1] * 4)
        self.addAttribute(Atributo.Semantic.PositionSemantic, 0, real)
        if self._arestas:
            self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Lines)
        else:
            self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
            self.addAttribute(Atributo.Semantic.NormalSemantic, 12, real)
        posicoes = vertices[:, :3]
        self.setBounds(
            QVector3D(*map(float, posicoes.min(axis=0))),
            QVector3D(*map(float, posicoes.max(axis=0))),
        )


def registrar():
    qmlRegisterType(GeometriaHolograma, "BlueHolo", 1, 0, "GeometriaHolograma")
