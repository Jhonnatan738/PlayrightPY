"""Interpretacion de selectores CSS para extraer la "intencion" del localizador."""
import re
from dataclasses import dataclass, field

_ATRIBUTO = re.compile(r'\[\s*([\w-]+)\s*(?:([*^$~|]?=)\s*(?:"([^"]*)"|\'([^\']*)\'|([^\]\s]+))\s*(i)?)?\s*\]')
_ID = re.compile(r'#([\w-]+)')
_CLASE = re.compile(r'\.([\w-]+)')
_ETIQUETA = re.compile(r'^([a-zA-Z][\w-]*)')

# Atributos que identifican a un elemento de forma estable.
ATRIBUTOS_IDENTIDAD = ("id", "data-test", "data-testid", "data-qa", "data-cy", "name")


@dataclass
class IntencionSelector:
    original: str
    etiqueta: str = ""
    atributos: dict = field(default_factory=dict)
    clases: list = field(default_factory=list)
    prefijo: str = ""  # parte del selector anterior al ultimo compuesto (ancestros)

    @property
    def identidades(self):
        """Pares (atributo, valor) que identifican al elemento."""
        return [(a, v) for a, v in self.atributos.items() if a in ATRIBUTOS_IDENTIDAD and v]


def interpretar(selector: str) -> IntencionSelector:
    """Extrae etiqueta, atributos y clases del ultimo selector compuesto."""
    texto = selector.strip()
    partes = re.split(r'\s*(?:>|\+|~|\s)\s*(?![^\[]*\])', texto)
    ultimo = partes[-1] if partes else texto
    prefijo = texto[: len(texto) - len(ultimo)].strip()

    intencion = IntencionSelector(original=selector, prefijo=prefijo)
    sin_atributos = _ATRIBUTO.sub(" ", ultimo)
    etiqueta = _ETIQUETA.match(sin_atributos)
    if etiqueta:
        intencion.etiqueta = etiqueta.group(1).lower()
    for m in _ATRIBUTO.finditer(ultimo):
        operador = m.group(2)
        valor = next((g for g in m.group(3, 4, 5) if g is not None), "")
        if operador in (None, "="):
            intencion.atributos[m.group(1).lower()] = valor
    for m in _ID.finditer(sin_atributos):
        intencion.atributos.setdefault("id", m.group(1))
    intencion.clases = _CLASE.findall(sin_atributos)
    return intencion


def css_atributo(atributo: str, valor: str, etiqueta: str = "", operador: str = "=", sin_mayusculas=False) -> str:
    valor = valor.replace("\\", "\\\\").replace('"', '\\"')
    bandera = " i" if sin_mayusculas else ""
    return f'{etiqueta}[{atributo}{operador}"{valor}"{bandera}]'


def tokens(valor: str) -> list:
    """Divide 'firstName', 'first-name' o 'first_name' en ['first', 'name']."""
    separado = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', valor)
    return [t.lower() for t in re.split(r'[\s_\-.:]+', separado) if t]


def variantes_nombre(valor: str) -> list:
    """Variantes de convencion de nombres: kebab, snake, camel, Pascal, junto."""
    t = tokens(valor)
    if not t:
        return []
    variantes = [
        "-".join(t),
        "_".join(t),
        t[0] + "".join(p.capitalize() for p in t[1:]),
        "".join(p.capitalize() for p in t),
        "".join(t),
    ]
    vistos, resultado = {valor}, []
    for v in variantes:
        if v not in vistos:
            vistos.add(v)
            resultado.append(v)
    return resultado
