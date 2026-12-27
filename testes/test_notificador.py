from dbus_fast import Message, MessageType
from dbus_fast.aio import MessageBus

from blueholo.interface.notificador import Notificador
from testes.test_sistema import barramento

__all__ = ["barramento"]


async def test_envia_notificacao_com_nome_escapado(barramento):
    recebidas = []
    servidor = await MessageBus(bus_address=barramento).connect()

    def responder(mensagem):
        if mensagem.message_type is MessageType.METHOD_CALL and mensagem.member == "Notify":
            recebidas.append(mensagem.body)
            return Message.new_method_return(mensagem, "u", [1])
        return None

    servidor.add_message_handler(responder)
    await servidor.request_name("org.freedesktop.Notifications")
    await Notificador(barramento).enviar("Bateria baixa", "<b>Fone</b> está com 20%.")
    servidor.disconnect()
    assert recebidas[0][3] == "Bateria baixa"
    assert recebidas[0][4] == "&lt;b&gt;Fone&lt;/b&gt; está com 20%."


async def test_falha_ao_notificar_nao_derruba_o_app(barramento):
    await Notificador(barramento).enviar("Bateria baixa", "Fone")
