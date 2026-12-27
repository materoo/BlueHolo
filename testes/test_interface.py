import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import pytest
from PySide6.QtCore import (
    QDeadlineTimer,
    QEvent,
    QEventLoop,
    QObject,
    QPoint,
    Qt,
    QUrl,
    qInstallMessageHandler,
)
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from blueholo import idioma
from blueholo.aplicacao.atalhos import InicioAutomatico
from blueholo.aplicacao.configuracoes import Configuracoes
from blueholo.bluetooth.simulado import CENARIOS, FonteSimulada
from blueholo.interface.bandeja import Bandeja
from blueholo.interface.busca import PonteDaBusca
from blueholo.interface.instancia import MOSTRAR, SAIR, InstanciaUnica
from blueholo.interface.janelas import Janelas
from blueholo.interface.lista import Lista
from blueholo.interface.nucleo import Nucleo
from blueholo.interface.ponte import Ponte
from blueholo.interface.sobreposicoes import ALTURA, LARGURA, Sobreposicoes


@pytest.fixture(scope="session")
def aplicativo():
    yield QApplication.instance() or QApplication([])


@pytest.fixture
def montar(aplicativo, tmp_path):
    nucleos = []

    def criar(cenario="normal"):
        nucleo = Nucleo(
            lambda ao_mudar: FonteSimulada(ao_mudar, intervalo=0.02, cenario=cenario)
        )
        nucleos.append(nucleo)
        ponte = Ponte(nucleo, Configuracoes(), tmp_path / "modelos", InicioAutomatico(tmp_path / "blueholo.desktop"))
        nucleo.iniciar()
        esperar(lambda: ponte.situacao != "carregando")
        return ponte

    yield criar
    for nucleo in nucleos:
        nucleo.fechar()


@pytest.fixture
def abrir_janelas():
    abertas = []

    def criar(ponte):
        sobreposicoes = Sobreposicoes(ponte, ponte._configuracoes)
        janelas = Janelas(ponte, sobreposicoes, PonteDaBusca(ponte._nucleo, ponte))
        abertas.append(janelas)
        return janelas, sobreposicoes

    yield criar
    for janelas in abertas:
        janelas.fechar()
        QGuiApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def janelas_flutuantes():
    return [
        j
        for j in QGuiApplication.allWindows()
        if j.objectName() == "sobreposicao" and j.isVisible()
    ]


def esperar(condicao):
    prazo = QDeadlineTimer(5000)
    while not condicao():
        assert not prazo.hasExpired()
        QGuiApplication.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 20)


def por_nome(ponte, nome):
    return next(d for d in ponte.dispositivos if d["nome"] == nome)


def test_troca_muda_o_destaque(montar):
    ponte = montar()
    assert ponte.destaque["nome"] == "Buds simulado"
    ponte.trocarPara(por_nome(ponte, "Headset simulado")["caminho"])
    esperar(lambda: ponte.mensagem)
    assert ponte.sucesso
    assert ponte.destaque["nome"] == "Headset simulado"
    assert not por_nome(ponte, "Buds simulado")["conectado"]


def test_falha_oferece_repeticao(montar):
    ponte = montar()
    ponte.conectar(por_nome(ponte, "Aparelho simulado")["caminho"])
    esperar(lambda: ponte.ocupado)
    assert por_nome(ponte, "Aparelho simulado")["status"] == "Conectando…"
    esperar(lambda: ponte.mensagem)
    assert ponte.podeRepetir
    assert por_nome(ponte, "Aparelho simulado")["status"] == "Falhou, desconectado"
    ponte.dispensarMensagem()
    assert por_nome(ponte, "Aparelho simulado")["status"] == "Desconectado"


def test_destaque_escolhido_so_vale_para_conectado(montar):
    ponte = montar()
    ponte.destacar(por_nome(ponte, "Teclado simulado")["caminho"])
    assert ponte.destaque["nome"] == "Buds simulado"
    ponte.destacar(por_nome(ponte, "Mouse simulado")["caminho"])
    assert ponte.destaque["nome"] == "Mouse simulado"
    assert ponte.destaque["textoBateria"] == "não disponível"


def test_liga_o_bluetooth(montar):
    ponte = montar("desligado")
    assert ponte.situacao == "desligado"
    ponte.ligar()
    esperar(lambda: ponte.situacao == "ligado")


@pytest.mark.parametrize("cenario", CENARIOS)
def test_janela_carrega_sem_avisos(montar, abrir_janelas, cenario):
    ponte = montar(cenario)
    avisos = []
    qInstallMessageHandler(lambda tipo, contexto, texto: avisos.append(texto))
    try:
        janelas, sobreposicoes = abrir_janelas(ponte)
        janelas.mostrar()
        for dispositivo in ponte.dispositivos:
            sobreposicoes.ligar(dispositivo["caminho"], True)
            sobreposicoes.ajustar(dispositivo["caminho"])
            QGuiApplication.processEvents()
            sobreposicoes.cancelarAjuste()
        ponte.mudou.emit()
        QGuiApplication.processEvents()
    finally:
        qInstallMessageHandler(None)
    assert [a for a in avisos if ".qml" in a] == []


def test_atualizacao_preserva_a_rolagem(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    lista = janelas.principal.findChild(QObject, "lista")
    esperar(lambda: lista.property("contentHeight") > lista.property("height"))
    limite = lista.property("contentHeight") - lista.property("height")
    assert limite > 60
    lista.setProperty("contentY", 60)
    ponte.conectar(por_nome(ponte, "Headset simulado")["caminho"])
    esperar(lambda: ponte.mensagem)
    QGuiApplication.processEvents()
    assert lista.property("contentY") == 60


def test_troca_de_idioma_na_hora(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    esperar(lambda: ponte.situacao == "ligado")
    bandeja = Bandeja(ponte)
    botao = janelas.principal.findChild(QObject, "procurar")
    assert botao.property("text") == "Procurar dispositivos"
    ponte.definirIdioma("en")
    try:
        esperar(lambda: botao.property("text") == "Search for devices")
        assert ponte.destaque["status"] == "Connected"
        assert "Earbuds" in [tipo["nome"] for tipo in ponte.tipos]
        assert [a.text() for a in bandeja._menu.actions()] == ["Open", "", "Quit"]
        assert ponte._configuracoes.idioma == "en"
    finally:
        ponte.definirIdioma("pt")
    esperar(lambda: botao.property("text") == "Procurar dispositivos")
    assert ponte.destaque["status"] == "Conectado"
    assert idioma.atual() == "pt"


def test_holograma_se_materializa_e_troca(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    painel = janelas.principal.findChild(QObject, "destaque")
    esperar(lambda: painel.property("revelacao") == 1)
    outro = por_nome(ponte, "Controle simulado")["caminho"]
    ponte.destacar(outro)
    esperar(lambda: painel.property("revelacao") == 0)
    esperar(lambda: painel.property("revelacao") == 1)
    assert painel.property("exibido")["caminho"] == outro


def test_procurar_parear_e_voltar_para_a_lista(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    busca = janelas._busca
    esperar(lambda: ponte.situacao == "ligado")
    janelas.principal.setProperty("buscando", True)
    esperar(lambda: busca.quantidade == 4)
    assert busca.semNome == 1
    busca.mostrarSemNome = True
    assert busca.quantidade == 5
    busca.parear("/simulado/novo/1")
    esperar(lambda: busca.pedido)
    assert busca.pedido["codigo"] == "482913"
    busca.confirmar()
    esperar(lambda: not janelas.principal.property("buscando"))
    assert por_nome(ponte, "Celular novo")["conectado"]
    esperar(lambda: busca.quantidade == 0 and not busca.ativa)


def test_cancelar_o_codigo_mantem_a_busca_aberta(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    busca = janelas._busca
    esperar(lambda: ponte.situacao == "ligado")
    janelas.principal.setProperty("buscando", True)
    esperar(lambda: busca.quantidade == 4)
    busca.parear("/simulado/novo/4")
    esperar(lambda: busca.pedido)
    assert not busca.codigoValido("")
    assert busca.codigoValido("0000")
    busca.cancelar()
    esperar(lambda: ponte.mensagem)
    assert not ponte.sucesso
    assert busca.pedido is None
    assert janelas.principal.property("buscando")


def test_esconder_a_janela_encerra_a_busca(montar, abrir_janelas):
    ponte = montar()
    janelas, _ = abrir_janelas(ponte)
    janelas.mostrar()
    esperar(lambda: ponte.situacao == "ligado")
    janelas.principal.setProperty("buscando", True)
    esperar(lambda: janelas._busca.ativa)
    janelas.principal.hide()
    esperar(lambda: not janelas._busca.ativa)


def test_lista_so_muda_o_necessario():
    lista = Lista()
    eventos = []
    lista.rowsInserted.connect(lambda *_: eventos.append("entrou"))
    lista.rowsRemoved.connect(lambda *_: eventos.append("saiu"))
    lista.rowsMoved.connect(lambda *_: eventos.append("moveu"))
    lista.dataChanged.connect(lambda *_: eventos.append("mudou"))
    a, b, c = ({"caminho": nome, "v": 0} for nome in "abc")
    lista.sincronizar([a, b])
    assert eventos == ["entrou", "entrou"]
    eventos.clear()
    lista.sincronizar([a, b])
    assert eventos == []
    lista.sincronizar([c, {**b, "v": 1}])
    assert eventos == ["saiu", "entrou", "mudou"]
    eventos.clear()
    lista.sincronizar([{**b, "v": 1}, c])
    assert eventos == ["moveu"]


def test_tipo_manual_prevalece_e_volta_ao_automatico(montar):
    ponte = montar()
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    ponte.definirTipo(caminho, "HEADSET")
    assert por_nome(ponte, "Buds simulado")["tipo"] == "Headset"
    ponte.definirTipo(caminho, "")
    assert por_nome(ponte, "Buds simulado")["tipo"] == "Fones pequenos"


def test_modelo_proprio_por_dispositivo(montar, tmp_path):
    ponte = montar()
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    imagem = tmp_path / "fone.png"
    QImage(64, 64, QImage.Format.Format_ARGB32).save(str(imagem))
    ponte.associarModelo(caminho, QUrl.fromLocalFile(str(imagem)))
    assert por_nome(ponte, "Buds simulado")["modelo"]["formato"] == "png"
    assert not por_nome(ponte, "Mouse simulado")["modeloProprio"]

    imagem.write_bytes(b"quebrado")
    ponte.associarModelo(caminho, QUrl.fromLocalFile(str(imagem)))
    assert "mantido" in ponte.erroDeModelo
    assert por_nome(ponte, "Buds simulado")["modeloProprio"]

    ponte.removerModelo(caminho)
    assert not por_nome(ponte, "Buds simulado")["modeloProprio"]
    assert list((tmp_path / "modelos").iterdir()) == []


def test_janela_principal_so_e_criada_ao_mostrar(montar, abrir_janelas):
    janelas, _ = abrir_janelas(montar())
    assert janelas.principal is None
    janelas.mostrar()
    principal = janelas.principal
    assert principal.isVisible()
    principal.close()
    assert not principal.isVisible()
    janelas.mostrar()
    assert janelas.principal is principal
    assert principal.isVisible()


def test_sobreposicao_acompanha_a_conexao(montar, abrir_janelas):
    ponte = montar()
    _, sobreposicoes = abrir_janelas(ponte)
    assert janelas_flutuantes() == []
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    sobreposicoes.ligar(caminho, True)
    QGuiApplication.processEvents()
    (janela,) = janelas_flutuantes()
    assert janela.flags() & Qt.WindowType.WindowTransparentForInput
    assert janela.flags() & Qt.WindowType.WindowStaysOnTopHint
    assert (janela.width(), janela.height()) == (LARGURA, ALTURA)

    ponte.desconectar(caminho)
    esperar(lambda: ponte.mensagem)
    esperar(lambda: janelas_flutuantes() == [])
    ponte.conectar(caminho)
    esperar(lambda: ponte.sucesso and len(janelas_flutuantes()) == 1)


def test_ajuste_salva_ou_cancela_a_posicao(montar, abrir_janelas):
    ponte = montar()
    _, sobreposicoes = abrir_janelas(ponte)
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    sobreposicoes.ligar(caminho, True)
    inicial = sobreposicoes.todas[0]

    sobreposicoes.ajustar(caminho)
    assert not sobreposicoes.todas[0]["aberta"]
    assert [j.isVisible() for j in QGuiApplication.allWindows() if j.objectName() == "ajuste"] == [True]
    sobreposicoes.cancelarAjuste()
    assert sobreposicoes.todas[0]["x"] == inicial["x"]

    sobreposicoes.ajustar(caminho)
    sobreposicoes.salvarPosicao(100, 200)
    assert (sobreposicoes.todas[0]["x"], sobreposicoes.todas[0]["y"]) == (100, 200)


def test_opacidade_tem_minimo_visivel(montar, abrir_janelas):
    ponte = montar()
    _, sobreposicoes = abrir_janelas(ponte)
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    sobreposicoes.definirOpacidade(caminho, 0.0, True)
    assert sobreposicoes.todas[0]["opacidade"] == 0.2


def test_bandeja_resume_os_conectados(montar):
    bandeja = Bandeja(montar())
    assert "Buds simulado: 71%" in bandeja.texto()
    assert "Mouse simulado: não disponível" in bandeja.texto()
    assert "Teclado" not in bandeja.texto()


def test_segunda_instancia_pede_para_mostrar(aplicativo):
    nome = f"blueholo-teste-{os.getpid()}"
    primeira, segunda = InstanciaUnica(nome), InstanciaUnica(nome)
    pedidos = []
    primeira.pedido_para_mostrar.connect(lambda: pedidos.append(1))
    assert primeira.assumir()
    assert not segunda.assumir()
    assert segunda.pedir(MOSTRAR)
    esperar(lambda: pedidos)
    saidas = []
    primeira.pedido_para_sair.connect(lambda: saidas.append(1))
    assert segunda.pedir(SAIR)
    esperar(lambda: saidas)
    primeira.fechar()
    assert segunda.assumir()
    segunda.fechar()


def test_arrastar_move_e_encaixa_no_canto(montar, abrir_janelas):
    ponte = montar()
    _, sobreposicoes = abrir_janelas(ponte)
    caminho = por_nome(ponte, "Buds simulado")["caminho"]
    sobreposicoes.ligar(caminho, True)
    sobreposicoes.ajustar(caminho)
    QGuiApplication.processEvents()
    ajuste = next(
        j for j in QGuiApplication.allWindows() if j.objectName() == "ajuste"
    )
    dados = sobreposicoes.emAjuste
    inicio = QPoint(dados["x"] + 20, dados["y"] + 20)
    botao = Qt.MouseButton.LeftButton
    QTest.mousePress(ajuste, botao, Qt.KeyboardModifier.NoModifier, inicio)
    QTest.mouseMove(ajuste, QPoint(300, 300))
    QTest.mouseMove(ajuste, QPoint(40, 45))
    QTest.mouseRelease(ajuste, botao, Qt.KeyboardModifier.NoModifier, QPoint(40, 45))
    centro = QPoint(ajuste.width() // 2, ajuste.height() // 2)
    QTest.mouseClick(
        ajuste, botao, Qt.KeyboardModifier.NoModifier, centro + QPoint(-60, 25)
    )
    esperar(lambda: sobreposicoes.emAjuste is None)
    final = sobreposicoes.todas[0]
    assert (final["x"], final["y"]) == (12, 12)
