import asyncio

import pytest
from dbus_fast import Message, MessageType

from blueholo.aplicacao.busca import Busca
from blueholo.aplicacao.conexoes import Conexoes, Repeticao
from blueholo.bluetooth.agente import AGENTE, INTERFACE
from blueholo.bluetooth.registro import DISPOSITIVO, Registro
from blueholo.bluetooth.simulado import FonteSimulada
from blueholo.bluetooth.sistema import FonteSistema
from blueholo.dominio.erros import ErroDeBluetooth
from blueholo.dominio.pareamento import Pedido
from testes.test_sistema import FONE, ServicoFalso, barramento, ligacao

__all__ = ["barramento", "ligacao"]
NOVO = "/org/bluez/hci0/dev_BB"


def props(**mudancas):
    return {DISPOSITIVO: {"Address": "BB", "Name": "Fone", "Paired": False, **mudancas}}


def test_so_lista_o_que_foi_visto_nesta_busca():
    registro = Registro()
    registro.carregar_bluez({NOVO: props()})
    registro.iniciar_busca()
    assert registro.estado().encontrados == ()
    registro.bluez_mudou(NOVO, DISPOSITIVO, {"RSSI": -50}, [])
    assert registro.estado().encontrados[0].sinal == 4
    registro.parar_busca()
    registro.bluez_mudou(NOVO, DISPOSITIVO, {}, ["RSSI"])
    assert len(registro.estado().encontrados) == 1
    registro.bluez_mudou(NOVO, DISPOSITIVO, {"Paired": True}, [])
    assert registro.estado().encontrados == ()


def test_oscilacao_do_sinal_e_suavizada():
    registro = Registro()
    registro.carregar_bluez({})
    registro.iniciar_busca()
    registro.interfaces_adicionadas(NOVO, props(RSSI=-60))
    estado = registro.estado()
    for rssi in (-52, -64, -54, -66):
        registro.bluez_mudou(NOVO, DISPOSITIVO, {"RSSI": rssi}, [])
        assert registro.estado() == estado
    registro.interfaces_removidas(NOVO, [DISPOSITIVO])
    assert registro.estado().encontrados == ()


async def test_busca_para_sozinha():
    fonte = FonteSimulada(lambda _: None, intervalo=0)
    estados = []
    busca = Busca(fonte, estados.append, duracao=0.02)
    await busca.iniciar()
    await busca.iniciar()
    await asyncio.sleep(0.08)
    assert [e.ativa for e in estados] == [True, False]


async def test_erro_ao_procurar_e_informado():
    class Quebrada:
        async def iniciar_busca(self):
            raise ErroDeBluetooth("O Bluetooth está desligado.")

    estados = []
    await Busca(Quebrada(), estados.append).iniciar()
    assert "desligado" in estados[0].erro


async def parear_simulado(nome, resposta):
    estados, pedidos, resultados = [], [], []
    fonte = FonteSimulada(estados.append, intervalo=0.01)

    async def perguntar(pedido):
        pedidos.append(pedido)
        return resposta

    busca = Busca(fonte, lambda _: None)
    conexoes = Conexoes(fonte, lambda _: None, resultados.append, busca, perguntar)
    await fonte.iniciar()
    await busca.iniciar()
    await asyncio.sleep(0.06)
    novo = next(e for e in estados[-1].encontrados if e.nome == nome)
    await conexoes.executar(Repeticao("parear", (novo,)))
    await fonte.fechar()
    return estados[-1], pedidos, resultados[0]


async def test_pareia_confia_e_conecta():
    estado, pedidos, resultado = await parear_simulado("Celular novo", True)
    assert pedidos == [Pedido("confirmar", "482913")]
    assert resultado.sucesso
    assert next(d for d in estado.dispositivos if d.nome == "Celular novo").conectado
    assert all(e.nome != "Celular novo" for e in estado.encontrados)


async def test_recusar_codigo_nao_pareia():
    estado, _, resultado = await parear_simulado("Celular novo", None)
    assert not resultado.sucesso
    assert "cancelado" in resultado.mensagem
    assert all(d.nome != "Celular novo" for d in estado.dispositivos)


class BluezComAgente(ServicoFalso):
    pedido = None

    def responder(self, mensagem):
        if mensagem.message_type is MessageType.METHOD_CALL:
            if mensagem.member in ("RegisterAgent", "UnregisterAgent"):
                self.chamadas.append(mensagem.member)
                self.cliente = mensagem.sender
                return Message.new_method_return(mensagem)
            if mensagem.member == "Pair":
                self.tarefa = asyncio.create_task(self.parear(mensagem))
                return True
            if mensagem.member in ("StartDiscovery", "StopDiscovery"):
                self.chamadas.append(mensagem.member)
                return Message.new_method_return(mensagem)
        return super().responder(mensagem)

    async def perguntar(self, membro, assinatura, corpo, bus=None):
        return await (bus or self.bus).call(
            Message(
                destination=self.cliente,
                path=AGENTE,
                interface=INTERFACE,
                member=membro,
                signature=assinatura,
                body=corpo,
            )
        )

    async def parear(self, mensagem):
        self.resposta = await self.perguntar(*self.pedido)
        if self.resposta.message_type is MessageType.ERROR:
            retorno = Message.new_error(
                mensagem, "org.bluez.Error.AuthenticationFailed", "x"
            )
        else:
            retorno = Message.new_method_return(mensagem)
        await self.bus.send(retorno)


@pytest.fixture
async def pareamento(barramento):
    bluez = BluezComAgente(barramento, "org.bluez")
    await bluez.abrir()
    fonte = FonteSistema(lambda _: None, barramento)
    await fonte.iniciar()
    yield bluez, fonte
    await fonte.fechar()
    bluez.bus.disconnect()


@pytest.mark.parametrize(
    ("pedido", "esperado", "resposta", "corpo"),
    [
        (("RequestConfirmation", "ou", [FONE, 42]), Pedido("confirmar", "000042"), True, []),
        (("RequestPinCode", "o", [FONE]), Pedido("digitar"), "0000", ["0000"]),
        (("RequestPasskey", "o", [FONE]), Pedido("digitar", numerico=True), "012345", [12345]),
        (("DisplayPasskey", "ouq", [FONE, 7, 0]), Pedido("mostrar", "000007"), True, []),
    ],
)
async def test_agente_responde_ao_bluez(pareamento, pedido, esperado, resposta, corpo):
    bluez, fonte = pareamento
    bluez.pedido = pedido
    recebidos = []

    async def perguntar(p):
        recebidos.append(p)
        return resposta

    await fonte.parear(FONE, perguntar)
    assert recebidos == [esperado]
    assert bluez.resposta.body == corpo
    assert bluez.chamadas == ["RegisterAgent", "UnregisterAgent", "Set"]


async def test_agente_recusa_codigo_e_outro_dispositivo(pareamento):
    bluez, fonte = pareamento

    async def recusar(_):
        return None

    async def aceitar(_):
        return True

    for alvo, perguntar in ((FONE, recusar), (NOVO, aceitar)):
        bluez.pedido = ("RequestConfirmation", "ou", [alvo, 1])
        with pytest.raises(ErroDeBluetooth, match="recusado"):
            await fonte.parear(FONE, perguntar)
    assert "Set" not in bluez.chamadas


async def test_agente_ignora_quem_nao_e_o_bluez(pareamento, barramento):
    bluez, fonte = pareamento
    intruso = ServicoFalso(barramento, "br.intruso")
    await intruso.abrir()
    respostas = []

    async def perguntar(_):
        respostas.append(
            await bluez.perguntar(
                "RequestConfirmation", "ou", [FONE, 1], intruso.bus
            )
        )
        return True

    bluez.pedido = ("RequestConfirmation", "ou", [FONE, 1])
    await fonte.parear(FONE, perguntar)
    assert respostas[0].message_type is MessageType.ERROR
    intruso.bus.disconnect()


async def test_busca_usa_o_adaptador(pareamento):
    bluez, fonte = pareamento
    await fonte.iniciar_busca()
    await fonte.parar_busca()
    assert bluez.chamadas == ["StartDiscovery", "StopDiscovery"]
