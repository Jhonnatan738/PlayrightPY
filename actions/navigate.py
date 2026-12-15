from utils.report import Reporte
from utils.core import BrowseTheWeb, Actor


class AbrirPagina:
    def __init__(self, url: str):
        self.url = url

    @staticmethod
    def en(url: str):
        return AbrirPagina(url)

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} abre la pagina '{self.url}'"):
            browser = actor.ability_to(BrowseTheWeb)
            browser.page.goto(self.url)
            browser.take_screenshot("pantalla_inicio")
