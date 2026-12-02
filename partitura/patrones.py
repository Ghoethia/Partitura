"""Patrones de la compra: saga, cortacircuito, reintento, publicación y puerta."""

from __future__ import annotations

import threading
import time

from partitura.modelo import (
    CircuitoAbierto,
    ErrorAforo,
    ErrorInfraestructura,
    ErrorTransitorio,
    Orden,
    RechazoPago,
)
from partitura.servicios import ServicioAforo, ServicioCaja, ServicioCartelera


def reintentar(operacion, intentos: int = 3):
    """Reintenta solo fallos transitorios. El rechazo de negocio sale al primero."""
    ultimo: Exception | None = None
    for intento in range(1, intentos + 1):
        try:
            return operacion()
        except ErrorTransitorio as exc:
            ultimo = exc
            if intento == intentos:
                raise
    raise ultimo  # pragma: no cover


class Cortacircuitos:
    """Estados cerrado, abierto y semiabierto (Nygard, 2018; Fowler, 2014)."""

    def __init__(self, umbral: int = 3, enfriamiento: float = 5.0, reloj=None) -> None:
        self.umbral = umbral
        self.enfriamiento = enfriamiento
        self.reloj = reloj or time.monotonic
        self.estado = "cerrado"
        self.fallos = 0
        self.abierto_desde = 0.0
        self._lock = threading.Lock()

    def ejecutar(self, operacion):
        with self._lock:
            ahora = self.reloj()
            if self.estado == "abierto":
                if ahora - self.abierto_desde < self.enfriamiento:
                    raise CircuitoAbierto(
                        "circuito abierto: la pasarela se aísla hasta el enfriamiento"
                    )
                self.estado = "semiabierto"
        try:
            resultado = operacion()
        except ErrorInfraestructura as exc:
            if isinstance(exc, CircuitoAbierto):
                raise
            with self._lock:
                self.fallos += 1
                if self.estado == "semiabierto" or self.fallos >= self.umbral:
                    self.estado = "abierto"
                    self.abierto_desde = self.reloj()
            raise
        else:
            with self._lock:
                self.fallos = 0
                self.estado = "cerrado"
            return resultado


class BusEventos:
    """Publicador. Un suscriptor que falla no deshace a los demás ni a la venta."""

    def __init__(self) -> None:
        self._suscriptores: list = []
        self._lock = threading.Lock()

    def suscribir(self, suscriptor) -> None:
        with self._lock:
            self._suscriptores.append(suscriptor)

    def publicar(self, evento: dict) -> list[str]:
        with self._lock:
            suscriptores = list(self._suscriptores)
        advertencias: list[str] = []
        for suscriptor in suscriptores:
            try:
                suscriptor(evento)
            except Exception as exc:
                advertencias.append(str(exc))
        return advertencias


class OrquestadorCompra:
    """Saga orquestada de la boleta: reservar, cobrar, confirmar y avisar.

    Si el cobro falla, libera la reserva. Si la confirmación falla después
    del cobro, reembolsa y libera. El aviso queda fuera de esa consistencia.
    """

    def __init__(self, aforo: ServicioAforo, caja: ServicioCaja, bus: BusEventos) -> None:
        self.aforo = aforo
        self.caja = caja
        self.bus = bus

    def comprar(self, evento: str, comprador: str, monto: int) -> Orden:
        orden = Orden.nueva(evento, comprador, monto)
        codigo = self.aforo.reservar(orden.id)
        if codigo is None:
            orden.estado = "rechazada"
            orden.motivo = "sin disponibilidad"
            orden.pasos.append("rechazada:sin_disponibilidad")
            return orden
        orden.localidad = codigo
        orden.pasos.append("reservada")
        try:
            autorizacion = self.caja.cobrar(orden.id, monto)
        except (ErrorInfraestructura, RechazoPago) as exc:
            self.aforo.liberar(codigo, orden.id)
            orden.pasos.append("compensada:liberar_reserva")
            orden.estado = "compensada"
            orden.motivo = str(exc)
            return orden
        orden.pasos.append(f"cobrada:{autorizacion}")
        try:
            self.aforo.confirmar(codigo, orden.id)
        except ErrorAforo as exc:
            self.caja.reembolsar(orden.id, autorizacion)
            self.aforo.liberar(codigo, orden.id)
            orden.pasos.append("compensada:reembolso")
            orden.estado = "compensada"
            orden.motivo = str(exc)
            return orden
        orden.pasos.append("confirmada")
        orden.advertencias = self.bus.publicar(
            {
                "tipo": "boleta_emitida",
                "orden": orden.id,
                "comprador": comprador,
                "localidad": codigo,
                "evento": evento,
            }
        )
        orden.pasos.append("aviso_publicado")
        orden.estado = "confirmada"
        return orden


class PuertaEnlace:
    """Única entrada de la taquilla. Oculta la saga a quien compra."""

    def __init__(self, orquestador: OrquestadorCompra, cartelera: ServicioCartelera) -> None:
        self.orquestador = orquestador
        self.cartelera = cartelera
        self.ordenes: list[Orden] = []
        self._lock = threading.Lock()

    def comprar(self, evento: str, comprador: str) -> Orden:
        nombre = comprador.strip()
        if not nombre:
            raise ValueError("el comprador es obligatorio")
        try:
            monto = self.cartelera.precio(evento)
        except KeyError as exc:
            raise ValueError("el evento no existe") from exc
        orden = self.orquestador.comprar(evento, nombre, monto)
        with self._lock:
            self.ordenes.append(orden)
        return orden

    def recientes(self, cantidad: int = 6) -> list[Orden]:
        with self._lock:
            return list(self.ordenes[-cantidad:])
