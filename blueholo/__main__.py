import argparse
import asyncio
import logging
import sys

from blueholo import idioma
from blueholo.aplicacao.configuracoes import Configuracoes, caminho_padrao
from blueholo.bluetooth.simulado import CENARIOS, FonteSimulada
from blueholo.bluetooth.sistema import FonteSistema
from blueholo.idioma import t
from blueholo.terminal import Monitor, tabela


async def executar_no_terminal(comando, cenario):
    if comando == "listar":
        ao_mudar = lambda estado: print("\n".join(tabela(estado)))
    else:
        ao_mudar = Monitor().mostrar
    if cenario:
        fonte = FonteSimulada(
            ao_mudar, cenario=cenario, encenar=comando == "monitorar"
        )
    else:
        fonte = FonteSistema(ao_mudar)
    try:
        await fonte.iniciar()
        if comando == "monitorar":
            await asyncio.Event().wait()
    finally:
        await fonte.fechar()


def principal():
    analisador = argparse.ArgumentParser(prog="blueholo")
    analisador.add_argument(
        "comando",
        nargs="?",
        default="janela",
        choices=("janela", "listar", "monitorar"),
    )
    analisador.add_argument(
        "--simular", nargs="?", const="normal", choices=CENARIOS, metavar="CENARIO"
    )
    analisador.add_argument("--bandeja", action="store_true")
    analisador.add_argument("--sair", action="store_true")
    opcoes = analisador.parse_args()
    logging.basicConfig(level=logging.WARNING)
    idioma.definir(Configuracoes(caminho_padrao()).idioma or idioma.do_sistema())
    if opcoes.comando == "janela":
        from blueholo.interface.aplicativo import abrir, encerrar_aberto

        if opcoes.sair:
            sys.exit(encerrar_aberto())
        sys.exit(abrir(opcoes.simular, opcoes.bandeja))
    try:
        asyncio.run(executar_no_terminal(opcoes.comando, opcoes.simular))
    except KeyboardInterrupt:
        print()
    except OSError as erro:
        sys.exit(t("Não foi possível acessar o D-Bus do sistema: {erro}", erro=erro))


if __name__ == "__main__":
    principal()
