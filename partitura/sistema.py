"""Composición de Partitura. Un solo lugar decide cómo se conectan los servicios."""

from __future__ import annotations

from partitura.modelo import Orden
from partitura.patrones import BusEventos, Cortacircuitos, OrquestadorCompra, PuertaEnlace
from partitura.servicios import (
    ProveedorPago,
    ServicioAforo,
    ServicioCaja,
    ServicioCartelera,
    SuscriptorAviso,
)

EVENTO = "gala-2026"


class RelojManual:
    """Reloj inyectable para probar el enfriamiento sin esperar segundos reales."""

    def __init__(self, ahora: float = 0.0) -> None:
        self.ahora = ahora

    def __call__(self) -> float:
        return self.ahora

    def avanzar(self, segundos: float) -> None:
        self.ahora += segundos


def codigos(cantidad: int) -> list[str]:
    return [f"A{indice}" for indice in range(1, cantidad + 1)]


class Sistema:
    def __init__(self, aforo, caja, bus, aviso, orquestador, puerta, cartelera) -> None:
        self.aforo = aforo
        self.caja = caja
        self.bus = bus
        self.aviso = aviso
        self.orquestador = orquestador
        self.puerta = puerta
        self.cartelera = cartelera

    @classmethod
    def demo(
        cls,
        asientos: int = 12,
        modo: str = "sano",
        enfriamiento: float = 5.0,
        reloj=None,
        umbral: int = 3,
        aforo: ServicioAforo | None = None,
    ) -> Sistema:
        cartelera = ServicioCartelera()
        aforo = aforo or ServicioAforo(codigos(asientos))
        proveedor = ProveedorPago(modo)
        circuito = Cortacircuitos(umbral=umbral, enfriamiento=enfriamiento, reloj=reloj)
        caja = ServicioCaja(proveedor, circuito)
        bus = BusEventos()
        aviso = SuscriptorAviso()
        bus.suscribir(aviso)
        orquestador = OrquestadorCompra(aforo, caja, bus)
        puerta = PuertaEnlace(orquestador, cartelera)
        return cls(aforo, caja, bus, aviso, orquestador, puerta, cartelera)

    def comprar(self, comprador: str, evento: str = EVENTO) -> Orden:
        return self.puerta.comprar(evento, comprador)
