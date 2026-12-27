import asyncio
import logging

from dbus_fast import BusType, Message, MessageFlag, MessageType, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.errors import DBusError
from dbus_fast.unpack import unpack_variants

from blueholo.bluetooth.registro import ADAPTADOR, DISPOSITIVO, Registro
from blueholo.bluetooth.agente import AGENTE, Agente
from blueholo.dominio.erros import ErroDeBluetooth
from blueholo.idioma import t

BLUEZ = "org.bluez"
UPOWER = "org.freedesktop.UPower"
UPOWER_CAMINHO = "/org/freedesktop/UPower"
UPOWER_DISPOSITIVO = "org.freedesktop.UPower.Device"
DBUS = "org.freedesktop.DBus"
DBUS_CAMINHO = "/org/freedesktop/DBus"
OBJETOS = "org.freedesktop.DBus.ObjectManager"
PROPRIEDADES = "org.freedesktop.DBus.Properties"

LIMITE_DE_RESPOSTA = 10
LIMITE_DE_CONEXAO = 30
LIMITE_DE_PAREAMENTO = 90

SEM_RESPOSTA = "O dispositivo não respondeu. Verifique se está ligado e por perto."
OCUPADO = "Já existe uma conexão em andamento."
DESLIGADO = "O Bluetooth está desligado."
MENSAGENS_POR_ERRO = {
    "org.bluez.Error.NotReady": DESLIGADO,
    "org.bluez.Error.InProgress": OCUPADO,
    "org.bluez.Error.Blocked": "O Bluetooth está bloqueado. Verifique o modo avião.",
    "org.bluez.Error.AuthenticationFailed": "O código não conferiu ou foi recusado.",
    "org.bluez.Error.AuthenticationCanceled": "O pareamento foi cancelado.",
    "org.bluez.Error.AuthenticationRejected": "O dispositivo recusou o pareamento.",
    "org.bluez.Error.AuthenticationTimeout": "O código não foi confirmado a tempo.",
    "org.freedesktop.DBus.Error.ServiceUnknown": "O serviço de Bluetooth está parado.",
    "org.freedesktop.DBus.Error.NameHasNoOwner": "O serviço de Bluetooth está parado.",
    "org.freedesktop.DBus.Error.UnknownObject": "O dispositivo não está mais disponível.",
}
MENSAGENS_POR_DETALHE = {
    "page timeout": SEM_RESPOSTA,
    "page-timeout": SEM_RESPOSTA,
    "host is down": SEM_RESPOSTA,
    "busy": OCUPADO,
    "not-powered": DESLIGADO,
    "profile-unavailable": "Nenhum serviço compatível respondeu.",
    "refused": "O dispositivo recusou a conexão.",
}

REGRAS = (
    f"type='signal',sender='{BLUEZ}',interface='{OBJETOS}'",
    f"type='signal',sender='{BLUEZ}',interface='{PROPRIEDADES}'",
    f"type='signal',sender='{UPOWER}',interface='{PROPRIEDADES}'",
    f"type='signal',sender='{UPOWER}',interface='{UPOWER}'",
    f"type='signal',sender='{DBUS}',member='NameOwnerChanged',arg0='{BLUEZ}'",
    f"type='signal',sender='{DBUS}',member='NameOwnerChanged',arg0='{UPOWER}'",
)

registro_de_log = logging.getLogger(__name__)


def traduzir(erro):
    if erro.type in MENSAGENS_POR_ERRO:
        return MENSAGENS_POR_ERRO[erro.type]
    for trecho, mensagem in MENSAGENS_POR_DETALHE.items():
        if trecho in erro.text.lower():
            return mensagem
    return t("Detalhe do sistema: {detalhe}", detalhe=erro.text)


class FonteSistema:
    def __init__(
        self,
        ao_mudar,
        endereco_do_barramento=None,
        limite_de_conexao=LIMITE_DE_CONEXAO,
    ):
        self._limite_de_conexao = limite_de_conexao
        self._ao_mudar = ao_mudar
        self._endereco = endereco_do_barramento
        self._registro = Registro()
        self._fila = asyncio.Queue()
        self._barramento = None
        self._tarefa = None
        self._estado = None
        self._agente = None

    async def iniciar(self):
        self._barramento = await MessageBus(
            bus_address=self._endereco, bus_type=BusType.SYSTEM
        ).connect()
        self._barramento.add_message_handler(self._receber)
        for regra in REGRAS:
            await self._chamar(DBUS, DBUS_CAMINHO, DBUS, "AddMatch", "s", [regra])
        await self._carregar_bluez()
        await self._carregar_upower()
        self._publicar()
        self._tarefa = asyncio.create_task(self._processar())

    async def fechar(self):
        if self._tarefa:
            self._tarefa.cancel()
            await asyncio.gather(self._tarefa, return_exceptions=True)
        if self._barramento:
            self._barramento.disconnect()

    async def conectar(self, caminho):
        try:
            await self._operar(
                caminho, "Connect", "org.bluez.Error.AlreadyConnected"
            )
        except TimeoutError:
            await self._cancelar_conexao(caminho)
            raise ErroDeBluetooth(SEM_RESPOSTA) from None

    async def desconectar(self, caminho):
        try:
            await self._operar(caminho, "Disconnect", "org.bluez.Error.NotConnected")
        except TimeoutError:
            raise ErroDeBluetooth("O dispositivo não respondeu.") from None

    async def ligar(self):
        adaptador = self._registro.adaptador()
        if adaptador is None:
            raise ErroDeBluetooth("Nenhum adaptador Bluetooth encontrado.")
        try:
            await self._chamar(
                BLUEZ,
                adaptador,
                PROPRIEDADES,
                "Set",
                "ssv",
                [ADAPTADOR, "Powered", Variant("b", True)],
            )
        except DBusError as erro:
            raise ErroDeBluetooth(traduzir(erro)) from erro
        except TimeoutError:
            raise ErroDeBluetooth("O adaptador não respondeu.") from None

    async def iniciar_busca(self):
        await self._chamar_adaptador("StartDiscovery", "org.bluez.Error.InProgress")
        self._registro.iniciar_busca()
        self._publicar()

    async def parar_busca(self):
        self._registro.parar_busca()
        await self._chamar_adaptador("StopDiscovery", "org.bluez.Error.Failed")

    def limpar_busca(self):
        self._registro.limpar_busca()
        self._publicar()

    async def _chamar_adaptador(self, membro, erro_aceito):
        adaptador = self._registro.adaptador()
        if adaptador is None:
            raise ErroDeBluetooth("Nenhum adaptador Bluetooth encontrado.")
        try:
            await self._chamar(BLUEZ, adaptador, ADAPTADOR, membro)
        except DBusError as erro:
            if erro.type != erro_aceito:
                raise ErroDeBluetooth(traduzir(erro)) from erro
        except TimeoutError:
            raise ErroDeBluetooth("O adaptador não respondeu.") from None

    async def parear(self, caminho, perguntar):
        try:
            (dono,) = await self._chamar(
                DBUS, DBUS_CAMINHO, DBUS, "GetNameOwner", "s", [BLUEZ]
            )
            self._agente = Agente(self._barramento, dono, caminho, perguntar)
            await self._chamar_agentes("RegisterAgent", "os", [AGENTE, "KeyboardDisplay"])
            await self._chamar(
                BLUEZ, caminho, DISPOSITIVO, "Pair", limite=LIMITE_DE_PAREAMENTO
            )
        except DBusError as erro:
            if erro.type != "org.bluez.Error.AlreadyExists":
                raise ErroDeBluetooth(traduzir(erro)) from erro
        except TimeoutError:
            await self.cancelar_pareamento(caminho)
            raise ErroDeBluetooth(SEM_RESPOSTA) from None
        finally:
            await self._encerrar_agente()
        await self._confiar(caminho)

    async def cancelar_pareamento(self, caminho):
        try:
            await self._chamar(BLUEZ, caminho, DISPOSITIVO, "CancelPairing")
        except (DBusError, TimeoutError) as erro:
            registro_de_log.info("Pareamento não cancelado: %s", erro)

    async def _encerrar_agente(self):
        if self._agente:
            self._agente.fechar()
            self._agente = None
        try:
            await self._chamar_agentes("UnregisterAgent", "o", [AGENTE])
        except (DBusError, TimeoutError) as erro:
            registro_de_log.info("Agente não removido: %s", erro)

    async def _chamar_agentes(self, membro, assinatura, corpo):
        await self._chamar(
            BLUEZ, "/org/bluez", "org.bluez.AgentManager1", membro, assinatura, corpo
        )

    async def _confiar(self, caminho):
        try:
            await self._chamar(
                BLUEZ,
                caminho,
                PROPRIEDADES,
                "Set",
                "ssv",
                [DISPOSITIVO, "Trusted", Variant("b", True)],
            )
        except (DBusError, TimeoutError) as erro:
            registro_de_log.warning("Dispositivo não marcado como confiável: %s", erro)

    async def _operar(self, caminho, membro, erro_aceito):
        try:
            await self._chamar(
                BLUEZ, caminho, DISPOSITIVO, membro, limite=self._limite_de_conexao
            )
        except DBusError as erro:
            if erro.type != erro_aceito:
                raise ErroDeBluetooth(traduzir(erro)) from erro

    async def _cancelar_conexao(self, caminho):
        try:
            await self._chamar(BLUEZ, caminho, DISPOSITIVO, "Disconnect")
        except (DBusError, TimeoutError) as erro:
            registro_de_log.info("Conexão não cancelada: %s", erro)

    def _receber(self, mensagem):
        if mensagem.message_type is MessageType.SIGNAL:
            self._fila.put_nowait(mensagem)
        elif self._agente and mensagem.message_type is MessageType.METHOD_CALL:
            return self._agente.receber(mensagem)
        return None

    async def _processar(self):
        while True:
            mensagem = await self._fila.get()
            try:
                await self._aplicar(mensagem)
            except Exception:
                registro_de_log.exception("Falha ao tratar %s", mensagem.member)
            self._publicar()

    async def _aplicar(self, mensagem):
        corpo = unpack_variants(mensagem.body)
        if mensagem.member == "NameOwnerChanged":
            await self._servico_mudou(corpo[0], ativo=bool(corpo[2]))
        elif mensagem.member == "InterfacesAdded":
            self._registro.interfaces_adicionadas(*corpo)
        elif mensagem.member == "InterfacesRemoved":
            self._registro.interfaces_removidas(*corpo)
        elif mensagem.member in ("DeviceAdded", "DeviceRemoved"):
            await self._carregar_upower()
        elif mensagem.member == "PropertiesChanged":
            interface, mudancas, invalidadas = corpo
            if interface == UPOWER_DISPOSITIVO:
                self._registro.upower_mudou(mensagem.path, mudancas, invalidadas)
            else:
                self._registro.bluez_mudou(
                    mensagem.path, interface, mudancas, invalidadas
                )

    async def _servico_mudou(self, servico, ativo):
        if servico == BLUEZ:
            if ativo:
                await self._carregar_bluez()
            else:
                self._registro.limpar_bluez()
        elif servico == UPOWER:
            if ativo:
                await self._carregar_upower()
            else:
                self._registro.carregar_upower({})

    async def _carregar_bluez(self):
        try:
            corpo = await self._chamar(BLUEZ, "/", OBJETOS, "GetManagedObjects")
        except (DBusError, TimeoutError) as erro:
            registro_de_log.info("BlueZ indisponível: %s", erro)
            self._registro.limpar_bluez()
            return
        self._registro.carregar_bluez(corpo[0])

    async def _carregar_upower(self):
        dispositivos = {}
        try:
            corpo = await self._chamar(
                UPOWER, UPOWER_CAMINHO, UPOWER, "EnumerateDevices"
            )
        except (DBusError, TimeoutError) as erro:
            registro_de_log.info("UPower indisponível: %s", erro)
            corpo = [[]]
        for caminho in corpo[0]:
            try:
                props = await self._chamar(
                    UPOWER, caminho, PROPRIEDADES, "GetAll", "s", [UPOWER_DISPOSITIVO]
                )
            except (DBusError, TimeoutError) as erro:
                registro_de_log.info("UPower não leu %s: %s", caminho, erro)
                continue
            dispositivos[caminho] = props[0]
        self._registro.carregar_upower(dispositivos)

    async def _chamar(
        self,
        destino,
        caminho,
        interface,
        membro,
        assinatura="",
        corpo=(),
        limite=LIMITE_DE_RESPOSTA,
    ):
        resposta = await asyncio.wait_for(
            self._barramento.call(
                Message(
                    destination=destino,
                    path=caminho,
                    interface=interface,
                    member=membro,
                    signature=assinatura,
                    body=list(corpo),
                    flags=MessageFlag.NO_AUTOSTART,
                )
            ),
            limite,
        )
        if resposta.message_type is MessageType.ERROR:
            detalhe = resposta.body[0] if resposta.body else resposta.error_name
            raise DBusError(resposta.error_name, str(detalhe))
        return unpack_variants(resposta.body)

    def _publicar(self):
        estado = self._registro.estado()
        if estado != self._estado:
            self._estado = estado
            self._ao_mudar(estado)
