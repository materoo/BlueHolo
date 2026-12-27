import asyncio
import logging
import threading

from PySide6.QtCore import QObject, Signal

from blueholo.aplicacao.busca import Busca, EstadoDaBusca
from blueholo.aplicacao.conexoes import Conexoes
from blueholo.dominio.dispositivo import EstadoBluetooth
from blueholo.idioma import t
from blueholo.interface.notificador import Notificador

registro_de_log = logging.getLogger(__name__)


class Nucleo(QObject):
    estado_mudou = Signal(object)
    operacao_mudou = Signal(object)
    operacao_terminou = Signal(object)
    busca_mudou = Signal(object)
    pedido_mudou = Signal(object)

    def __init__(self, criar_fonte, parent=None):
        super().__init__(parent)
        self._criar_fonte = criar_fonte
        self._laco = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._rodar, daemon=True)
        self._fonte = None
        self._conexoes = None
        self._busca = None
        self._resposta = None
        self._notificador = Notificador()

    def iniciar(self):
        self._thread.start()
        asyncio.run_coroutine_threadsafe(self._preparar(), self._laco)

    def executar(self, repeticao):
        asyncio.run_coroutine_threadsafe(self._executar(repeticao), self._laco)

    def procurar(self, ligar):
        asyncio.run_coroutine_threadsafe(self._procurar(ligar), self._laco)

    def responder(self, valor):
        self._laco.call_soon_threadsafe(self._responder, valor)

    def cancelar_pareamento(self, caminho):
        self.responder(None)
        asyncio.run_coroutine_threadsafe(
            self._fonte.cancelar_pareamento(caminho), self._laco
        )

    def notificar(self, titulo, texto):
        asyncio.run_coroutine_threadsafe(
            self._notificador.enviar(titulo, texto), self._laco
        )

    def fechar(self):
        if not self._thread.is_alive():
            return
        asyncio.run_coroutine_threadsafe(self._encerrar(), self._laco)
        self._thread.join(timeout=3)

    def _rodar(self):
        asyncio.set_event_loop(self._laco)
        self._laco.run_forever()
        self._laco.close()

    async def _preparar(self):
        self._fonte = self._criar_fonte(self.estado_mudou.emit)
        self._busca = Busca(self._fonte, self.busca_mudou.emit)
        self._conexoes = Conexoes(
            self._fonte,
            self.operacao_mudou.emit,
            self.operacao_terminou.emit,
            self._busca,
            self._perguntar,
        )
        try:
            await self._fonte.iniciar()
        except Exception:
            registro_de_log.exception("Falha ao acessar o Bluetooth")
            self.estado_mudou.emit(EstadoBluetooth())

    async def _executar(self, repeticao):
        try:
            await self._conexoes.executar(repeticao)
        finally:
            self.pedido_mudou.emit(None)

    async def _procurar(self, ligar):
        try:
            await (self._busca.iniciar() if ligar else self._busca.encerrar())
        except Exception:
            registro_de_log.exception("Falha inesperada na busca")
            self.busca_mudou.emit(
                EstadoDaBusca(False, t("Ocorreu um erro inesperado."))
            )

    async def _perguntar(self, pedido):
        self.pedido_mudou.emit(pedido)
        if pedido.tipo == "mostrar":
            return True
        self._resposta = self._laco.create_future()
        try:
            return await self._resposta
        finally:
            self._resposta = None
            self.pedido_mudou.emit(None)

    def _responder(self, valor):
        if self._resposta and not self._resposta.done():
            self._resposta.set_result(valor)

    async def _encerrar(self):
        atual = asyncio.current_task()
        pendentes = [t for t in asyncio.all_tasks() if t is not atual]
        for tarefa in pendentes:
            tarefa.cancel()
        await asyncio.gather(*pendentes, return_exceptions=True)
        if self._fonte:
            await self._fonte.fechar()
        self._laco.stop()
