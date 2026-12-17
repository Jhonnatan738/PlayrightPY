"""Sistema de reglas de self-healing.

Cada regla recibe el contexto del localizador roto y propone selectores
candidatos. El motor valida cada candidato contra la pagina, lo puntua y se
queda con el de mayor confianza. Para agregar una regla nueva basta con heredar
de ``Regla``, implementar ``candidatos`` y registrarla en ``REGLAS``.
"""
from dataclasses import dataclass, field

from .selector import (ATRIBUTOS_IDENTIDAD, IntencionSelector, css_atributo,
                       tokens, variantes_nombre)
from .huella import JS_ESCANEAR, JS_SELECTOR_UNICO, limpiar, similitud


@dataclass
class ContextoReparacion:
    page: object
    intencion: IntencionSelector
    huella: dict = field(default_factory=dict)  # linea base del ultimo exito
    multiple: bool = False
    cache: dict = field(default_factory=dict)  # reparacion previa guardada
    config: object = None


@dataclass
class Candidato:
    selector: str
    regla: str
    confianza: float  # confianza base de la regla para este candidato
    puntaje_directo: float | None = None  # si la regla ya calculo la similitud


class Regla:
    nombre = "regla"
    descripcion = ""
    confianza = 0.5

    def candidatos(self, ctx: ContextoReparacion) -> list[Candidato]:
        raise NotImplementedError

    def _c(self, selector: str, confianza: float | None = None) -> Candidato:
        return Candidato(selector, self.nombre, self.confianza if confianza is None else confianza)


class ReglaCache(Regla):
    nombre = "cache"
    descripcion = "Reutiliza una reparacion exitosa de ejecuciones anteriores"
    confianza = 0.95

    def candidatos(self, ctx):
        selector = (ctx.cache or {}).get("selector")
        return [self._c(selector)] if selector else []


class ReglaHuella(Regla):
    nombre = "huella"
    descripcion = "Busca por los atributos estables registrados en la huella del elemento"
    confianza = 0.9

    def candidatos(self, ctx):
        h = limpiar(ctx.huella)
        tag = h.get("tag", "")
        resultado = []
        for atributo in ("data-test", "data-testid", "id", "name", "aria-label", "placeholder"):
            if h.get(atributo):
                # textos con numeros ("Cart, 2 items") suelen ser dinamicos: menos confiables
                dinamico = atributo in ("aria-label", "placeholder") and any(c.isdigit() for c in h[atributo])
                confianza = self.confianza - (0.2 if dinamico else 0)
                resultado.append(self._c(css_atributo(atributo, h[atributo], tag), confianza))
        if h.get("value") and tag == "input":
            resultado.append(self._c(css_atributo("value", h["value"], tag), self.confianza - 0.1))
        return resultado


class ReglaIntercambioAtributo(Regla):
    nombre = "intercambio_atributo"
    descripcion = "El mismo valor en otro atributo de identidad (id <-> data-test <-> name ...)"
    confianza = 0.85

    def candidatos(self, ctx):
        resultado = []
        for atributo, valor in ctx.intencion.identidades:
            for otro in ATRIBUTOS_IDENTIDAD:
                if otro != atributo:
                    resultado.append(self._c(css_atributo(otro, valor, ctx.intencion.etiqueta)))
        return resultado


class ReglaVarianteNombre(Regla):
    nombre = "variante_nombre"
    descripcion = "Cambio de convencion de nombres (first-name <-> firstName <-> first_name)"
    confianza = 0.8

    def candidatos(self, ctx):
        resultado = []
        for atributo, valor in ctx.intencion.identidades:
            for variante in variantes_nombre(valor):
                for destino in (atributo,) + tuple(a for a in ATRIBUTOS_IDENTIDAD if a != atributo):
                    confianza = self.confianza if destino == atributo else self.confianza - 0.05
                    resultado.append(self._c(css_atributo(destino, variante, ctx.intencion.etiqueta), confianza))
        return resultado


class ReglaRelajarEtiqueta(Regla):
    nombre = "relajar_etiqueta"
    descripcion = "El elemento cambio de etiqueta (input -> button) pero conserva sus atributos"
    confianza = 0.8

    def candidatos(self, ctx):
        i = ctx.intencion
        if not i.etiqueta or not (i.atributos or i.clases):
            return []
        atributos = "".join(css_atributo(a, v) for a, v in i.atributos.items())
        clases = "".join(f".{c}" for c in i.clases)
        return [self._c(atributos + clases)]


class ReglaCoincidenciaParcial(Regla):
    nombre = "coincidencia_parcial"
    descripcion = "El valor de identidad gano un prefijo/sufijo o perdio una parte"
    confianza = 0.65

    def candidatos(self, ctx):
        resultado = []
        etiqueta = ctx.intencion.etiqueta
        for atributo, valor in ctx.intencion.identidades:
            resultado.append(self._c(css_atributo(atributo, valor, etiqueta, "*=", True)))
            partes = tokens(valor)
            if len(partes) >= 3:
                # conserva la parte mas especifica (ej. 'sauce-labs-backpack')
                cola = "-".join(partes[-2:])
                resultado.append(self._c(css_atributo(atributo, cola, etiqueta, "*=", True), self.confianza - 0.1))
        return resultado


class ReglaTexto(Regla):
    nombre = "texto"
    descripcion = "Ubica el elemento por el texto visible registrado en la huella"
    confianza = 0.75

    def candidatos(self, ctx):
        h = limpiar(ctx.huella)
        if not h.get("text"):
            return []
        texto = h["text"].replace('"', '\\"')
        tag = h.get("tag", "")
        resultado = [self._c(f'{tag}:text-is("{texto}")')] if tag else []
        resultado.append(self._c(f':is(button, a, [role=button], input[type=submit]):text-is("{texto}")',
                                 self.confianza - 0.05))
        return resultado


class ReglaSimilitud(Regla):
    nombre = "similitud"
    descripcion = "Escanea el DOM y elige el elemento mas parecido a la huella (con margen anti-ambiguedad)"
    confianza = 1.0  # el puntaje lo da directamente la similitud

    def candidatos(self, ctx):
        base = limpiar(ctx.huella)
        if not base:
            return []
        config = ctx.config
        elementos = ctx.page.evaluate(JS_ESCANEAR, config.limite_escaneo)
        puntuados = sorted(((similitud(base, e["huella"]), e["indice"]) for e in elementos), reverse=True)
        if not puntuados:
            return []
        mejor, indice = puntuados[0]
        if mejor < config.umbral_similitud:
            return []
        if not ctx.multiple and len(puntuados) > 1 and mejor - puntuados[1][0] < config.margen_ambiguedad:
            return []  # dos elementos casi igual de parecidos: no adivinar
        selector = ctx.page.evaluate(JS_SELECTOR_UNICO, [indice, ctx.multiple])
        if not selector:
            return []
        return [Candidato(selector, self.nombre, self.confianza, puntaje_directo=mejor)]


# Orden = prioridad. Se pueden habilitar/deshabilitar en self_healing.json.
REGLAS: list[Regla] = [
    ReglaCache(),
    ReglaHuella(),
    ReglaIntercambioAtributo(),
    ReglaVarianteNombre(),
    ReglaRelajarEtiqueta(),
    ReglaCoincidenciaParcial(),
    ReglaTexto(),
    ReglaSimilitud(),
]
