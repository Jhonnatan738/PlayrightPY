"""Pruebas del motor de self-healing con DOMs controlados (no requieren red)."""
import pytest
from playwright.sync_api import Page

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from utils.self_healing import AlmacenHealing, ConfigSelfHealing, SelfHealingEngine
from utils.self_healing.huella import similitud
from utils.self_healing.selector import interpretar, variantes_nombre


@pytest.fixture
def motor(tmp_path):
    config = ConfigSelfHealing(timeout_primario_ms=300, persistir=True, directorio=str(tmp_path),
                               reporte_json=str(tmp_path / "self-healing.json"))
    return SelfHealingEngine(config, AlmacenHealing(tmp_path))


# --------------------------------------------------------------- unidades puras
def test_interpreta_selector_css():
    i = interpretar('button[id="add-to-cart-sauce-labs-backpack"]')
    assert i.etiqueta == "button"
    assert i.atributos == {"id": "add-to-cart-sauce-labs-backpack"}
    i = interpretar("form > input#first-name.campo")
    assert (i.etiqueta, i.atributos, i.clases, i.prefijo) == ("input", {"id": "first-name"}, ["campo"], "form >")


def test_variantes_de_nombre():
    assert {"firstName", "first_name", "firstname", "FirstName"} <= set(variantes_nombre("first-name"))
    assert "first-name" in variantes_nombre("firstName")


def test_similitud_de_huellas():
    base = {"tag": "button", "id": "finish", "text": "Finish", "class": "btn btn_action"}
    assert similitud(base, base) == 1.0
    assert similitud(base, {"tag": "button", "id": "finish-order", "text": "Finish", "class": "btn"}) > 0.65
    assert similitud(base, {"tag": "a", "id": "cancel", "text": "Cancel"}) < 0.4


# ----------------------------------------------------------------- por regla
def test_no_repara_si_el_localizador_funciona(page: Page, motor):
    page.set_content('<input id="user-name">')
    motor.localizar(page, 'input[id="user-name"]').fill("x")
    assert motor.eventos == []
    assert motor.almacen.huella('input[id="user-name"]')["id"] == "user-name"


def test_regla_intercambio_atributo(page: Page, motor):
    page.set_content('<input data-test="user-name"><input data-test="password">')
    motor.localizar(page, 'input[id="user-name"]').fill("standard_user")
    assert page.locator('[data-test="user-name"]').input_value() == "standard_user"
    assert motor.eventos[0].regla == "intercambio_atributo"


def test_regla_variante_nombre(page: Page, motor):
    page.set_content('<input id="firstName"><input id="lastName">')
    motor.localizar(page, 'input[id="first-name"]').fill("Jhonnatan")
    assert page.locator("#firstName").input_value() == "Jhonnatan"
    assert motor.eventos[0].regla == "variante_nombre"


def test_regla_relajar_etiqueta(page: Page, motor):
    page.set_content('<button id="login-button">Login</button>')
    motor.localizar(page, 'input[id="login-button"]').click()
    assert motor.eventos[0].regla == "relajar_etiqueta"
    assert motor.eventos[0].selector_reparado == '[id="login-button"]'


def test_regla_coincidencia_parcial(page: Page, motor):
    page.set_content('<button id="btn-add-to-cart-sauce-labs-backpack">Add</button>'
                     '<button id="btn-add-to-cart-sauce-labs-bike-light">Add</button>')
    motor.localizar(page, 'button[id="add-to-cart-sauce-labs-backpack"]').click()
    assert motor.eventos[0].regla == "coincidencia_parcial"
    assert "backpack" in motor.eventos[0].selector_reparado


def test_regla_huella_y_texto_con_linea_base(page: Page, motor):
    # Linea base: el boton existe con su id original y queda registrada su huella.
    page.set_content('<button id="finish" class="btn btn_action">Finish</button><button id="cancel">Cancel</button>')
    motor.localizar(page, 'button[id="finish"]')
    # Nueva version de la UI: el id cambio por completo, el texto y las clases no.
    page.set_content('<button id="complete-order" class="btn btn_action">Finish</button>'
                     '<button id="cancel">Cancel</button>')
    motor.localizar(page, 'button[id="finish"]').click()
    evento = motor.eventos[0]
    assert evento.regla in ("texto", "similitud")
    assert page.locator(evento.selector_reparado).inner_text() == "Finish"


def test_regla_similitud_escaneo_dom(page: Page, motor):
    page.set_content('<span data-test="title" class="title">Products</span>')
    motor.localizar(page, 'span[data-test="title"]')
    page.set_content('<div><h1 data-test="page-title" class="title header">Products</h1></div>'
                     '<span class="subtitle">Catalogo</span>')
    assert motor.localizar(page, 'span[data-test="title"]').inner_text() == "Products"
    assert motor.eventos[0].regla in ("texto", "similitud")


def test_listas_en_modo_multiple(page: Page, motor):
    page.set_content('<div data-test="inventory-item">A</div><div data-test="inventory-item">B</div>')
    motor.localizar(page, 'div[data-test="inventory-item"]', multiple=True)
    page.set_content('<div data-test="cart-item">A</div><div data-test="cart-item">B</div>'
                     '<div data-test="footer">C</div>')
    assert motor.localizar(page, 'div[data-test="inventory-item"]', multiple=True).count() == 2


def test_cache_reutiliza_reparacion(page: Page, motor):
    page.set_content('<input data-test="user-name">')
    motor.localizar(page, 'input[id="user-name"]')
    motor.localizar(page, 'input[id="user-name"]')
    assert [e.regla for e in motor.eventos] == ["intercambio_atributo", "cache"]
    motor.finalizar()
    persistido = AlmacenHealing(motor.config.ruta_directorio).reparacion('input[id="user-name"]')
    assert persistido["selector"] == motor.eventos[0].selector_reparado
    assert (persistido["regla"], persistido["veces"]) == ("intercambio_atributo", 2)


# ------------------------------------------------------------- salvaguardas
def test_no_adivina_si_hay_ambiguedad(page: Page, motor):
    page.set_content('<button class="btn">Add</button><button class="btn">Add</button>')
    localizador = motor.localizar(page, 'button[id="add-to-cart"]')
    assert motor.eventos == [] and motor.fallidos
    with pytest.raises(PlaywrightTimeoutError):  # falla igual que sin self-healing
        localizador.click(timeout=300)


def test_no_repara_elemento_inexistente(page: Page, motor):
    page.set_content('<p>Sin botones</p>')
    assert motor.localizar(page, 'button[id="checkout"]').count() == 0
    assert motor.fallidos[0]["selector"] == 'button[id="checkout"]'


def test_deshabilitado_propaga_error_original(page: Page, motor):
    motor.config.habilitado = False
    page.set_content('<input data-test="user-name">')
    with pytest.raises(PlaywrightTimeoutError):
        motor.localizar(page, 'input[id="user-name"]').fill("x", timeout=300)
    assert motor.eventos == []


def test_reglas_configurables(page: Page, tmp_path):
    config = ConfigSelfHealing(timeout_primario_ms=300, persistir=False,
                               reglas={"intercambio_atributo": False, "huella": False})
    motor = SelfHealingEngine(config, AlmacenHealing())
    assert "intercambio_atributo" not in [r.nombre for r in motor.reglas]
    page.set_content('<button id="login-button">Login</button>')
    motor.localizar(page, 'input[id="login-button"]')
    assert motor.eventos[0].regla == "relajar_etiqueta"
