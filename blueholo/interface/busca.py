import hashlib

from PySide6.QtCore import Property, QObject, Signal, Slot

from blueholo.holograma import catalogo, miniatura
from blueholo.idioma import t
from blueholo.interface.lista import Lista

TAMANHO_DO_PIN = 16
MAIOR_CODIGO = 999_999


class PonteDaBusca(QObject):
    mudou = Signal()
    pareado = Signal()

    def __init__(self, nucleo, ponte, parent=None):
        super().__init__(parent)
        self._nucleo = nucleo
        self._ponte = ponte
        self._encontrados = ()
        self._estado = None
        self._pedido = None
        self._pareando = None
        self._mostrar_sem_nome = False
        self._lista = Lista(self)
        ponte.idiomaMudou.connect(self._atualizar)
        nucleo.estado_mudou.connect(self._receber_estado)
        nucleo.busca_mudou.connect(self._receber_busca)
        nucleo.pedido_mudou.connect(self._receber_pedido)
        nucleo.operacao_mudou.connect(self._receber_operacao)
        nucleo.operacao_terminou.connect(self._receber_resultado)

    @Slot(object)
    def _receber_estado(self, estado):
        if estado.encontrados != self._encontrados:
            self._encontrados = estado.encontrados
            self._atualizar()

    @Slot(object)
    def _receber_busca(self, estado):
        self._estado = estado
        self.mudou.emit()

    @Slot(object)
    def _receber_pedido(self, pedido):
        self._pedido = pedido
        self.mudou.emit()

    @Slot(object)
    def _receber_operacao(self, operacao):
        if operacao and operacao.acao == "pareando":
            self._pareando = self._por_caminho(operacao.caminho)
        self._atualizar()

    @Slot(object)
    def _receber_resultado(self, resultado):
        pareando, self._pareando = self._pareando, None
        self._atualizar()
        if pareando and resultado.sucesso:
            self.pareado.emit()

    def _por_caminho(self, caminho):
        return next((e for e in self._encontrados if e.caminho == caminho), None)

    def _atualizar(self):
        self._lista.sincronizar(
            [
                self._descrever(e)
                for e in self._encontrados
                if e.nome or self._mostrar_sem_nome
            ]
        )
        self.mudou.emit()

    def _descrever(self, encontrado):
        semente = hashlib.sha256(encontrado.endereco.encode()).digest()
        return {
            "caminho": encontrado.caminho,
            "nome": encontrado.nome or t("Sem nome ({endereco})", endereco=encontrado.endereco),
            "tipo": t(encontrado.tipo.value),
            "sinal": encontrado.sinal,
            "angulo": int.from_bytes(semente[:2]) % 360,
            "raio": 0.24 + (4 - encontrado.sinal) * 0.18,
            "miniatura": miniatura.endereco(catalogo.modelo_padrao(encontrado.tipo)),
            "emOperacao": self._pareando is not None
            and self._pareando.caminho == encontrado.caminho,
        }

    @Property(QObject, constant=True)
    def lista(self):
        return self._lista

    @Property(int, notify=mudou)
    def quantidade(self):
        return self._lista.rowCount()

    @Property(int, notify=mudou)
    def semNome(self):
        return sum(not e.nome for e in self._encontrados)

    @Property(bool, notify=mudou)
    def mostrarSemNome(self):
        return self._mostrar_sem_nome

    @mostrarSemNome.setter
    def mostrarSemNome(self, valor):
        self._mostrar_sem_nome = valor
        self._atualizar()

    @Property(bool, notify=mudou)
    def ativa(self):
        return bool(self._estado and self._estado.ativa)

    @Property(str, notify=mudou)
    def erro(self):
        return self._estado.erro if self._estado else ""

    @Property("QVariant", notify=mudou)
    def pedido(self):
        if self._pedido is None or self._pareando is None:
            return None
        return {
            "tipo": self._pedido.tipo,
            "codigo": self._pedido.codigo,
            "numerico": self._pedido.numerico,
            "nome": self._pareando.nome or self._pareando.endereco,
        }

    @Slot()
    def iniciar(self):
        self._nucleo.procurar(True)

    @Slot()
    def encerrar(self):
        self._nucleo.procurar(False)

    @Slot(str)
    def parear(self, caminho):
        self._ponte.parear(self._por_caminho(caminho))

    @Slot(str, result=bool)
    def codigoValido(self, codigo):
        if self._pedido and self._pedido.numerico:
            return (
                codigo.isascii() and codigo.isdigit() and int(codigo) <= MAIOR_CODIGO
            )
        return codigo.isascii() and 1 <= len(codigo) <= TAMANHO_DO_PIN

    @Slot(str)
    def enviarCodigo(self, codigo):
        if self.codigoValido(codigo):
            self._nucleo.responder(codigo)

    @Slot()
    def confirmar(self):
        self._nucleo.responder(True)

    @Slot()
    def cancelar(self):
        if self._pareando:
            self._nucleo.cancelar_pareamento(self._pareando.caminho)
