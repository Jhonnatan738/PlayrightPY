from utils.report import Reporte
from ui import checkout
from utils.core import Actor
from actions.basicSearch import IngresarTexto
from actions.selectIntems import darClick


class DiligenciarInformacion:
    def __init__(self, nombre: str, apellido: str, codigo_postal: str):
        self.nombre = nombre
        self.apellido = apellido
        self.codigo_postal = codigo_postal

    @staticmethod
    def de_envio(nombre: str, apellido: str, codigo_postal: str):
        return DiligenciarInformacion(nombre, apellido, codigo_postal)

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} diligencia la informacion de envio"):
            actor.attempts_to(
                IngresarTexto.el_termino(checkout.FIRSTNAMEINPUT, self.nombre),
                IngresarTexto.el_termino(checkout.LASTNAMEINPUT, self.apellido),
                IngresarTexto.el_termino(checkout.POSTALCODEINPUT, self.codigo_postal),
                darClick.alElemento(checkout.CONTINUEBUTTON),
            )


class FinalizarCompra:
    @staticmethod
    def ahora():
        return FinalizarCompra()

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} finaliza la compra"):
            actor.attempts_to(darClick.alElemento(checkout.FINISHBUTTON))
