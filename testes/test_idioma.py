import ast
import re
from pathlib import Path
from string import Formatter

import pytest

from blueholo import idioma
from blueholo.bluetooth.simulado import APARELHOS, POR_PERTO
from blueholo.bluetooth.sistema import (
    MENSAGENS_POR_DETALHE,
    MENSAGENS_POR_ERRO,
    SEM_RESPOSTA,
)
from blueholo.dominio.dispositivo import Tipo
from blueholo.dominio.erros import ErroDeBluetooth
from blueholo.holograma import catalogo
from blueholo.ingles import TEXTOS
from blueholo.interface.ponte import STATUS_DA_OPERACAO

PACOTE = Path(idioma.__file__).parent
CHAMADAS = ("t", "ErroDeBluetooth", "ErroDeModelo")
NEUTROS = {"BlueHolo", "BlueHolo sobreposição"}


@pytest.fixture
def ingles():
    idioma.definir("en")
    yield
    idioma.definir("pt")


def textos_do_python():
    for arquivo in PACOTE.rglob("*.py"):
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
            if (
                isinstance(no, ast.Call)
                and isinstance(no.func, ast.Name)
                and no.func.id in CHAMADAS
                and no.args
                and isinstance(no.args[0], ast.Constant)
            ):
                yield no.args[0].value


def textos_do_qml():
    for arquivo in (PACOTE / "qml").glob("*.qml"):
        for texto in re.findall(r'qsTr\("((?:[^"\\]|\\.)*)"\)', arquivo.read_text()):
            yield texto.replace("\\n", "\n")


def textos_de_dados():
    yield from (tipo.value for tipo in Tipo)
    yield from MENSAGENS_POR_ERRO.values()
    yield from MENSAGENS_POR_DETALHE.values()
    yield SEM_RESPOSTA
    yield from STATUS_DA_OPERACAO.values()
    yield from (aparelho[0] for aparelho in APARELHOS)
    yield from (aparelho[0] for aparelho in POR_PERTO if aparelho[0])


def test_todo_texto_tem_traducao_e_nenhuma_sobra():
    usados = {*textos_do_python(), *textos_do_qml(), *textos_de_dados()}
    assert usados - TEXTOS.keys() == set()
    creditos = {c[chave] for c in catalogo.creditos() for chave in ("titulo", "autor")}
    assert TEXTOS.keys() - usados - creditos == set()


def test_nenhum_texto_visivel_do_qml_ficou_fora():
    for arquivo in (PACOTE / "qml").glob("*.qml"):
        for linha in arquivo.read_text().splitlines():
            if re.match(r"\s*(text|titulo|title|Accessible\.name|ToolTip\.text):", linha):
                literais = re.findall(r'(qsTr\()?"((?:[^"\\]|\\.)*)"', linha)
                soltos = [s for traduzido, s in literais if not traduzido]
                soltos = [
                    s
                    for s in soltos
                    if re.search(r"[a-zà-ú]{3,}", s)
                    and s not in NEUTROS
                    and "://" not in s
                    and not re.search(rf'[!=]== "{re.escape(s)}"', linha)
                ]
                assert soltos == [], arquivo.name


def campos(texto):
    nomes = {nome for _, nome, _, _ in Formatter().parse(texto) if nome}
    return nomes | set(re.findall(r"%\d", texto))


def test_traducoes_mantem_os_mesmos_campos():
    for portugues, ingles in TEXTOS.items():
        assert campos(portugues) == campos(ingles), portugues


def test_traduz_erros_e_preserva_chaves_no_nome(ingles):
    erro = ErroDeBluetooth("O Bluetooth está desligado.")
    texto = idioma.t("Não foi possível conectar {nome}. {erro}", nome="{x}", erro=erro)
    assert texto == "Couldn't connect {x}. Bluetooth is off."


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [("pt_BR.UTF-8", "pt"), ("en_US.UTF-8", "en"), ("C.UTF-8", "pt"), ("", "pt")],
)
def test_idioma_do_sistema(monkeypatch, valor, esperado):
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LC_MESSAGES", raising=False)
    monkeypatch.setenv("LANG", valor)
    assert idioma.do_sistema() == esperado
