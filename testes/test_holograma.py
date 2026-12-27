import json
import struct

import numpy as np
import pytest
from PySide6.QtGui import QImage

from blueholo.dominio.dispositivo import Tipo
from blueholo.holograma import catalogo
from blueholo.holograma.malha import ErroDeModelo, carregar_malha, montar_malha

CUBO = [
    [(0, 0, 0), (0, 1, 0), (1, 1, 0)], [(0, 0, 0), (1, 1, 0), (1, 0, 0)],
    [(0, 0, 1), (1, 1, 1), (0, 1, 1)], [(0, 0, 1), (1, 0, 1), (1, 1, 1)],
    [(0, 0, 0), (0, 0, 1), (0, 1, 1)], [(0, 0, 0), (0, 1, 1), (0, 1, 0)],
    [(1, 0, 0), (1, 1, 1), (1, 0, 1)], [(1, 0, 0), (1, 1, 0), (1, 1, 1)],
    [(0, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 0, 0), (1, 0, 0), (1, 0, 1)],
    [(0, 1, 0), (0, 1, 1), (1, 1, 1)], [(0, 1, 0), (1, 1, 1), (1, 1, 0)],
]


def glb(documento, binario=b""):
    texto = json.dumps(documento).encode()
    texto += b" " * (-len(texto) % 4)
    return (
        struct.pack("<4sII", b"glTF", 2, 28 + len(texto) + len(binario))
        + struct.pack("<I4s", len(texto), b"JSON") + texto
        + struct.pack("<I4s", len(binario), b"BIN\0") + binario
    )


def documento(**mudancas):
    return {
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": 36}],
        "bufferViews": [{"buffer": 0, "byteLength": 36}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}
        ],
        **mudancas,
    }


TRIANGULO = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], "<f4").tobytes()


def test_cubo_mostra_so_as_doze_arestas():
    malha = montar_malha(np.array(CUBO, float))
    assert len(malha.superficie) == 36
    assert len(malha.arestas) == 24


@pytest.mark.parametrize("tipo", Tipo)
def test_modelos_padrao_carregam_e_cabem_na_cena(tipo):
    modelo = catalogo.modelo_padrao(tipo)
    with open(modelo["caminho"], "rb") as arquivo:
        malha = carregar_malha(arquivo.read())
    pontos = malha.superficie[:, :3]
    assert np.hypot(pontos[:, 0], pontos[:, 2]).max() <= 1.001
    assert np.abs(pontos[:, 1]).max() <= 1.001
    assert len(malha.arestas)


@pytest.mark.parametrize(
    ("conteudo", "mensagem"),
    [
        (b"", "não é um GLB"),
        (b"glTF", "danificado"),
        (glb(documento(), TRIANGULO[:20]), "danificado"),
        (glb(documento(nodes=[{"children": [0]}], scenes=[{"nodes": [0]}])), "hierarquia"),
        (glb(documento(nodes=[])), "não tem malha"),
        (glb(documento(extensionsRequired=["KHR_draco_mesh_compression"])), "compressão"),
        (glb(documento(buffers=[{"uri": "x.bin"}]), TRIANGULO), "externos"),
        (glb(documento(accessors=[{"count": 10**9}])), "mil triângulos"),
        (glb(documento(), np.full(9, np.nan, "<f4").tobytes()), "inválidas"),
        (glb(documento(), bytes(36)), "superfície"),
        (glb([]), "danificado"),
    ],
)
def test_recusa_glb_invalido(conteudo, mensagem):
    with pytest.raises(ErroDeModelo, match=mensagem):
        carregar_malha(conteudo)


def test_importa_png_e_glb(tmp_path):
    destino = tmp_path / "dados"
    imagem = tmp_path / "meu fone.PNG"
    QImage(200, 100, QImage.Format.Format_ARGB32).save(str(imagem), "PNG")
    modelo = catalogo.modelo_proprio(destino / catalogo.importar(imagem, destino))
    assert (modelo["formato"], modelo["largura"], modelo["altura"]) == ("png", 1, 0.5)

    malha = tmp_path / "a.glb"
    malha.write_bytes(glb(documento(), TRIANGULO))
    nome = catalogo.importar(malha, destino)
    malha.unlink()
    assert catalogo.modelo_proprio(destino / nome)["formato"] == "glb"


def test_recusa_png_falso_e_outros_formatos(tmp_path):
    falso = tmp_path / "falso.png"
    falso.write_bytes(b"texto")
    with pytest.raises(ErroDeModelo, match="danificado"):
        catalogo.importar(falso, tmp_path / "dados")
    outro = tmp_path / "foto.jpg"
    outro.write_bytes(b"texto")
    with pytest.raises(ErroDeModelo, match="PNG ou GLB"):
        catalogo.importar(outro, tmp_path / "dados")
    assert not (tmp_path / "dados").exists()
