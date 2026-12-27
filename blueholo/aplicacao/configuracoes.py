import json
import logging
import os
from pathlib import Path

registro_de_log = logging.getLogger(__name__)


def caminho_padrao():
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "blueholo" / "configuracoes.json"


def pasta_de_modelos_padrao():
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "blueholo-dados" / "modelos"


class Configuracoes:
    def __init__(self, caminho=None):
        self._caminho = caminho
        self._dados = self._ler()

    def _ler(self):
        if self._caminho is None:
            return {}
        try:
            dados = json.loads(self._caminho.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as erro:
            registro_de_log.warning("Configurações ilegíveis: %s", erro)
            return {}
        return dados if isinstance(dados, dict) else {}

    @property
    def ultimo_dispositivo(self):
        return self._dados.get("ultimo_dispositivo")

    @ultimo_dispositivo.setter
    def ultimo_dispositivo(self, endereco):
        if endereco == self.ultimo_dispositivo:
            return
        self._dados["ultimo_dispositivo"] = endereco
        self._gravar()

    @property
    def idioma(self):
        idioma = self._dados.get("idioma")
        return idioma if isinstance(idioma, str) else None

    @idioma.setter
    def idioma(self, idioma):
        self._dados["idioma"] = idioma
        self._gravar()

    def preferencia(self, endereco, chave):
        return self._dispositivo(endereco).get(chave)

    def definir_preferencia(self, endereco, chave, valor, gravar=True):
        preferencias = dict(self._dispositivo(endereco))
        if valor is None:
            preferencias.pop(chave, None)
        else:
            preferencias[chave] = valor
        self._dados["dispositivos"] = {
            **self._dispositivos(), endereco: preferencias
        }
        if gravar:
            self._gravar()

    def em_uso(self, chave, valor):
        return any(
            isinstance(preferencias, dict) and preferencias.get(chave) == valor
            for preferencias in self._dispositivos().values()
        )

    def _dispositivos(self):
        dispositivos = self._dados.get("dispositivos")
        return dispositivos if isinstance(dispositivos, dict) else {}

    def _dispositivo(self, endereco):
        preferencias = self._dispositivos().get(endereco)
        return preferencias if isinstance(preferencias, dict) else {}

    def _gravar(self):
        if self._caminho is None:
            return
        temporario = self._caminho.with_suffix(".tmp")
        try:
            self._caminho.parent.mkdir(parents=True, exist_ok=True)
            temporario.write_text(
                json.dumps(self._dados, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporario.replace(self._caminho)
        except OSError as erro:
            registro_de_log.warning("Configurações não salvas: %s", erro)
