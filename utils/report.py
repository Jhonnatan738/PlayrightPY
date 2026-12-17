import base64
import html
import time
from contextlib import contextmanager


class Paso:
    def __init__(self, titulo: str):
        self.titulo = titulo
        self.estado = "passed"
        self.inicio = time.time()
        self.duracion = 0.0
        self.hijos = []
        self.capturas = []


class Reporte:
    raiz = Paso("raiz")
    pila = [raiz]

    @classmethod
    def reiniciar(cls):
        cls.raiz = Paso("raiz")
        cls.pila = [cls.raiz]

    @classmethod
    @contextmanager
    def paso(cls, titulo: str):
        nuevo = Paso(titulo)
        cls.pila[-1].hijos.append(nuevo)
        cls.pila.append(nuevo)
        try:
            yield nuevo
        except BaseException:
            nuevo.estado = "failed"
            raise
        finally:
            nuevo.duracion = time.time() - nuevo.inicio
            cls.pila.pop()

    @classmethod
    def registrar_reparacion(cls, evento):
        """Agrega al paso actual un sub-paso que documenta un localizador reparado."""
        nota = Paso(
            f"Self-healing ({evento.regla}, confianza {evento.confianza:.0%}): "
            f"'{evento.selector_original}' -> '{evento.selector_reparado}'"
        )
        nota.estado = "healed"
        cls.pila[-1].hijos.append(nota)

    @classmethod
    def registrar_no_reparado(cls, selector: str, url: str):
        nota = Paso(f"Self-healing: ninguna regla reparo '{selector}' en {url}")
        nota.estado = "failed"
        cls.pila[-1].hijos.append(nota)

    @classmethod
    def adjuntar_captura(cls, nombre: str, imagen: bytes):
        cls.pila[-1].capturas.append((nombre, base64.b64encode(imagen).decode("ascii")))

    @classmethod
    def a_html(cls) -> str:
        cuerpo = "".join(cls._render(paso, i) for i, paso in enumerate(cls.raiz.hijos, 1))
        capturas = cls._render_capturas(cls.raiz.capturas)
        return f"<div class='pasos'>{ESTILOS}{cuerpo}{capturas}</div>"

    @classmethod
    def _render(cls, paso: Paso, numero: int) -> str:
        icono = {"passed": "✔", "healed": "⚕"}.get(paso.estado, "✘")
        hijos = "".join(cls._render(hijo, i) for i, hijo in enumerate(paso.hijos, 1))
        capturas = cls._render_capturas(paso.capturas)
        return (
            f"<details open class='paso {paso.estado}'>"
            f"<summary><span class='icono'>{icono}</span> {numero}. {html.escape(paso.titulo)}"
            f"<span class='duracion'>{paso.duracion:.2f}s</span></summary>"
            f"<div class='contenido'>{capturas}{hijos}</div></details>"
        )

    @staticmethod
    def _render_capturas(capturas) -> str:
        return "".join(
            f"<figure><figcaption>{html.escape(nombre)}</figcaption>"
            f"<a href='data:image/png;base64,{datos}' target='_blank'>"
            f"<img src='data:image/png;base64,{datos}' alt='{html.escape(nombre)}'></a></figure>"
            for nombre, datos in capturas
        )


ESTILOS = """
<style>
.pasos { font-family: Helvetica, Arial, sans-serif; font-size: 13px; padding: 8px 0; color: #222; text-align: left; }
.paso { border-left: 3px solid #2e7d32; margin: 6px 0 6px 4px; padding-left: 10px; }
.paso.failed { border-left-color: #c62828; }
.paso summary { cursor: pointer; font-weight: 600; padding: 4px 0; }
.paso.passed > summary .icono { color: #2e7d32; }
.paso.failed > summary .icono { color: #c62828; }
.paso.healed { border-left-color: #ef6c00; }
.paso.healed > summary { color: #e65100; }
.paso .duracion { color: #777; font-weight: 400; margin-left: 8px; }
.paso figure { margin: 6px 0 10px; }
.paso figcaption { color: #555; font-size: 12px; margin-bottom: 4px; }
.pasos img { max-width: 520px; width: 100%; border: 1px solid #ccc; border-radius: 4px; }
</style>
"""
