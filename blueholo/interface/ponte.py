from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from blueholo import idioma
from blueholo.aplicacao.conexoes import Repeticao
from blueholo.dominio.bateria import nivel_da_bateria
from blueholo.dominio.dispositivo import Tipo
from blueholo.holograma import catalogo, miniatura
from blueholo.holograma.malha import ErroDeModelo
from blueholo.idioma import t
from blueholo.interface.lista import Lista

STATUS_DA_OPERACAO = {
    "conectando": "Conectando…",
    "desconectando": "Desconectando…",
    "pareando": "Pareando…",
}


class Ponte(QObject):
    mudou = Signal()
    idiomaMudou = Signal()

    def __init__(self, nucleo, configuracoes, pasta_de_modelos, inicio, parent=None):
        super().__init__(parent)
        self._nucleo = nucleo
        self._configuracoes = configuracoes
        self._pasta_de_modelos = pasta_de_modelos
        self._inicio = inicio
        self._erro_de_inicio = ""
        self._erro_de_modelo = ""
        self._estado = None
        self._operacao = None
        self._resultado = None
        self._lista = Lista(self)
        self.mudou.connect(self._atualizar_lista)
        nucleo.estado_mudou.connect(self._receber_estado)
        nucleo.operacao_mudou.connect(self._receber_operacao)
        nucleo.operacao_terminou.connect(self._receber_resultado)

    @Slot(object)
    def _receber_estado(self, estado):
        anterior, self._estado = self._estado, estado
        if anterior and replace(estado, encontrados=()) == replace(
            anterior, encontrados=()
        ):
            return
        conectado = self._em_destaque()
        if conectado and not self._configuracoes.ultimo_dispositivo:
            self._configuracoes.ultimo_dispositivo = conectado.endereco
        self.mudou.emit()

    @Slot(object)
    def _receber_operacao(self, operacao):
        self._operacao = operacao
        if operacao:
            self._resultado = None
        self.mudou.emit()

    @Slot(object)
    def _receber_resultado(self, resultado):
        self._resultado = resultado
        if resultado.conectado:
            self._configuracoes.ultimo_dispositivo = resultado.conectado.endereco
        self.mudou.emit()

    def _atualizar_lista(self):
        self._lista.sincronizar(self.dispositivos)

    def _dispositivos(self):
        return self._estado.dispositivos if self._estado else ()

    def _por_caminho(self, caminho):
        return next((d for d in self._dispositivos() if d.caminho == caminho), None)

    def _ultimo(self):
        endereco = self._configuracoes.ultimo_dispositivo
        return next((d for d in self._dispositivos() if d.endereco == endereco), None)

    def _em_destaque(self):
        ultimo = self._ultimo()
        if ultimo and ultimo.conectado:
            return ultimo
        return next((d for d in self._dispositivos() if d.conectado), None)

    def _tipo_manual(self, dispositivo):
        nome = self._configuracoes.preferencia(dispositivo.endereco, "tipo")
        return Tipo.__members__.get(nome) if isinstance(nome, str) else None

    def _modelo_proprio(self, dispositivo):
        nome = self._configuracoes.preferencia(dispositivo.endereco, "modelo")
        if not isinstance(nome, str):
            return None
        return catalogo.modelo_proprio(self._pasta_de_modelos / Path(nome).name)

    def _descrever(self, dispositivo):
        if dispositivo is None:
            return None
        operacao = self._operacao
        em_operacao = bool(operacao and operacao.caminho == dispositivo.caminho)
        falhou = bool(
            self._resultado and dispositivo.caminho in self._resultado.falhas
        )
        if em_operacao:
            status = t(STATUS_DA_OPERACAO[operacao.acao])
        elif falhou:
            status = (
                t("Falhou, conectado")
                if dispositivo.conectado
                else t("Falhou, desconectado")
            )
        else:
            status = t("Conectado") if dispositivo.conectado else t("Desconectado")
        bateria = dispositivo.bateria
        tipo_manual = self._tipo_manual(dispositivo)
        tipo = tipo_manual or dispositivo.tipo
        proprio = self._modelo_proprio(dispositivo)
        modelo = proprio or catalogo.modelo_padrao(tipo)
        return {
            "caminho": dispositivo.caminho,
            "endereco": dispositivo.endereco,
            "nome": dispositivo.nome,
            "tipo": t(tipo.value),
            "tipoManual": tipo_manual.name if tipo_manual else "",
            "modelo": modelo,
            "miniatura": miniatura.endereco(modelo),
            "modeloProprio": proprio is not None,
            "conectado": dispositivo.conectado,
            "emOperacao": em_operacao,
            "falhou": falhou and not em_operacao,
            "status": status,
            "bateria": -1 if bateria is None else bateria,
            "textoBateria": (
                t("não disponível") if bateria is None else f"{bateria}%"
            ),
            "nivel": nivel_da_bateria(bateria).value,
        }

    @Property(str, notify=mudou)
    def situacao(self):
        if self._estado is None:
            return "carregando"
        if not self._estado.servico_ativo:
            return "parado"
        if not self._estado.adaptador_presente:
            return "sem_adaptador"
        return "ligado" if self._estado.ligado else "desligado"

    @Property("QVariantList", notify=mudou)
    def dispositivos(self):
        return [self._descrever(d) for d in self._dispositivos()]

    @Property(QObject, constant=True)
    def lista(self):
        return self._lista

    @Property("QVariant", notify=mudou)
    def destaque(self):
        return self._descrever(self._em_destaque())

    @Property("QVariant", notify=mudou)
    def ultimo(self):
        return self._descrever(self._ultimo())

    @Property(bool, notify=mudou)
    def ocupado(self):
        return self._operacao is not None

    @Property(str, notify=mudou)
    def mensagem(self):
        return self._resultado.mensagem if self._resultado else ""

    @Property(bool, notify=mudou)
    def sucesso(self):
        return bool(self._resultado and self._resultado.sucesso)

    @Property(bool, notify=mudou)
    def podeRepetir(self):
        return bool(self._resultado and self._resultado.repeticao)

    def _executar(self, acao, *dispositivos):
        if self._operacao is None and None not in dispositivos:
            self._nucleo.executar(Repeticao(acao, dispositivos))

    @Slot(str)
    def conectar(self, caminho):
        self._executar("conectar", self._por_caminho(caminho))

    @Slot(str)
    def desconectar(self, caminho):
        self._executar("desconectar", self._por_caminho(caminho))

    @Slot(str)
    def trocarPara(self, caminho):
        self._executar("trocar", self._em_destaque(), self._por_caminho(caminho))

    def parear(self, encontrado):
        self._executar("parear", encontrado)

    @Slot()
    def ligar(self):
        self._executar("ligar")

    @Slot()
    def repetir(self):
        if self._resultado and self._resultado.repeticao and not self._operacao:
            self._nucleo.executar(self._resultado.repeticao)

    @Slot()
    def dispensarMensagem(self):
        self._resultado = None
        self.mudou.emit()

    @Slot(str)
    def destacar(self, caminho):
        dispositivo = self._por_caminho(caminho)
        if dispositivo and dispositivo.conectado:
            self._configuracoes.ultimo_dispositivo = dispositivo.endereco
            self.mudou.emit()

    @Property("QVariantList", notify=idiomaMudou)
    def tipos(self):
        return [{"chave": tipo.name, "nome": t(tipo.value)} for tipo in Tipo]

    @Property("QVariantList", notify=idiomaMudou)
    def creditos(self):
        return [
            {**c, "titulo": t(c["titulo"]), "autor": t(c["autor"])}
            for c in catalogo.creditos()
        ]

    @Property("QVariantList", constant=True)
    def idiomas(self):
        return [{"chave": c, "nome": n} for c, n in idioma.IDIOMAS.items()]

    @Property(str, notify=idiomaMudou)
    def idioma(self):
        return idioma.atual()

    @Slot(str)
    def definirIdioma(self, chave):
        if chave not in idioma.IDIOMAS or chave == idioma.atual():
            return
        idioma.definir(chave)
        self._configuracoes.idioma = chave
        self._resultado = None
        self._erro_de_modelo = ""
        self._erro_de_inicio = ""
        self.idiomaMudou.emit()
        self.mudou.emit()

    @Property(str, notify=mudou)
    def erroDeModelo(self):
        return self._erro_de_modelo

    @Slot(str, str)
    def definirTipo(self, caminho, chave):
        dispositivo = self._por_caminho(caminho)
        if dispositivo and (not chave or chave in Tipo.__members__):
            self._configuracoes.definir_preferencia(
                dispositivo.endereco, "tipo", chave or None
            )
            self.mudou.emit()

    @Slot(str, QUrl)
    def associarModelo(self, caminho, arquivo):
        dispositivo = self._por_caminho(caminho)
        if dispositivo is None:
            return
        try:
            nome = catalogo.importar(Path(arquivo.toLocalFile()), self._pasta_de_modelos)
        except ErroDeModelo as erro:
            self._erro_de_modelo = t("{erro} O modelo atual foi mantido.", erro=erro)
        else:
            self._trocar_modelo(dispositivo, nome)
        self.mudou.emit()

    @Slot(str)
    def removerModelo(self, caminho):
        dispositivo = self._por_caminho(caminho)
        if dispositivo:
            self._trocar_modelo(dispositivo, None)
            self.mudou.emit()

    @Slot()
    def dispensarErroDeModelo(self):
        self._erro_de_modelo = ""
        self.mudou.emit()

    def _trocar_modelo(self, dispositivo, nome):
        self._erro_de_modelo = ""
        anterior = self._configuracoes.preferencia(dispositivo.endereco, "modelo")
        self._configuracoes.definir_preferencia(dispositivo.endereco, "modelo", nome)
        if isinstance(anterior, str) and not self._configuracoes.em_uso(
            "modelo", anterior
        ):
            (self._pasta_de_modelos / Path(anterior).name).unlink(missing_ok=True)
            catalogo.modelo_proprio.cache_clear()

    @Property(bool, notify=mudou)
    def iniciaComOSistema(self):
        return self._inicio.ligado

    @Property(str, notify=mudou)
    def erroDeInicio(self):
        return self._erro_de_inicio

    @Slot(bool)
    def definirInicioComOSistema(self, ligado):
        try:
            self._inicio.definir(ligado)
            self._erro_de_inicio = ""
        except OSError as erro:
            self._erro_de_inicio = t(
                "Não foi possível salvar a opção: {erro}.", erro=erro.strerror
            )
        self.mudou.emit()
