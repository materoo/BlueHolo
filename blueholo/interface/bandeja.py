from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from blueholo.idioma import t
from blueholo.interface.recursos import ICONE

ESPERA_PELA_BANDEJA = 1000


class Bandeja(QObject):
    abrir = Signal()
    sair = Signal()

    def __init__(self, ponte, parent=None):
        super().__init__(parent)
        self._ponte = ponte
        self._menu = QMenu()
        self._acao_de_abrir = self._menu.addAction("", self.abrir.emit)
        self._menu.addSeparator()
        self._acao_de_sair = self._menu.addAction("", self.sair.emit)
        self._nomear_acoes()
        self._icone = None
        ponte.mudou.connect(self._atualizar)
        ponte.idiomaMudou.connect(self._nomear_acoes)

    def _nomear_acoes(self):
        self._acao_de_abrir.setText(t("Abrir"))
        self._acao_de_sair.setText(t("Sair"))

    def mostrar(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QTimer.singleShot(ESPERA_PELA_BANDEJA, self.mostrar)
            return
        self._icone = QSystemTrayIcon(QIcon(str(ICONE)), self)
        self._icone.setContextMenu(self._menu)
        self._icone.activated.connect(self._ativar)
        self._atualizar()
        self._icone.show()

    def texto(self):
        conectados = [
            f"{d['nome']}: {d['textoBateria']}"
            for d in self._ponte.dispositivos
            if d["conectado"]
        ]
        return "\n".join(["BlueHolo", *(conectados or [t("Nenhum dispositivo conectado")])])

    def _atualizar(self):
        if self._icone:
            self._icone.setToolTip(self.texto())

    def _ativar(self, motivo):
        if motivo is not QSystemTrayIcon.ActivationReason.Context:
            self.abrir.emit()
