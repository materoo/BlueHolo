import json
import struct
from dataclasses import dataclass

import numpy as np

from blueholo.dominio.erros import ErroTraduzido
from blueholo.idioma import t

LIMITE_DE_TRIANGULOS = 200_000
LIMITE_DE_NIVEIS = 64
TRIANGULOS = 4
COSSENO_SUAVE = np.cos(np.radians(40))
COSSENO_ARESTA = np.cos(np.radians(28))

TIPOS_NUMERICOS = {
    5120: np.dtype("i1"),
    5121: np.dtype("u1"),
    5122: np.dtype("<i2"),
    5123: np.dtype("<u2"),
    5125: np.dtype("<u4"),
    5126: np.dtype("<f4"),
}
COMPONENTES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class ErroDeModelo(ErroTraduzido):
    pass


@dataclass(frozen=True)
class Malha:
    superficie: np.ndarray
    arestas: np.ndarray


def carregar_malha(conteudo):
    try:
        triangulos = _ler_glb(conteudo)
    except ErroDeModelo:
        raise
    except (
        AttributeError,
        IndexError,
        KeyError,
        TypeError,
        ValueError,
        struct.error,
    ) as erro:
        raise ErroDeModelo("O arquivo GLB está danificado ou incompleto.") from erro
    return montar_malha(triangulos)


def montar_malha(triangulos):
    if not np.isfinite(triangulos).all():
        raise ErroDeModelo("O modelo tem coordenadas inválidas.")
    triangulos = _normalizar(triangulos.astype(np.float64))
    normais = np.cross(
        triangulos[:, 1] - triangulos[:, 0], triangulos[:, 2] - triangulos[:, 0]
    )
    areas = np.linalg.norm(normais, axis=1)
    validos = areas > 1e-10
    if not validos.any():
        raise ErroDeModelo("O modelo não tem superfície visível.")
    triangulos = triangulos[validos]
    normais = normais[validos]
    unitarias = normais / areas[validos][:, None]
    _, indices = np.unique(
        np.round(triangulos.reshape(-1, 3), 4), axis=0, return_inverse=True
    )
    indices = indices.reshape(-1, 3)
    superficie = np.concatenate(
        [triangulos, _suavizar(indices, normais, unitarias)], axis=2
    )
    return Malha(
        superficie.reshape(-1, 6).astype(np.float32),
        _extrair_arestas(triangulos, indices, unitarias).astype(np.float32),
    )


def _normalizar(triangulos):
    pontos = triangulos.reshape(-1, 3)
    minimo, maximo = pontos.min(axis=0), pontos.max(axis=0)
    centrados = triangulos - (minimo + maximo) / 2
    raio = np.hypot(centrados[..., 0], centrados[..., 2]).max()
    tamanho = max(raio, (maximo[1] - minimo[1]) / 2)
    if tamanho <= 0:
        raise ErroDeModelo("O modelo não tem superfície visível.")
    return centrados / tamanho


def _suavizar(indices, normais, unitarias):
    somas = np.zeros((indices.max() + 1, 3))
    for canto in range(3):
        np.add.at(somas, indices[:, canto], normais)
    tamanhos = np.linalg.norm(somas, axis=1, keepdims=True)
    medias = (somas / np.where(tamanhos > 0, tamanhos, 1))[indices]
    faces = np.repeat(unitarias[:, None, :], 3, axis=1)
    suave = (medias * faces).sum(axis=2, keepdims=True) > COSSENO_SUAVE
    return np.where(suave, medias, faces)


def _extrair_arestas(triangulos, indices, unitarias):
    quantidade = len(indices)
    pares = np.concatenate([indices[:, [0, 1]], indices[:, [1, 2]], indices[:, [2, 0]]])
    pontos = np.concatenate(
        [triangulos[:, [0, 1]], triangulos[:, [1, 2]], triangulos[:, [2, 0]]]
    )
    faces = np.tile(np.arange(quantidade), 3)
    _, primeiros, grupos, contagens = np.unique(
        np.sort(pares, axis=1),
        axis=0,
        return_index=True,
        return_inverse=True,
        return_counts=True,
    )
    grupos = grupos.reshape(-1)
    referencias = unitarias[faces[primeiros]][grupos]
    cossenos = np.abs((referencias * unitarias[faces]).sum(axis=1))
    menores = np.ones(len(primeiros))
    np.minimum.at(menores, grupos, cossenos)
    escolhidas = (contagens == 1) | (menores < COSSENO_ARESTA)
    return pontos[primeiros[escolhidas]].reshape(-1, 3)


def _ler_glb(conteudo):
    if conteudo[:4] != b"glTF":
        raise ErroDeModelo("O arquivo não é um GLB válido.")
    versao, _ = struct.unpack_from("<II", conteudo, 4)
    if versao != 2:
        raise ErroDeModelo("Só há suporte a GLB da versão 2.")
    documento, binario = None, b""
    posicao = 12
    while posicao + 8 <= len(conteudo):
        tamanho, tipo = struct.unpack_from("<I4s", conteudo, posicao)
        trecho = conteudo[posicao + 8 : posicao + 8 + tamanho]
        if tipo == b"JSON":
            documento = json.loads(trecho)
        elif tipo == b"BIN\0":
            binario = trecho
        posicao += 8 + tamanho
    exigidas = set(documento.get("extensionsRequired", ()))
    if exigidas & {"KHR_draco_mesh_compression", "EXT_meshopt_compression"}:
        raise ErroDeModelo("O GLB usa compressão, que não tem suporte.")
    return _Leitor(documento, binario).triangulos()


class _Leitor:
    def __init__(self, documento, binario):
        self._documento = documento
        self._binario = binario
        self._partes = []
        self._total = 0

    def triangulos(self):
        cenas = self._documento.get("scenes")
        nos = self._documento.get("nodes", [])
        if cenas:
            raizes = cenas[self._documento.get("scene", 0)].get("nodes", [])
        else:
            filhos = {f for no in nos for f in no.get("children", ())}
            raizes = [i for i in range(len(nos)) if i not in filhos]
        for raiz in raizes:
            self._visitar(raiz, np.eye(4), 0)
        if not self._partes:
            raise ErroDeModelo("O GLB não tem malha de triângulos.")
        return np.concatenate(self._partes)

    def _visitar(self, indice, transformacao, nivel):
        if nivel > LIMITE_DE_NIVEIS:
            raise ErroDeModelo("O GLB tem uma hierarquia inválida.")
        no = self._documento["nodes"][indice]
        transformacao = transformacao @ _matriz(no)
        if "mesh" in no:
            for primitiva in self._documento["meshes"][no["mesh"]]["primitives"]:
                self._adicionar(primitiva, transformacao)
        for filho in no.get("children", ()):
            self._visitar(filho, transformacao, nivel + 1)

    def _adicionar(self, primitiva, transformacao):
        if primitiva.get("mode", TRIANGULOS) != TRIANGULOS:
            return
        acessores = self._documento["accessors"]
        posicao = primitiva["attributes"]["POSITION"]
        indices = primitiva.get("indices")
        contagem = acessores[posicao if indices is None else indices]["count"]
        self._total += contagem // 3
        if self._total > LIMITE_DE_TRIANGULOS:
            raise ErroDeModelo(
                t(
                    "O modelo passa de {limite} mil triângulos.",
                    limite=LIMITE_DE_TRIANGULOS // 1000,
                )
            )
        pontos = self._ler_acessor(posicao)
        if indices is not None:
            pontos = pontos[self._ler_acessor(indices).reshape(-1).astype(np.int64)]
        pontos = pontos[: len(pontos) // 3 * 3]
        if len(pontos):
            pontos = pontos @ transformacao[:3, :3].T + transformacao[:3, 3]
            self._partes.append(pontos.reshape(-1, 3, 3))

    def _ler_acessor(self, indice):
        acessor = self._documento["accessors"][indice]
        if "sparse" in acessor or "bufferView" not in acessor:
            raise ErroDeModelo("O GLB usa um formato de dados sem suporte.")
        visao = self._documento["bufferViews"][acessor["bufferView"]]
        if "uri" in self._documento["buffers"][visao["buffer"]]:
            raise ErroDeModelo("O GLB depende de arquivos externos.")
        tipo = TIPOS_NUMERICOS[acessor["componentType"]]
        colunas = COMPONENTES[acessor["type"]]
        tamanho = tipo.itemsize * colunas
        inicio = visao.get("byteOffset", 0) + acessor.get("byteOffset", 0)
        dados = np.ndarray(
            (acessor["count"], colunas),
            tipo,
            self._binario,
            inicio,
            (visao.get("byteStride", tamanho), tipo.itemsize),
        )
        return dados


def _matriz(no):
    if "matrix" in no:
        return np.array(no["matrix"], dtype=np.float64).reshape(4, 4).T
    x, y, z, w = no.get("rotation", (0, 0, 0, 1))
    rotacao = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )
    matriz = np.eye(4)
    matriz[:3, :3] = rotacao * np.array(no.get("scale", (1, 1, 1)))
    matriz[:3, 3] = no.get("translation", (0, 0, 0))
    return matriz
