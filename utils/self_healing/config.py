"""Configuracion del self-healing: self_healing.json + variables de entorno."""
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]


@dataclass
class ConfigSelfHealing:
    habilitado: bool = True
    # Tiempo que se espera al localizador original antes de intentar repararlo.
    timeout_primario_ms: int = 5000
    # Confianza minima (0..1) para aceptar una reparacion.
    confianza_minima: float = 0.6
    # Si un candidato alcanza esta confianza no se evaluan mas reglas.
    confianza_alta: float = 0.9
    umbral_similitud: float = 0.65
    margen_ambiguedad: float = 0.05
    limite_escaneo: int = 5000
    persistir: bool = True
    directorio: str = ".self-healing"
    reporte_json: str = "reports/self-healing.json"
    reglas: dict = field(default_factory=dict)  # nombre_regla -> bool

    def regla_habilitada(self, nombre: str) -> bool:
        return self.reglas.get(nombre, True)

    @property
    def ruta_directorio(self) -> Path:
        return RAIZ_PROYECTO / self.directorio

    @property
    def ruta_reporte(self) -> Path:
        return RAIZ_PROYECTO / self.reporte_json

    @classmethod
    def cargar(cls, archivo: Path | None = None) -> "ConfigSelfHealing":
        archivo = archivo or RAIZ_PROYECTO / "self_healing.json"
        datos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
        conocidos = {k: v for k, v in datos.items() if k in cls.__dataclass_fields__}
        config = cls(**conocidos)

        entorno = os.getenv("SELF_HEALING")
        if entorno is not None:
            config.habilitado = entorno.strip().lower() not in ("0", "false", "off", "no")
        if os.getenv("SELF_HEALING_TIMEOUT_MS"):
            config.timeout_primario_ms = int(os.environ["SELF_HEALING_TIMEOUT_MS"])
        return config
