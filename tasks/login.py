from utils.report import Reporte
from ui import login
from utils.core import Actor
from actions.basicSearch import IngresarTexto
from actions.selectIntems import darClick


class IniciarSesion:
    def __init__(self, usuario: str, clave: str):
        self.usuario = usuario
        self.clave = clave

    @staticmethod
    def con_credenciales(usuario: str, clave: str):
        return IniciarSesion(usuario, clave)

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} inicia sesion con el usuario '{self.usuario}'"):
            actor.attempts_to(
                IngresarTexto.el_termino(login.USERNAMEINPUT, self.usuario),
                IngresarTexto.el_termino(login.PASSWORDINPUT, self.clave),
                darClick.alElemento(login.BUTTONLOGIN),
            )
