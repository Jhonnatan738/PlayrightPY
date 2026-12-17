from utils.core import BrowseTheWeb, Actor
from utils.dictionary import diccionarioSteps


class TextoDelElemento:
    def __init__(self, selector: str):
        self.selector = selector
        self.description = f"el {diccionarioSteps.personalizar_step(selector)}"

    @staticmethod
    def de(selector: str):
        return TextoDelElemento(selector)

    def answered_by(self, actor: Actor):
        return actor.ability_to(BrowseTheWeb).localizar(self.selector).inner_text().strip()


class TextosDeLosElementos:
    def __init__(self, selector: str):
        self.selector = selector
        self.description = f"los {diccionarioSteps.personalizar_step(selector)}"

    @staticmethod
    def de(selector: str):
        return TextosDeLosElementos(selector)

    def answered_by(self, actor: Actor):
        textos = actor.ability_to(BrowseTheWeb).localizar(self.selector, multiple=True).all_inner_texts()
        return [texto.strip() for texto in textos]


class CantidadDeElementos:
    def __init__(self, selector: str):
        self.selector = selector
        self.description = f"la cantidad de {diccionarioSteps.personalizar_step(selector)}"

    @staticmethod
    def de(selector: str):
        return CantidadDeElementos(selector)

    def answered_by(self, actor: Actor):
        return actor.ability_to(BrowseTheWeb).localizar(self.selector, multiple=True).count()
