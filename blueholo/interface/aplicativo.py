import ctypes
import signal
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from blueholo.aplicacao.atalhos import InicioAutomatico
from blueholo.aplicacao.avisos import Avisos
from blueholo.aplicacao.configuracoes import (
    Configuracoes,
    caminho_padrao,
    pasta_de_modelos_padrao,
)
from blueholo.bluetooth.simulado import FonteSimulada
from blueholo.bluetooth.sistema import FonteSistema
from blueholo.idioma import t
from blueholo.interface.bandeja import Bandeja
from blueholo.interface.busca import PonteDaBusca
from blueholo.interface.instancia import MOSTRAR, SAIR, InstanciaUnica
from blueholo.interface.janelas import Janelas
from blueholo.interface.nucleo import Nucleo
from blueholo.interface.ponte import Ponte
from blueholo.interface.recursos import ICONE, XCB_CURSOR
from blueholo.interface.sobreposicoes import Sobreposicoes


def carregar_xcb_cursor():
    if XCB_CURSOR.exists():
        ctypes.CDLL(str(XCB_CURSOR), mode=ctypes.RTLD_GLOBAL)


def encerrar_aberto():
    aplicativo = QCoreApplication(sys.argv[:1])
    instancia = InstanciaUnica("blueholo")
    if instancia.assumir():
        instancia.fechar()
        return 0
    encerrou = instancia.pedir(SAIR) and instancia.esperar_encerrar()
    del aplicativo
    if encerrou:
        instancia.fechar()
        return 0
    print(t("O BlueHolo está aberto e não encerrou."), file=sys.stderr)
    return 1


def abrir(cenario=None, na_bandeja=False):
    carregar_xcb_cursor()
    QQuickStyle.setStyle("Basic")
    QApplication.setDesktopFileName("blueholo")
    aplicativo = QApplication(sys.argv[:1])
    aplicativo.setApplicationName("blueholo")
    aplicativo.setApplicationDisplayName("BlueHolo")
    aplicativo.setWindowIcon(QIcon(str(ICONE)))

    instancia = InstanciaUnica("blueholo-simulado" if cenario else "blueholo")
    if not instancia.assumir():
        if na_bandeja or instancia.pedir(MOSTRAR):
            return 0
        print(t("O BlueHolo já está aberto, mas não respondeu."), file=sys.stderr)
        return 1

    def criar_fonte(ao_mudar):
        if cenario:
            return FonteSimulada(ao_mudar, cenario=cenario)
        return FonteSistema(ao_mudar)

    nucleo = Nucleo(criar_fonte)
    configuracoes = Configuracoes(None if cenario else caminho_padrao())
    temporaria = tempfile.TemporaryDirectory() if cenario else None
    pasta = Path(temporaria.name) if temporaria else pasta_de_modelos_padrao()
    avisos = Avisos(configuracoes, nucleo.notificar)
    nucleo.estado_mudou.connect(lambda estado: avisos.verificar(estado.dispositivos))
    inicio = InicioAutomatico(pasta / "blueholo.desktop" if cenario else None)
    ponte = Ponte(nucleo, configuracoes, pasta, inicio)
    sobreposicoes = Sobreposicoes(ponte, configuracoes)
    busca = PonteDaBusca(nucleo, ponte)
    janelas = Janelas(ponte, sobreposicoes, busca)

    aplicativo.setQuitOnLastWindowClosed(False)
    bandeja = Bandeja(ponte)
    bandeja.abrir.connect(janelas.mostrar)
    bandeja.sair.connect(aplicativo.quit)
    bandeja.mostrar()
    instancia.pedido_para_mostrar.connect(janelas.mostrar)
    instancia.pedido_para_sair.connect(aplicativo.quit)
    if not na_bandeja:
        janelas.mostrar()

    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, lambda *_: aplicativo.quit())
    despertador = QTimer()
    despertador.timeout.connect(lambda: None)
    despertador.start(500)

    nucleo.iniciar()
    codigo = aplicativo.exec()
    nucleo.fechar()
    instancia.fechar()
    janelas.fechar()
    return codigo
