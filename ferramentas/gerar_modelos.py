import json
import struct
import sys
from pathlib import Path

import numpy as np


def grade(pontos):
    a, b = pontos[:-1, :-1], pontos[1:, :-1]
    c, d = pontos[1:, 1:], pontos[:-1, 1:]
    return np.concatenate(
        [np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)]
    )


def potencia(valor, expoente):
    return np.sign(valor) * np.abs(valor) ** expoente


def superelipsoide(raios, expoente=1.0, inicio=-90, fim=90, voltas=48, faixas=12):
    v = np.radians(np.linspace(inicio, fim, faixas + 1))[:, None]
    u = np.linspace(0, 2 * np.pi, voltas + 1)[None, :]
    x = raios[0] * potencia(np.cos(v), expoente) * potencia(np.cos(u), expoente)
    z = raios[2] * potencia(np.cos(v), expoente) * potencia(np.sin(u), expoente)
    y = raios[1] * potencia(np.sin(v), expoente) * np.ones_like(u)
    return grade(np.stack([x, y, z], 2))


def revolucao(perfil, voltas=40):
    u = np.linspace(0, 2 * np.pi, voltas + 1)[None, :]
    raio = np.array([p[0] for p in perfil])[:, None]
    altura = np.array([p[1] for p in perfil])[:, None]
    return grade(
        np.stack([raio * np.cos(u), altura * np.ones_like(u), raio * np.sin(u)], 2)
    )


def toro(raio, tubo, voltas=64, lados=8):
    u = np.linspace(0, 2 * np.pi, voltas + 1)[None, :]
    v = np.linspace(0, 2 * np.pi, lados + 1)[:, None]
    r = raio + tubo * np.cos(v)
    return grade(
        np.stack([r * np.cos(u), tubo * np.sin(v) * np.ones_like(u), r * np.sin(u)], 2)
    )


def girar(triangulos, x=0, y=0, z=0):
    for eixo, angulo in ((0, x), (1, y), (2, z)):
        c, s = np.cos(np.radians(angulo)), np.sin(np.radians(angulo))
        a, b = [(1, 2), (2, 0), (0, 1)][eixo]
        matriz = np.eye(3)
        matriz[a, a], matriz[a, b], matriz[b, a], matriz[b, b] = c, -s, s, c
        triangulos = triangulos @ matriz.T
    return triangulos


def mover(triangulos, x=0, y=0, z=0):
    return triangulos + np.array([x, y, z])


def fone(lado):
    corpo = superelipsoide((0.21, 0.25, 0.15), 0.9, voltas=32, faixas=12)
    face = mover(
        girar(revolucao([(0.0, 0.03), (0.1, 0.03), (0.13, 0.0)], 28), x=90), z=0.145
    )
    bico = revolucao([(0.1, 0), (0.085, 0.1), (0.13, 0.12), (0.12, 0.2), (0.05, 0.25), (0, 0.25)], 28)
    bico = mover(girar(bico, x=-90, z=0), y=-0.06, z=-0.1)
    asa = mover(superelipsoide((0.05, 0.12, 0.045), 1.0, voltas=16, faixas=8), y=0.27, z=-0.03)
    return girar(np.concatenate([corpo, face, bico, asa]), y=lado * 28, z=lado * -14)


def estojo():
    largura, fundo, expoente = 0.92, 0.72, 0.45
    base = superelipsoide((largura, 0.46, fundo), expoente, -90, 0)
    borda = superelipsoide((largura, 0.001, fundo), expoente, 0, 1, faixas=1)
    interno = mover(superelipsoide((largura * 0.88, 0.1, fundo * 0.86), expoente, -90, 0, faixas=6), y=-0.02)
    cavidades = [
        mover(superelipsoide((0.24, 0.12, 0.2), 1.0, -90, 0, voltas=28, faixas=6), x=x, y=-0.08)
        for x in (-0.38, 0.38)
    ]
    tampa = superelipsoide((largura, 0.28, fundo), expoente, 0, 90)
    tampa = mover(girar(mover(tampa, z=fundo), x=-80), z=-fundo)
    fones = [
        mover(fone(lado) * 1.45, x=lado * 0.46, y=0.86 + 0.09 * lado, z=0.12) for lado in (-1, 1)
    ]
    return np.concatenate([base, borda, interno, *cavidades, tampa, *fones])


def generico():
    ouro = (1 + 5**0.5) / 2
    vertices = np.array(
        [(-1, ouro, 0), (1, ouro, 0), (-1, -ouro, 0), (1, -ouro, 0),
         (0, -1, ouro), (0, 1, ouro), (0, -1, -ouro), (0, 1, -ouro),
         (ouro, 0, -1), (ouro, 0, 1), (-ouro, 0, -1), (-ouro, 0, 1)]
    ) / np.hypot(1, ouro) * 0.62
    faces = np.array(
        [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
         (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
         (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    )
    aneis = [girar(toro(1.0, 0.018), x=70, z=angulo) for angulo in (30, -30)]
    return np.concatenate([vertices[faces], *aneis])


def gravar_glb(triangulos, destino):
    pontos = np.round(triangulos.reshape(-1, 3), 5)
    unicos, indices = np.unique(pontos, axis=0, return_inverse=True)
    vertices = unicos.astype("<f4").tobytes()
    faces = indices.reshape(-1).astype("<u4").tobytes()
    documento = {
        "asset": {"version": "2.0", "generator": "BlueHolo", "copyright": "CC0 1.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(vertices) + len(faces)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": len(vertices), "target": 34962},
            {"buffer": 0, "byteOffset": len(vertices), "byteLength": len(faces), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0, "componentType": 5126, "count": len(unicos), "type": "VEC3",
                "min": unicos.min(0).tolist(), "max": unicos.max(0).tolist(),
            },
            {"bufferView": 1, "componentType": 5125, "count": indices.size, "type": "SCALAR"},
        ],
    }
    texto = json.dumps(documento).encode()
    texto += b" " * (-len(texto) % 4)
    binario = vertices + faces
    total = 28 + len(texto) + len(binario)
    destino.write_bytes(
        struct.pack("<4sII", b"glTF", 2, total)
        + struct.pack("<I4s", len(texto), b"JSON") + texto
        + struct.pack("<I4s", len(binario), b"BIN\0") + binario
    )


if __name__ == "__main__":
    pasta = Path(sys.argv[1])
    gravar_glb(estojo(), pasta / "fones_pequenos.glb")
    gravar_glb(generico(), pasta / "generico.glb")
