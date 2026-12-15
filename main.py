from playwright.sync_api import Page
from ui import inventory, cart, checkout
from utils.core import Actor, BrowseTheWeb
from actions.navigate import AbrirPagina
from tasks.login import IniciarSesion
from tasks.cart import AgregarProductos, IrAlCarrito, IniciarCheckout
from tasks.checkout import DiligenciarInformacion, FinalizarCompra
from questions.page import TextoDelElemento, TextosDeLosElementos, CantidadDeElementos

URL = 'https://www.saucedemo.com/'
PRODUCTOS = ['Sauce Labs Backpack', 'Sauce Labs Bike Light']


def test_compra_de_dos_productos(page: Page):
    jhonnatan = Actor("Jhonnatan").who_can(BrowseTheWeb(page))

    jhonnatan.attempts_to(
        AbrirPagina.en(URL),
        IniciarSesion.con_credenciales('standard_user', 'secret_sauce'),
    )
    jhonnatan.should_see_that(TextoDelElemento.de(inventory.TITLE), 'Products')

    jhonnatan.attempts_to(AgregarProductos.al_carrito(inventory.BACKPACK_ADD, inventory.BIKE_LIGHT_ADD))
    jhonnatan.should_see_that(TextoDelElemento.de(inventory.CART_BADGE), '2')

    jhonnatan.attempts_to(IrAlCarrito.desde_inventario())
    jhonnatan.should_see_that(CantidadDeElementos.de(cart.CART_ITEM), 2)
    jhonnatan.should_see_that(TextosDeLosElementos.de(cart.CART_ITEM_NAME), PRODUCTOS)

    jhonnatan.attempts_to(
        IniciarCheckout.desde_carrito(),
        DiligenciarInformacion.de_envio('Jhonnatan', 'Posada', '050001'),
    )
    jhonnatan.should_see_that(TextosDeLosElementos.de(checkout.ITEM_NAME), PRODUCTOS)
    jhonnatan.should_see_that(TextoDelElemento.de(checkout.SUBTOTAL), 'Item total: $39.98')

    jhonnatan.attempts_to(FinalizarCompra.ahora())
    jhonnatan.should_see_that(TextoDelElemento.de(checkout.COMPLETE_HEADER), 'Thank you for your order!')
