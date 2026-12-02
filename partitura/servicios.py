"""Capacidades de Partitura: cartelera, aforo y caja.

Cada clase es un límite de servicio. En el despliegue objetivo vive en su
propio contenedor; en el prototipo comparten proceso para poder sustentarlo.
"""

from __future__ import annotations

import threading

from partitura.modelo import ErrorAforo, ErrorProveedor, ErrorTransitorio, RechazoPago


class ServicioCartelera:
    """Consulta de la temporada. No reserva ni cobra."""

    def __init__(self) -> None:
        self.eventos = {
            "gala-2026": {
                "id": "gala-2026",
                "nombre": "Gala de apertura — Temporada 2026",
                "sala": "Teatro Oriental",
                "precio": 85000,
                "aforo_sala": 1200,
            }
        }

    def obtener(self, evento_id: str) -> dict:
        try:
            return self.eventos[evento_id]
        except KeyError as exc:
            raise KeyError("el evento no existe") from exc

    def precio(self, evento_id: str) -> int:
        return int(self.obtener(evento_id)["precio"])

    def listar(self) -> list[dict]:
        return [dict(evento) for evento in self.eventos.values()]


class ServicioAforo:
    """Dueño de las localidades. Solo aquí se decide si un asiento está libre."""

    def __init__(self, localidades: list[str]) -> None:
        self._lock = threading.Lock()
        self.asientos = {
            codigo: {"estado": "libre", "orden": None} for codigo in localidades
        }

    def reservar(self, orden_id: str) -> str | None:
        with self._lock:
            for codigo, asiento in self.asientos.items():
                if asiento["estado"] == "libre":
                    asiento["estado"] = "reservada"
                    asiento["orden"] = orden_id
                    return codigo
            return None

    def confirmar(self, codigo: str, orden_id: str) -> None:
        with self._lock:
            asiento = self.asientos[codigo]
            if asiento["estado"] == "vendida" and asiento["orden"] == orden_id:
                return
            if asiento["estado"] != "reservada" or asiento["orden"] != orden_id:
                raise ErrorAforo("no se puede confirmar la localidad")
            asiento["estado"] = "vendida"

    def liberar(self, codigo: str, orden_id: str) -> bool:
        """Compensación: devuelve la localidad solo si sigue reservada por esa orden."""
        with self._lock:
            asiento = self.asientos[codigo]
            if asiento["orden"] == orden_id and asiento["estado"] == "reservada":
                asiento["estado"] = "libre"
                asiento["orden"] = None
                return True
            return False

    def vendidas(self) -> int:
        with self._lock:
            return sum(item["estado"] == "vendida" for item in self.asientos.values())

    def libres(self) -> int:
        with self._lock:
            return sum(item["estado"] == "libre" for item in self.asientos.values())

    def listar(self) -> list[dict]:
        with self._lock:
            return [
                {"codigo": codigo, "estado": asiento["estado"]}
                for codigo, asiento in self.asientos.items()
            ]


class ProveedorPago:
    """Sustituto de la pasarela externa. El modo permite mostrar cada patrón."""

    def __init__(self, modo: str = "sano") -> None:
        self.modo = modo
        self.llamados = 0
        self._lock = threading.Lock()

    def cobrar(self, orden_id: str, monto: int) -> str:
        del monto
        with self._lock:
            self.llamados += 1
            numero = self.llamados
            modo = self.modo
        if modo == "rechazo":
            raise RechazoPago("pago rechazado por la pasarela")
        if modo == "caido":
            raise ErrorProveedor("pasarela no disponible")
        if modo == "transitorio" and numero <= 2:
            raise ErrorTransitorio("tiempo de espera de la pasarela")
        return f"AUT-{orden_id}"


class ServicioCaja:
    """Cobro y reembolso. El reintento vive aquí; el cortacircuito lo envuelve."""

    def __init__(self, proveedor: ProveedorPago, circuito, intentos: int = 3) -> None:
        self.proveedor = proveedor
        self.circuito = circuito
        self.intentos = intentos
        self.reembolsos: list[str] = []
        self._lock = threading.Lock()

    def cobrar(self, orden_id: str, monto: int) -> str:
        from partitura.patrones import reintentar

        def intento() -> str:
            return reintentar(
                lambda: self.proveedor.cobrar(orden_id, monto),
                intentos=self.intentos,
            )

        return self.circuito.ejecutar(intento)

    def reembolsar(self, orden_id: str, autorizacion: str) -> None:
        with self._lock:
            self.reembolsos.append(f"{orden_id}:{autorizacion}")


class SuscriptorAviso:
    """Recibe la boleta emitida. No participa en la consistencia de la venta."""

    def __init__(self) -> None:
        self.avisos: list[dict] = []
        self._lock = threading.Lock()

    def __call__(self, evento: dict) -> None:
        with self._lock:
            self.avisos.append(dict(evento))
