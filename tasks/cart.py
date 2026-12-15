from utils.report import Reporte
from ui import inventory, cart
from utils.core import Actor
from actions.selectIntems import darClick


class AgregarProductos:
    def __init__(self, *productos: str):
        self.productos = productos

    @staticmethod
    def al_carrito(*productos: str):
        return AgregarProductos(*productos)

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} agrega {len(self.productos)} productos al carrito"):
            actor.attempts_to(*[darClick.alElemento(producto) for producto in self.productos])


class IrAlCarrito:
    @staticmethod
    def desde_inventario():
        return IrAlCarrito()

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} abre el carrito de compras"):
            actor.attempts_to(darClick.alElemento(inventory.CART_LINK))


class IniciarCheckout:
    @staticmethod
    def desde_carrito():
        return IniciarCheckout()

    def perform_as(self, actor: Actor):
        with Reporte.paso(f"{actor.name} inicia el proceso de checkout"):
            actor.attempts_to(darClick.alElemento(cart.CHECKOUT_BUTTON))
