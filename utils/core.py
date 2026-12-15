from playwright.sync_api import Page
from utils.report import Reporte


class BrowseTheWeb:
    def __init__(self, page: Page):
        self.page = page

    def take_screenshot(self, name: str):
        imagen_en_bytes = self.page.screenshot()
        Reporte.adjuntar_captura(name, imagen_en_bytes)


class Actor:
    def __init__(self, name: str):
        self.name = name
        self.abilities = {}

    def who_can(self, ability):
        self.abilities[type(ability).__name__] = ability
        return self

    def ability_to(self, ability_class):
        return self.abilities[ability_class.__name__]

    def attempts_to(self, *tasks):
        for task in tasks:
            task.perform_as(self)

    def asks_for(self, question):
        return question.answered_by(self)

    def should_see_that(self, question, expected):
        with Reporte.paso(f"{self.name} verifica que {question.description} sea '{expected}'"):
            actual = self.asks_for(question)
            self.ability_to(BrowseTheWeb).take_screenshot(f"verificacion {question.description}")
            assert actual == expected, f"Se esperaba '{expected}' en {question.description} pero se obtuvo '{actual}'"
