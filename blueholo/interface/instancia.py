import os

from PySide6.QtCore import (
    QDir,
    QLockFile,
    QObject,
    QStandardPaths,
    QThread,
    Signal,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket

MOSTRAR = b"mostrar"
SAIR = b"sair"
ESPERA = 1000
TENTATIVAS = 3


class InstanciaUnica(QObject):
    pedido_para_mostrar = Signal()
    pedido_para_sair = Signal()

    def __init__(self, nome, parent=None):
        super().__init__(parent)
        pasta = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.RuntimeLocation
        ) or QDir.tempPath()
        self._endereco = os.path.join(pasta, f"{nome}.socket")
        self._trava = QLockFile(os.path.join(pasta, f"{nome}.lock"))
        self._trava.setStaleLockTime(0)
        self._servidor = None

    def assumir(self):
        if not self._trava.tryLock(0):
            return False
        QLocalServer.removeServer(self._endereco)
        self._servidor = QLocalServer(self)
        self._servidor.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self._servidor.newConnection.connect(self._receber)
        self._servidor.listen(self._endereco)
        return True

    def pedir(self, pedido):
        for _ in range(TENTATIVAS):
            conexao = QLocalSocket()
            conexao.connectToServer(self._endereco)
            if conexao.waitForConnected(ESPERA):
                conexao.write(pedido)
                conexao.waitForBytesWritten(ESPERA)
                conexao.disconnectFromServer()
                return True
            QThread.msleep(200)
        return False

    def esperar_encerrar(self):
        return self._trava.tryLock(ESPERA * 5)

    def fechar(self):
        if self._servidor:
            self._servidor.close()
        self._trava.unlock()

    def _receber(self):
        while conexao := self._servidor.nextPendingConnection():
            conexao.readyRead.connect(lambda c=conexao: self._ler(c))
            conexao.disconnected.connect(conexao.deleteLater)
            if conexao.bytesAvailable():
                self._ler(conexao)

    def _ler(self, conexao):
        pedido = bytes(conexao.readAll().data())
        if pedido == MOSTRAR:
            self.pedido_para_mostrar.emit()
        elif pedido == SAIR:
            self.pedido_para_sair.emit()
