from PySide6.QtCore import Property, QObject, QRect, Signal, Slot
from PySide6.QtGui import QGuiApplication, QWindow

from blueholo.dominio.posicao import (
    Area,
    encaixar,
    manter_visivel,
    posicao_inicial,
)
from blueholo.interface.x11 import fixar_na_primeira_area

LARGURA = 72
ALTURA = 104
OPACIDADE_PADRAO = 0.85
OPACIDADE_MINIMA = 0.2


def _area(retangulo: QRect):
    return Area(
        retangulo.x(), retangulo.y(), retangulo.width(), retangulo.height()
    )


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


class Sobreposicoes(QObject):
    mudou = Signal()

    def __init__(self, ponte, configuracoes, parent=None):
        super().__init__(parent)
        self._ponte = ponte
        self._configuracoes = configuracoes
        self._em_ajuste = None
        ponte.mudou.connect(self.mudou)
        aplicativo = QGuiApplication.instance()
        aplicativo.screenAdded.connect(self._observar_tela)
        aplicativo.screenRemoved.connect(lambda _: self.mudou.emit())
        for tela in aplicativo.screens():
            self._observar_tela(tela)

    def _observar_tela(self, tela):
        tela.geometryChanged.connect(lambda _: self.mudou.emit())
        self.mudou.emit()

    def _ler(self, endereco):
        dados = self._configuracoes.preferencia(endereco, "sobreposicao")
        return dados if isinstance(dados, dict) else {}

    def _salvar(self, endereco, gravar=True, **mudancas):
        self._configuracoes.definir_preferencia(
            endereco, "sobreposicao", {**self._ler(endereco), **mudancas}, gravar
        )
        self.mudou.emit()

    def _posicao(self, dados, ordem):
        x, y = dados.get("x"), dados.get("y")
        if not (_numero(x) and _numero(y)):
            tela = QGuiApplication.primaryScreen()
            return posicao_inicial(
                ordem, LARGURA, ALTURA, _area(tela.availableGeometry())
            )
        areas = [_area(t.geometry()) for t in QGuiApplication.screens()]
        return manter_visivel(x, y, LARGURA, ALTURA, areas)

    def _descrever(self, dispositivo, ordem):
        dados = self._ler(dispositivo["endereco"])
        x, y = self._posicao(dados, ordem)
        opacidade = dados.get("opacidade")
        if not _numero(opacidade):
            opacidade = OPACIDADE_PADRAO
        ligada = dados.get("ligada") is True
        return {
            **dispositivo,
            "ligada": ligada,
            "aberta": ligada
            and dispositivo["conectado"]
            and dispositivo["caminho"] != self._em_ajuste,
            "x": round(x),
            "y": round(y),
            "opacidade": max(OPACIDADE_MINIMA, min(1.0, opacidade)),
        }

    def _todas(self):
        ligadas = 0
        descricoes = []
        for dispositivo in self._ponte.dispositivos:
            descricoes.append(self._descrever(dispositivo, ligadas))
            ligadas += descricoes[-1]["ligada"]
        return descricoes

    @Property("QVariantList", notify=mudou)
    def todas(self):
        return self._todas()

    @Property("QVariant", notify=mudou)
    def emAjuste(self):
        return next(
            (s for s in self._todas() if s["caminho"] == self._em_ajuste), None
        )

    @Property(int, constant=True)
    def largura(self):
        return LARGURA

    @Property(int, constant=True)
    def altura(self):
        return ALTURA

    @Property(float, constant=True)
    def opacidadeMinima(self):
        return OPACIDADE_MINIMA

    def _endereco(self, caminho):
        return next(
            (
                d["endereco"]
                for d in self._ponte.dispositivos
                if d["caminho"] == caminho
            ),
            None,
        )

    @Slot(str, bool)
    def ligar(self, caminho, ligada):
        if endereco := self._endereco(caminho):
            self._salvar(endereco, ligada=ligada)

    @Slot(str, float, bool)
    def definirOpacidade(self, caminho, opacidade, gravar):
        if endereco := self._endereco(caminho):
            self._salvar(endereco, gravar, opacidade=round(opacidade, 2))

    @Slot(str)
    def ajustar(self, caminho):
        if self._endereco(caminho):
            self._em_ajuste = caminho
            self.mudou.emit()

    @Slot(int, int)
    def salvarPosicao(self, x, y):
        endereco = self._endereco(self._em_ajuste)
        self._em_ajuste = None
        if endereco:
            self._salvar(endereco, x=x, y=y)
        else:
            self.mudou.emit()

    @Slot()
    def cancelarAjuste(self):
        self._em_ajuste = None
        self.mudou.emit()

    @Slot(QWindow, int, int, result="QVariantList")
    def encaixar(self, janela, x, y):
        tela = janela.screen()
        x, y = encaixar(x, y, LARGURA, ALTURA, _area(tela.availableGeometry()))
        return list(manter_visivel(x, y, LARGURA, ALTURA, [_area(tela.geometry())]))

    @Slot(QWindow)
    def preparar(self, janela):
        fixar_na_primeira_area(janela)
