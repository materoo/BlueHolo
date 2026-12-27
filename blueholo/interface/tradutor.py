from PySide6.QtCore import QTranslator

from blueholo.idioma import t


class Tradutor(QTranslator):
    def isEmpty(self):
        return False

    def translate(self, contexto, texto, distincao=None, quantidade=-1):
        return t(texto)
