class diccionarioSteps:
    @staticmethod
    def personalizar_step(valorVerificar: str):
        match valorVerificar.lower():
            case texto if "login-button" in texto:
                return "en el boton de inicio de sesion"
            case texto if "user-name" in texto:
                return "de usuario en el login"
            case texto if "password" in texto:
                return "de contraseña en el login"
            case texto if "add-to-cart-sauce-labs-backpack" in texto:
                return "en agregar la mochila al carrito"
            case texto if "add-to-cart-sauce-labs-bike-light" in texto:
                return "en agregar la luz de bicicleta al carrito"
            case texto if "shopping-cart-link" in texto:
                return "en el icono del carrito"
            case texto if "checkout" in texto:
                return "en el boton de checkout"
            case texto if "first-name" in texto:
                return "de nombre en el checkout"
            case texto if "last-name" in texto:
                return "de apellido en el checkout"
            case texto if "postal-code" in texto:
                return "de codigo postal en el checkout"
            case texto if "continue" in texto:
                return "en el boton continuar"
            case texto if "finish" in texto:
                return "en el boton finalizar compra"
            case texto if "shopping-cart-badge" in texto:
                return "contador del carrito"
            case texto if "inventory-item-name" in texto:
                return "nombres de los productos"
            case texto if "inventory-item" in texto:
                return "productos listados"
            case texto if "subtotal-label" in texto:
                return "subtotal de la orden"
            case texto if "complete-header" in texto:
                return "mensaje de compra exitosa"
            case texto if "title" in texto:
                return "titulo de la pagina"
            case _:
                return valorVerificar
