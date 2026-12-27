import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
LANCADOR = RAIZ / "blueholo.sh"
ARQUIVO = "blueholo.desktop"
DESATIVADO = ("X-GNOME-Autostart-enabled=false", "Hidden=true")


def caminho_do_inicio_automatico():
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "autostart" / ARQUIVO


def _citar(caminho):
    texto = str(caminho)
    for caractere in ("\\", '"', "`", "$"):
        texto = texto.replace(caractere, "\\" + caractere)
    return '"' + texto.replace("\\", "\\\\") + '"'


def conteudo(na_bandeja=False, lancador=LANCADOR):
    linhas = [
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        "Name=BlueHolo",
        "GenericName=Bateria Bluetooth",
        "GenericName[en]=Bluetooth battery",
        "Comment=Bateria e conexões dos dispositivos Bluetooth",
        "Comment[en]=Battery and connections of your Bluetooth devices",
        f"Exec={_citar(lancador)}{' --bandeja' if na_bandeja else ''}",
        "Icon=blueholo",
        "Terminal=false",
        "Categories=Utility;",
        "Keywords=bluetooth;bateria;fone;controle;",
        "Keywords[en]=bluetooth;battery;headphones;controller;",
        "StartupWMClass=blueholo",
    ]
    if na_bandeja:
        linhas.append("X-GNOME-Autostart-Delay=5")
    return "\n".join(linhas) + "\n"


class InicioAutomatico:
    def __init__(self, caminho=None):
        self._caminho = caminho or caminho_do_inicio_automatico()

    @property
    def ligado(self):
        try:
            linhas = self._caminho.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            return False
        return not any(linha.strip() in DESATIVADO for linha in linhas)

    def definir(self, ligado):
        if ligado:
            self._caminho.parent.mkdir(parents=True, exist_ok=True)
            self._caminho.write_text(conteudo(na_bandeja=True), encoding="utf-8")
        else:
            self._caminho.unlink(missing_ok=True)


def instalar(destinos):
    for destino in map(Path, destinos):
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(conteudo(), encoding="utf-8")
        destino.chmod(0o755)
    inicio = InicioAutomatico()
    if inicio.ligado:
        inicio.definir(True)


if __name__ == "__main__":
    instalar(sys.argv[1:])
