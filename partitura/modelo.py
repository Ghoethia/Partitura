"""Órdenes de la taquilla y errores que distinguen negocio de infraestructura."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4


class ErrorPartitura(Exception):
    """Error de dominio de Partitura."""


class ErrorInfraestructura(ErrorPartitura):
    """La dependencia no respondió. El cortacircuito sí cuenta estos fallos."""


class ErrorTransitorio(ErrorInfraestructura):
    """Fallo breve. La política de reintento puede absorberlo."""


class ErrorProveedor(ErrorInfraestructura):
    """La pasarela está caída. No se reintenta: cuenta para abrir el circuito."""


class CircuitoAbierto(ErrorInfraestructura):
    """La llamada ni siquiera sale. Protege a la pasarela y a la taquilla."""


class RechazoPago(ErrorPartitura):
    """La pasarela respondió y negó el pago. No es una caída."""


class ErrorAforo(ErrorPartitura):
    """La localidad no está en el estado que la saga esperaba."""


@dataclass
class Orden:
    id: str
    evento: str
    comprador: str
    monto: int
    localidad: str | None = None
    estado: str = "en_curso"
    motivo: str = ""
    pasos: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @classmethod
    def nueva(cls, evento: str, comprador: str, monto: int) -> Orden:
        return cls(id=uuid4().hex[:8], evento=evento, comprador=comprador, monto=monto)

    def a_dict(self) -> dict:
        return {
            "id": self.id,
            "evento": self.evento,
            "comprador": self.comprador,
            "monto": self.monto,
            "localidad": self.localidad,
            "estado": self.estado,
            "motivo": self.motivo,
            "pasos": list(self.pasos),
            "advertencias": list(self.advertencias),
        }
