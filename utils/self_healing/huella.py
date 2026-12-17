"""Huella (fingerprint) de un elemento y calculo de similitud entre huellas."""
from difflib import SequenceMatcher

# Peso de cada atributo al comparar dos huellas.
PESOS = {
    "id": 3.0, "data-test": 3.0, "data-testid": 3.0, "name": 2.0, "text": 3.0,
    "aria-label": 2.0, "placeholder": 2.0, "value": 1.5, "tag": 1.5,
    "class": 1.5, "type": 1.0, "role": 1.0, "href": 1.0,
}
_IDENTIDAD = {"id", "data-test", "data-testid", "name"}

_FUNCION_HUELLA = r"""
const huella = el => {
  const a = n => (el.getAttribute(n) || "").trim();
  const tag = el.tagName.toLowerCase();
  const tipo = (el.getAttribute("type") || "").toLowerCase();
  const esCampo = ["input", "select", "textarea"].includes(tag);
  const texto = (!esCampo && el.childElementCount <= 2)
    ? (el.innerText || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 120) : "";
  return {
    tag, id: a("id"), name: a("name"), "data-test": a("data-test"), "data-testid": a("data-testid"),
    class: a("class"), type: tipo, "aria-label": a("aria-label"), placeholder: a("placeholder"),
    role: a("role"), href: a("href"),
    value: ["submit", "button", "reset"].includes(tipo) ? a("value") : "",
    text: texto,
  };
};
"""

JS_HUELLA = "el => {" + _FUNCION_HUELLA + " return huella(el); }"

JS_ESCANEAR = "limite => {" + _FUNCION_HUELLA + """
  const ignorar = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "svg", "path", "BR", "META", "LINK"]);
  return [...document.querySelectorAll("body *")].slice(0, limite)
    .map((el, i) => ignorar.has(el.tagName) ? null : { indice: i, huella: huella(el) })
    .filter(Boolean);
}"""

JS_SELECTOR_UNICO = """([indice, grupal]) => {
  const el = document.querySelectorAll("body *")[indice];
  if (!el) return null;
  const esc = v => v.replace(/\\\\/g, "\\\\\\\\").replace(/"/g, '\\\\"');
  const unico = s => { try { return document.querySelectorAll(s).length === 1; } catch (e) { return false; } };
  const tag = el.tagName.toLowerCase();
  const estables = ["data-test", "data-testid", "data-qa", "data-cy", "id", "name", "aria-label", "placeholder"];
  for (const at of estables) {
    const v = el.getAttribute(at);
    if (v) { const s = `${tag}[${at}="${esc(v)}"]`; if (grupal || unico(s)) return s; }
  }
  if (grupal) {
    const clases = [...el.classList].map(c => "." + CSS.escape(c)).join("");
    return tag + clases;
  }
  const partes = [];
  let n = el;
  while (n && n.nodeType === 1 && n !== document.documentElement) {
    let s = n.tagName.toLowerCase();
    const id = n.getAttribute("id");
    if (id && n !== el) {
      const c = `${s}[id="${esc(id)}"]`;
      if (unico(c)) { partes.unshift(c); break; }
    }
    const padre = n.parentElement;
    if (padre) {
      const iguales = [...padre.children].filter(c => c.tagName === n.tagName);
      if (iguales.length > 1) s += `:nth-of-type(${iguales.indexOf(n) + 1})`;
    }
    partes.unshift(s);
    n = padre;
  }
  return partes.join(" > ");
}"""


def limpiar(huella: dict) -> dict:
    """Quita los atributos vacios de una huella."""
    return {k: v for k, v in (huella or {}).items() if v}


def _normalizar(valor: str) -> str:
    return "".join(c for c in valor.lower() if c.isalnum())


def _parecido(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def _similitud_identidad(base: dict, candidata: dict) -> tuple[float, float]:
    """id/data-test/name suelen repetir el mismo valor: se evaluan como un unico rasgo
    (peso del atributo mas fuerte) comparando cualquier valor contra cualquier otro."""
    propios = [(PESOS[k], _normalizar(v)) for k, v in base.items() if k in _IDENTIDAD]
    if not propios:
        return 0.0, 0.0
    ajenos = [_normalizar(v) for k, v in candidata.items() if k in _IDENTIDAD]
    peso = max(p for p, _ in propios)
    mejor = max((_parecido(a, b) for _, a in propios for b in ajenos), default=0.0)
    return peso, peso * mejor


def similitud(base: dict, candidata: dict) -> float:
    """Similitud ponderada (0..1) entre la huella base y la de un candidato."""
    base, candidata = limpiar(base), limpiar(candidata)
    total, puntaje = _similitud_identidad(base, candidata)
    for clave, valor in base.items():
        peso = PESOS.get(clave)
        if not peso or clave in _IDENTIDAD:
            continue
        total += peso
        otro = candidata.get(clave, "")
        if clave == "class":
            a, b = set(valor.split()), set(otro.split())
            puntaje += peso * (len(a & b) / len(a | b) if a | b else 0.0)
        elif clave in ("text", "aria-label", "placeholder", "value"):
            puntaje += peso * _parecido(valor.strip().lower(), otro.strip().lower())
        else:
            puntaje += peso * (1.0 if valor == otro else 0.0)
    return puntaje / total if total else 0.0
