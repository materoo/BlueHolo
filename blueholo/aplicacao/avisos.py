from blueholo.dominio.avisos import LIMITES, avaliar
from blueholo.idioma import t


class Avisos:
    def __init__(self, configuracoes, notificar):
        self._configuracoes = configuracoes
        self._notificar = notificar

    def verificar(self, dispositivos):
        for dispositivo in dispositivos:
            if dispositivo.conectado:
                self._verificar(dispositivo)

    def _verificar(self, dispositivo):
        salvos = self._configuracoes.preferencia(dispositivo.endereco, "avisados")
        avisados = {l for l in LIMITES if isinstance(salvos, list) and l in salvos}
        novo, atualizados = avaliar(dispositivo.bateria, avisados)
        if atualizados != avisados:
            self._configuracoes.definir_preferencia(
                dispositivo.endereco, "avisados", sorted(atualizados) or None
            )
        if novo is not None:
            muito_baixa = novo == LIMITES[0]
            self._notificar(
                t("Bateria muito baixa") if muito_baixa else t("Bateria baixa"),
                t(
                    "{nome} está com {bateria}%.",
                    nome=dispositivo.nome,
                    bateria=dispositivo.bateria,
                ),
            )
