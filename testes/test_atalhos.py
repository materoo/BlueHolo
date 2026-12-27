import subprocess
from pathlib import Path

import pytest
from PySide6.QtCore import QProcess

from blueholo.aplicacao.atalhos import InicioAutomatico, conteudo


@pytest.mark.parametrize(
    "pasta", ["simples", "Área de trabalho", 'as"pas', "cifrão $HOME", "crase `x`"]
)
def test_exec_funciona_com_qualquer_caminho(tmp_path, pasta):
    lancador = tmp_path / pasta / "blueholo.sh"
    lancador.parent.mkdir()
    lancador.write_text('#!/bin/sh\nprintf "%s" "$1" > "$(dirname "$0")/saida"\n')
    lancador.chmod(0o755)
    atalho = tmp_path / "blueholo.desktop"
    atalho.write_text(conteudo(True, lancador), encoding="utf-8")
    subprocess.run(["desktop-file-validate", atalho], check=True)
    subprocess.run(["gio", "launch", atalho], check=True)
    saida = lancador.parent / "saida"
    for _ in range(50):
        if saida.exists() and saida.read_text():
            break
        QProcess.execute("sleep", ["0.05"])
    assert saida.read_text() == "--bandeja"


def test_inicio_automatico_liga_e_desliga(tmp_path):
    caminho = tmp_path / "autostart" / "blueholo.desktop"
    inicio = InicioAutomatico(caminho)
    assert not inicio.ligado
    inicio.definir(True)
    assert inicio.ligado
    assert "--bandeja" in caminho.read_text()
    caminho.write_text(caminho.read_text() + "X-GNOME-Autostart-enabled=false\n")
    assert not inicio.ligado
    inicio.definir(True)
    assert inicio.ligado
    inicio.definir(False)
    assert not Path(caminho).exists()
