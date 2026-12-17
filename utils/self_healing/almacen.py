"""Persistencia de huellas (linea base) y reparaciones entre ejecuciones."""
import json
from datetime import datetime, timezone
from pathlib import Path


class AlmacenHealing:
    def __init__(self, directorio: Path | None = None):
        self.directorio = directorio
        self.huellas: dict = {}
        self.reparaciones: dict = {}
        self._cambios = False
        if directorio:
            self.huellas = self._leer("huellas.json")
            self.reparaciones = self._leer("reparaciones.json")

    def _leer(self, nombre: str) -> dict:
        ruta = self.directorio / nombre
        try:
            return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def huella(self, selector: str) -> dict:
        return self.huellas.get(selector, {})

    def registrar_huella(self, selector: str, huella: dict):
        if huella and self.huellas.get(selector) != huella:
            self.huellas[selector] = huella
            self._cambios = True

    def reparacion(self, selector: str) -> dict:
        return self.reparaciones.get(selector, {})

    def registrar_reparacion(self, original: str, reparado: str, regla: str, confianza: float):
        previa = self.reparaciones.get(original, {})
        misma = previa.get("selector") == reparado
        veces = previa.get("veces", 0) + 1 if misma else 1
        if misma and regla == "cache":
            # se conserva la regla que hizo la reparacion original
            regla, confianza = previa.get("regla", regla), previa.get("confianza", confianza)
        self.reparaciones[original] = {
            "selector": reparado, "regla": regla, "confianza": round(confianza, 3), "veces": veces,
            "ultima_vez": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._cambios = True

    def olvidar_reparacion(self, original: str):
        if self.reparaciones.pop(original, None) is not None:
            self._cambios = True

    def guardar(self):
        if not (self.directorio and self._cambios):
            return
        self.directorio.mkdir(parents=True, exist_ok=True)
        for nombre, datos in (("huellas.json", self.huellas), ("reparaciones.json", self.reparaciones)):
            (self.directorio / nombre).write_text(
                json.dumps(datos, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        self._cambios = False
