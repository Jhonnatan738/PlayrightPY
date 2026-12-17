import pytest
import pytest_html
from utils.report import Reporte
from utils.self_healing import motor_global


def pytest_configure(config):
    motor = motor_global()
    motor.observadores.append(Reporte.registrar_reparacion)
    motor.observadores_fallo.append(Reporte.registrar_no_reparado)


def pytest_sessionfinish(session, exitstatus):
    motor_global().finalizar()


def pytest_terminal_summary(terminalreporter):
    motor = motor_global()
    if not (motor.eventos or motor.fallidos):
        return
    terminalreporter.section("self-healing")
    for sugerencia in motor.sugerencias():
        terminalreporter.write_line(f"REPARADO   {sugerencia}")
    for fallo in motor.fallidos:
        terminalreporter.write_line(f"NO REPARADO '{fallo['selector']}' en {fallo['url']}")
    terminalreporter.write_line(f"Detalle: {motor.config.ruta_reporte}")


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
