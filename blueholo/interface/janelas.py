import shiboken6
from PySide6.QtCore import QCoreApplication, QObject, QUrl
from PySide6.QtGui import QFontDatabase, QWindow
from PySide6.QtQml import QQmlApplicationEngine

from blueholo.holograma import geometria
from blueholo.holograma.miniatura import ProvedorDeMiniaturas
from blueholo.interface.recursos import FONTES, QML
from blueholo.interface.tradutor import Tradutor


class Janelas(QObject):
    def __init__(self, ponte, sobreposicoes, busca, parent=None):
        super().__init__(parent)
        geometria.registrar()
        self._ponte = ponte
        self._sobreposicoes = sobreposicoes
        self._busca = busca
        for fonte in sorted(FONTES.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(fonte))
        self.principal = None
        self._tradutor = Tradutor(self)
        QCoreApplication.installTranslator(self._tradutor)
        self._motor = QQmlApplicationEngine()
        ponte.idiomaMudou.connect(self._motor.retranslate)
        self._motor.addImageProvider("miniatura", ProvedorDeMiniaturas())
        self.camada = self._carregar(
            "Sobreposicoes.qml", {"sobreposicoes": sobreposicoes}
        )

    def _carregar(self, arquivo, propriedades):
        anteriores = len(self._motor.rootObjects())
        self._motor.setInitialProperties(propriedades)
        self._motor.load(QUrl.fromLocalFile(str(QML / arquivo)))
        objetos = self._motor.rootObjects()
        if len(objetos) == anteriores:
            raise RuntimeError(f"Não foi possível carregar {arquivo}")
        return objetos[-1]

    def mostrar(self):
        if self.principal is None:
            self.principal = self._carregar(
                "Principal.qml",
                {
                    "ponte": self._ponte,
                    "sobreposicoes": self._sobreposicoes,
                    "busca": self._busca,
                },
            )
        if self.principal.visibility() is QWindow.Visibility.Minimized:
            self.principal.showNormal()
        self.principal.show()
        self.principal.raise_()
        self.principal.requestActivate()

    def fechar(self):
        self.principal = None
        self.camada = None
        shiboken6.delete(self._motor)
        QCoreApplication.removeTranslator(self._tradutor)
