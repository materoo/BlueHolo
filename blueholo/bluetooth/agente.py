import asyncio
import logging

from dbus_fast import Message

from blueholo.dominio.pareamento import Pedido

AGENTE = "/br/blueholo/agente"
INTERFACE = "org.bluez.Agent1"
RECUSADO = "org.bluez.Error.Rejected"
CANCELADO = "org.bluez.Error.Canceled"

registro_de_log = logging.getLogger(__name__)


class Agente:
    def __init__(self, barramento, dono, dispositivo, perguntar):
        self._barramento = barramento
        self._dono = dono
        self._dispositivo = dispositivo
        self._perguntar = perguntar
        self._tarefas = set()

    def receber(self, mensagem):
        if mensagem.path != AGENTE or mensagem.interface != INTERFACE:
            return None
        if mensagem.sender != self._dono:
            return Message.new_error(mensagem, RECUSADO, "Remetente desconhecido")
        if mensagem.member in ("Release", "Cancel"):
            self.fechar()
            return Message.new_method_return(mensagem)
        if not mensagem.body or mensagem.body[0] != self._dispositivo:
            return Message.new_error(mensagem, RECUSADO, "Dispositivo inesperado")
        tarefa = asyncio.create_task(self._atender(mensagem))
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._tarefas.discard)
        return True

    def fechar(self):
        for tarefa in self._tarefas:
            tarefa.cancel()

    async def _atender(self, mensagem):
        try:
            resposta = await self._responder(mensagem)
        except asyncio.CancelledError:
            resposta = Message.new_error(mensagem, CANCELADO, "Cancelado")
        except Exception:
            registro_de_log.exception("Falha no pareamento")
            resposta = Message.new_error(mensagem, RECUSADO, "Falha interna")
        self._barramento.send(resposta)

    async def _responder(self, mensagem):
        membro, corpo = mensagem.member, mensagem.body
        if membro == "AuthorizeService":
            return Message.new_method_return(mensagem)
        if membro == "DisplayPinCode":
            await self._perguntar(Pedido("mostrar", corpo[1]))
            return Message.new_method_return(mensagem)
        if membro == "DisplayPasskey":
            if corpo[2] == 0:
                await self._perguntar(Pedido("mostrar", f"{corpo[1]:06d}"))
            return Message.new_method_return(mensagem)
        if membro in ("RequestConfirmation", "RequestAuthorization"):
            codigo = f"{corpo[1]:06d}" if membro == "RequestConfirmation" else ""
            if await self._perguntar(Pedido("confirmar", codigo)):
                return Message.new_method_return(mensagem)
        elif membro in ("RequestPinCode", "RequestPasskey"):
            numerico = membro == "RequestPasskey"
            codigo = await self._perguntar(Pedido("digitar", numerico=numerico))
            if codigo and numerico:
                return Message.new_method_return(mensagem, "u", [int(codigo)])
            if codigo:
                return Message.new_method_return(mensagem, "s", [codigo])
        return Message.new_error(mensagem, RECUSADO, "Recusado")
