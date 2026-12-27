import asyncio
import html
import logging

from dbus_fast import BusType, Message, MessageType, Variant
from dbus_fast.aio import MessageBus

from blueholo.interface.recursos import ICONE

SERVICO = "org.freedesktop.Notifications"
CAMINHO = "/org/freedesktop/Notifications"
LIMITE_DE_RESPOSTA = 5

registro_de_log = logging.getLogger(__name__)


class Notificador:
    def __init__(self, endereco_do_barramento=None):
        self._endereco = endereco_do_barramento

    async def enviar(self, titulo, texto):
        barramento = None
        try:
            async with asyncio.timeout(LIMITE_DE_RESPOSTA):
                barramento = await MessageBus(
                    bus_address=self._endereco, bus_type=BusType.SESSION
                ).connect()
                resposta = await barramento.call(self._mensagem(titulo, texto))
            if resposta.message_type is MessageType.ERROR:
                registro_de_log.warning("Aviso não exibido: %s", resposta.body)
        except Exception as erro:
            registro_de_log.warning("Aviso não exibido: %s", erro)
        finally:
            if barramento:
                barramento.disconnect()

    @staticmethod
    def _mensagem(titulo, texto):
        return Message(
            destination=SERVICO,
            path=CAMINHO,
            interface=SERVICO,
            member="Notify",
            signature="susssasa{sv}i",
            body=[
                "BlueHolo",
                0,
                str(ICONE),
                titulo,
                html.escape(texto, quote=False),
                [],
                {
                    "urgency": Variant("y", 1),
                    "desktop-entry": Variant("s", "blueholo"),
                },
                -1,
            ],
        )
