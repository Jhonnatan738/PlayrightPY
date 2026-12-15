import pytest
import pytest_html
from utils.report import Reporte


def pytest_html_report_title(report):
    report.title = "Reporte de automatizacion - Playwright Screenplay"


@pytest.fixture(autouse=True)
def reporte_de_pasos():
    Reporte.reiniciar()
    yield Reporte


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call":
        return
    if report.failed and "page" in item.funcargs:
        try:
            Reporte.adjuntar_captura("captura al momento del fallo", item.funcargs["page"].screenshot(full_page=True))
        except Exception:
            pass
    extras = getattr(report, "extras", [])
    extras.append(pytest_html.extras.html(Reporte.a_html()))
    report.extras = extras
