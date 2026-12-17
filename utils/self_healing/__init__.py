"""Self-healing basado en reglas para los localizadores de la suite."""
from .config import ConfigSelfHealing
from .almacen import AlmacenHealing
from .motor import EventoReparacion, SelfHealingEngine, motor_global
from .reglas import REGLAS, Candidato, ContextoReparacion, Regla

__all__ = [
    "ConfigSelfHealing", "AlmacenHealing", "EventoReparacion",
    "SelfHealingEngine", "motor_global", "REGLAS", "Candidato", "ContextoReparacion", "Regla",
]
