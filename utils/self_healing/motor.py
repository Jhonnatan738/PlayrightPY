"""Motor de self-healing para localizadores de Playwright."""
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from .almacen import AlmacenHealing
from .config import ConfigSelfHealing
from .huella import JS_HUELLA, limpiar, similitud
from .reglas import REGLAS, Candidato, ContextoReparacion, Regla
from .selector import interpretar


@dataclass
class EventoReparacion:
    selector_original: str
    selector_reparado: str
    regla: str
    confianza: float
    multiple: bool
    url: str
    fecha: str


class SelfHealingEngine:
    def __init__(self, config: ConfigSelfHealing | None = None, almacen: AlmacenHealing | None = None,
                 reglas: list[Regla] | None = None):
        self.config = config or ConfigSelfHealing()
        self.almacen = almacen or AlmacenHealing()
        reglas = REGLAS if reglas is None else reglas
        self.reglas = [r for r in reglas if self.config.regla_habilitada(r.nombre)]
        self.eventos: list[EventoReparacion] = []
        self.fallidos: list[dict] = []
        self.observadores = []  # callables(evento) para integrarse con reportes
        self.observadores_fallo = []  # callables(selector, url) cuando no hay reparacion

    # ------------------------------------------------------------------ API
    def localizar(self, page: Page, selector: str, multiple: bool = False) -> Locator:
        """Devuelve un Locator para ``selector``; si no existe intenta repararlo.

        Si ninguna regla logra una reparacion confiable se devuelve el localizador
        original: la accion conserva su espera normal de Playwright y falla igual
        que sin self-healing (nunca se empeora el comportamiento de la prueba).
        """
        localizador = page.locator(selector)
        if not self.config.habilitado:
            return localizador
        try:
            localizador.first.wait_for(state="attached", timeout=self.config.timeout_primario_ms)
        except PlaywrightTimeoutError:
            reparado = self.reparar(page, selector, multiple)
            if reparado is None:
                self.fallidos.append({"selector": selector, "url": page.url})
                for observador in self.observadores_fallo:
                    observador(selector, page.url)
                return localizador
            return page.locator(reparado)
        self._registrar_huella(localizador, selector)
        return localizador

    def reparar(self, page: Page, selector: str, multiple: bool = False) -> str | None:
        """Aplica las reglas en orden de prioridad y devuelve el mejor selector valido."""
        ctx = ContextoReparacion(
            page=page, intencion=interpretar(selector), huella=self.almacen.huella(selector),
            multiple=multiple, cache=self.almacen.reparacion(selector), config=self.config,
        )
        mejor: tuple[float, Candidato] | None = None
        evaluados = {selector}
        for regla in self.reglas:
            try:
                candidatos = regla.candidatos(ctx)
            except PlaywrightError:
                continue
            for candidato in candidatos:
                if candidato.selector in evaluados:
                    continue
                evaluados.add(candidato.selector)
                puntaje = self._puntuar(page, candidato, ctx)
                if puntaje is None:
                    if regla.nombre == "cache":
                        self.almacen.olvidar_reparacion(selector)
                    continue
                if mejor is None or puntaje > mejor[0]:
                    mejor = (puntaje, candidato)
            if mejor and mejor[0] >= self.config.confianza_alta:
                break

        if mejor is None or mejor[0] < self.config.confianza_minima:
            return None
        puntaje, candidato = mejor
        self._notificar(page, selector, candidato, puntaje, multiple)
        return candidato.selector

    # ------------------------------------------------------------- internos
    def _puntuar(self, page: Page, candidato: Candidato, ctx: ContextoReparacion) -> float | None:
        """Valida el candidato en la pagina y calcula su confianza final (None = invalido)."""
        try:
            localizador = page.locator(candidato.selector)
            cantidad = localizador.count()
            if cantidad == 0 or (cantidad > 1 and not ctx.multiple):
                return None
            if candidato.puntaje_directo is not None:
                return candidato.puntaje_directo
            base = limpiar(ctx.huella)
            if not base:
                return candidato.confianza
            actual = localizador.first.evaluate(JS_HUELLA)
            return candidato.confianza * (0.4 + 0.6 * similitud(base, actual))
        except PlaywrightError:
            return None  # selector invalido para el motor

    def _registrar_huella(self, localizador: Locator, selector: str):
        try:
            huella = limpiar(localizador.first.evaluate(JS_HUELLA, timeout=1000))
        except PlaywrightError:
            return
        self.almacen.registrar_huella(selector, huella)

    def _notificar(self, page, selector, candidato, puntaje, multiple):
        self.almacen.registrar_reparacion(selector, candidato.selector, candidato.regla, puntaje)
        evento = EventoReparacion(
            selector_original=selector, selector_reparado=candidato.selector, regla=candidato.regla,
            confianza=round(puntaje, 3), multiple=multiple, url=page.url,
            fecha=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self.eventos.append(evento)
        for observador in self.observadores:
            observador(evento)

    # ------------------------------------------------------------ reportes
    def finalizar(self):
        """Persiste huellas/reparaciones y escribe el resumen JSON."""
        if self.config.persistir:
            self.almacen.guardar()
        ruta = self.config.ruta_reporte
        ruta.parent.mkdir(parents=True, exist_ok=True)
        resumen = {
            "habilitado": self.config.habilitado,
            "reglas": [r.nombre for r in self.reglas],
            "reparaciones": [asdict(e) for e in self.eventos],
            "no_reparados": self.fallidos,
            "sugerencias": self.sugerencias(),
        }
        ruta.write_text(json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def sugerencias(self) -> list[str]:
        unicos = {}
        for e in self.eventos:  # la primera reparacion indica la regla real
            unicos.setdefault(e.selector_original, e)
        return [f"Actualizar '{e.selector_original}' por '{e.selector_reparado}' (regla {e.regla}, "
                f"confianza {e.confianza:.0%})" for e in unicos.values()]


_instancia: SelfHealingEngine | None = None


def motor_global() -> SelfHealingEngine:
    """Motor compartido por toda la sesion de pruebas."""
    global _instancia
    if _instancia is None:
        config = ConfigSelfHealing.cargar()
        almacen = AlmacenHealing(config.ruta_directorio if config.persistir else None)
        _instancia = SelfHealingEngine(config, almacen)
    return _instancia
