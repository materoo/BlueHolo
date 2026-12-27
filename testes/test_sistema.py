import asyncio
import subprocess

import pytest
from dbus_fast import Message, MessageType, Variant
from dbus_fast.aio import MessageBus

from blueholo.bluetooth.sistema import FonteSistema
from blueholo.dominio.erros import ErroDeBluetooth

ADAPTADOR = "/org/bluez/hci0"
FONE = "/org/bluez/hci0/dev_AA"
FONE_UPOWER = "/org/freedesktop/UPower/devices/headset_dev_AA"


@pytest.fixture
def barramento():
    processo = subprocess.Popen(
        ["dbus-daemon", "--session", "--nofork", "--print-address"],
        stdout=subprocess.PIPE,
        text=True,
    )
    yield processo.stdout.readline().strip()
    processo.terminate()
    processo.wait()
    processo.stdout.close()


class ServicoFalso:
    def __init__(self, endereco, nome):
        self.endereco = endereco
        self.nome = nome
        self.conectado = False
        self.porcentagem_upower = 64.0
        self.chamadas = []
        self.erros = {}
        self.sem_resposta = set()

    async def abrir(self):
        self.bus = await MessageBus(bus_address=self.endereco).connect()
        self.bus.add_message_handler(self.responder)
        await self.bus.request_name(self.nome)

    def responder(self, mensagem):
        if mensagem.message_type is not MessageType.METHOD_CALL:
            return None
        if mensagem.path in (FONE, ADAPTADOR):
            self.chamadas.append(mensagem.member)
        if mensagem.member in self.sem_resposta:
            return True
        if mensagem.member in self.erros:
            return Message.new_error(mensagem, *self.erros[mensagem.member])
        if mensagem.member in ("Connect", "Disconnect", "Set"):
            return Message.new_method_return(mensagem)
        if mensagem.member == "GetManagedObjects":
            objetos = {
                ADAPTADOR: {"org.bluez.Adapter1": {"Powered": Variant("b", True)}},
                FONE: {
                    "org.bluez.Device1": {
                        "Address": Variant("s", "AA"),
                        "Alias": Variant("s", "Buds FE"),
                        "Icon": Variant("s", "audio-headset"),
                        "Paired": Variant("b", True),
                        "Connected": Variant("b", self.conectado),
                    }
                },
            }
            return Message.new_method_return(
                mensagem, "a{oa{sa{sv}}}", [objetos]
            )
        if mensagem.member == "EnumerateDevices":
            return Message.new_method_return(mensagem, "ao", [[FONE_UPOWER]])
        if mensagem.member == "GetAll":
            props = {
                "NativePath": Variant("s", FONE),
                "Percentage": Variant("d", self.porcentagem_upower),
                "State": Variant("u", 0),
                "IsPresent": Variant("b", True),
                "BatteryLevel": Variant("u", 1),
            }
            return Message.new_method_return(mensagem, "a{sv}", [props])
        return None

    async def sinal(self, caminho, interface, membro, assinatura, corpo):
        await self.bus.send(
            Message.new_signal(caminho, interface, membro, assinatura, corpo)
        )

    async def propriedades(self, caminho, interface, mudancas):
        await self.sinal(
            caminho,
            "org.freedesktop.DBus.Properties",
            "PropertiesChanged",
            "sa{sv}as",
            [interface, mudancas, []],
        )


class Observador:
    def __init__(self):
        self.estado = None
        self.mudou = asyncio.Event()

    def receber(self, estado):
        self.estado = estado
        self.mudou.set()

    async def esperar(self, condicao):
        async with asyncio.timeout(3):
            while not condicao(self.estado):
                self.mudou.clear()
                await self.mudou.wait()


async def test_acompanha_conexao_e_bateria_por_sinais(barramento):
    bluez = ServicoFalso(barramento, "org.bluez")
    await bluez.abrir()
    observador = Observador()
    fonte = FonteSistema(observador.receber, barramento)
    await fonte.iniciar()
    assert not observador.estado.dispositivos[0].conectado

    await bluez.propriedades(
        FONE, "org.bluez.Device1", {"Connected": Variant("b", True)}
    )
    await observador.esperar(lambda e: e.dispositivos[0].conectado)
    assert observador.estado.dispositivos[0].bateria is None

    await bluez.sinal(
        "/",
        "org.freedesktop.DBus.ObjectManager",
        "InterfacesAdded",
        "oa{sa{sv}}",
        [FONE, {"org.bluez.Battery1": {"Percentage": Variant("y", 71)}}],
    )
    await observador.esperar(lambda e: e.dispositivos[0].bateria == 71)

    await bluez.propriedades(
        FONE, "org.bluez.Battery1", {"Percentage": Variant("y", 70)}
    )
    await observador.esperar(lambda e: e.dispositivos[0].bateria == 70)

    await bluez.propriedades(
        ADAPTADOR, "org.bluez.Adapter1", {"Powered": Variant("b", False)}
    )
    await observador.esperar(lambda e: not e.ligado)
    await fonte.fechar()
    bluez.bus.disconnect()


async def test_recupera_quando_o_bluez_para_e_volta(barramento):
    observador = Observador()
    fonte = FonteSistema(observador.receber, barramento)
    await fonte.iniciar()
    assert not observador.estado.servico_ativo

    bluez = ServicoFalso(barramento, "org.bluez")
    await bluez.abrir()
    await observador.esperar(lambda e: e.servico_ativo)

    bluez.bus.disconnect()
    await observador.esperar(lambda e: not e.servico_ativo)
    assert observador.estado.dispositivos == ()
    await fonte.fechar()


async def test_upower_e_segunda_fonte(barramento):
    bluez = ServicoFalso(barramento, "org.bluez")
    bluez.conectado = True
    await bluez.abrir()
    upower = ServicoFalso(barramento, "org.freedesktop.UPower")
    upower.porcentagem_upower = 0.0
    await upower.abrir()
    observador = Observador()
    fonte = FonteSistema(observador.receber, barramento)
    await fonte.iniciar()
    assert observador.estado.dispositivos[0].bateria is None

    await upower.propriedades(
        FONE_UPOWER,
        "org.freedesktop.UPower.Device",
        {"Percentage": Variant("d", 64.0)},
    )
    await observador.esperar(lambda e: e.dispositivos[0].bateria == 64)

    upower.bus.disconnect()
    await observador.esperar(lambda e: e.dispositivos[0].bateria is None)
    await fonte.fechar()
    bluez.bus.disconnect()


@pytest.fixture
async def ligacao(barramento):
    bluez = ServicoFalso(barramento, "org.bluez")
    await bluez.abrir()
    fonte = FonteSistema(lambda _: None, barramento, limite_de_conexao=0.1)
    await fonte.iniciar()
    yield bluez, fonte
    await fonte.fechar()
    bluez.bus.disconnect()


async def test_envia_operacoes_ao_bluez(ligacao):
    bluez, fonte = ligacao
    await fonte.conectar(FONE)
    await fonte.desconectar(FONE)
    await fonte.ligar()
    assert bluez.chamadas == ["Connect", "Disconnect", "Set"]


async def test_timeout_cancela_a_conexao_pendente(ligacao):
    bluez, fonte = ligacao
    bluez.sem_resposta.add("Connect")
    with pytest.raises(ErroDeBluetooth, match="não respondeu"):
        await fonte.conectar(FONE)
    assert bluez.chamadas == ["Connect", "Disconnect"]


@pytest.mark.parametrize(
    ("nome", "detalhe", "mensagem"),
    [
        ("org.bluez.Error.Failed", "br-connection-page-timeout", "não respondeu"),
        ("org.bluez.Error.NotReady", "Resource Not Ready", "desligado"),
        ("org.bluez.Error.InProgress", "Operation in progress", "em andamento"),
        ("org.bluez.Error.Failed", "outro-erro", "outro-erro"),
    ],
)
async def test_traduz_erros(ligacao, nome, detalhe, mensagem):
    bluez, fonte = ligacao
    bluez.erros["Connect"] = (nome, detalhe)
    with pytest.raises(ErroDeBluetooth, match=mensagem):
        await fonte.conectar(FONE)


async def test_ja_conectado_nao_e_falha(ligacao):
    bluez, fonte = ligacao
    bluez.erros["Connect"] = ("org.bluez.Error.AlreadyConnected", "Already")
    bluez.erros["Disconnect"] = ("org.bluez.Error.NotConnected", "Not")
    await fonte.conectar(FONE)
    await fonte.desconectar(FONE)
