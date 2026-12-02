"""Escenarios medidos que alimentan el informe y las pruebas."""

from __future__ import annotations

import threading

from partitura.modelo import ErrorAforo
from partitura.servicios import ServicioAforo
from partitura.sistema import RelojManual, Sistema, codigos


class _AforoQueNoConfirma(ServicioAforo):
    def confirmar(self, codigo: str, orden_id: str) -> None:
        raise ErrorAforo("no se pudo confirmar la localidad")


def _resumir(sistema: Sistema, ordenes: list, identificador: str, titulo: str) -> dict:
    confirmadas = [orden for orden in ordenes if orden.estado == "confirmada"]
    return {
        "id": identificador,
        "titulo": titulo,
        "ordenes": len(ordenes),
        "confirmadas": len(confirmadas),
        "compensadas": sum(orden.estado == "compensada" for orden in ordenes),
        "rechazadas": sum(orden.estado == "rechazada" for orden in ordenes),
        "vendidas": sistema.aforo.vendidas(),
        "libres": sistema.aforo.libres(),
        "circuito": sistema.caja.circuito.estado,
        "fallos_circuito": sistema.caja.circuito.fallos,
        "llamados_pasarela": sistema.caja.proveedor.llamados,
        "reembolsos": len(sistema.caja.reembolsos),
        "avisos": len(sistema.aviso.avisos),
        "localidades_confirmadas": sorted(
            orden.localidad for orden in confirmadas if orden.localidad
        ),
        "ejemplo": ordenes[-1].a_dict() if ordenes else None,
    }


def escenario_estable() -> dict:
    sistema = Sistema.demo(asientos=8, modo="sano")
    ordenes = [sistema.comprar(f"Comprador {indice}") for indice in range(1, 9)]
    return _resumir(sistema, ordenes, "estable", "Estreno con pasarela sana")


def escenario_rechazo() -> dict:
    sistema = Sistema.demo(asientos=4, modo="rechazo")
    orden = sistema.comprar("Luis Peña")
    return _resumir(sistema, [orden], "rechazo", "Pago rechazado")


def escenario_transitorio() -> dict:
    sistema = Sistema.demo(asientos=4, modo="transitorio")
    orden = sistema.comprar("Marta Gil")
    return _resumir(sistema, [orden], "transitorio", "Fallo transitorio absorbido")


def escenario_caido() -> dict:
    reloj = RelojManual()
    sistema = Sistema.demo(asientos=4, modo="caido", enfriamiento=30, reloj=reloj)
    ordenes = [sistema.comprar(f"Caída {indice}") for indice in range(1, 5)]
    return _resumir(sistema, ordenes, "caido", "Pasarela caída y circuito abierto")


def escenario_recuperacion() -> dict:
    reloj = RelojManual()
    sistema = Sistema.demo(asientos=4, modo="caido", enfriamiento=5, reloj=reloj)
    previas = [sistema.comprar(f"Caída {indice}") for indice in range(1, 4)]
    sistema.caja.proveedor.modo = "sano"
    reloj.avanzar(5)
    recuperada = sistema.comprar("Ana Ríos")
    return _resumir(
        sistema,
        previas + [recuperada],
        "recuperacion",
        "Prueba del semiabierto y cierre",
    )


def escenario_aviso() -> dict:
    sistema = Sistema.demo(asientos=4, modo="sano")

    def buzon_caido(_evento: dict) -> None:
        raise RuntimeError("buzón no disponible")

    sistema.bus.suscribir(buzon_caido)
    orden = sistema.comprar("Ana Ríos")
    return _resumir(sistema, [orden], "aviso", "El aviso falla y la venta permanece")


def escenario_reembolso() -> dict:
    sistema = Sistema.demo(asientos=4, aforo=_AforoQueNoConfirma(codigos(4)))
    orden = sistema.comprar("Ana Ríos")
    return _resumir(sistema, [orden], "reembolso", "Confirmación fallida y reembolso")


def escenario_concurrencia() -> dict:
    sistema = Sistema.demo(asientos=10, modo="sano")
    barrera = threading.Barrier(25)
    ordenes: list = []
    guarda = threading.Lock()

    def trabajo(indice: int) -> None:
        barrera.wait(timeout=5)
        orden = sistema.comprar(f"Hilo {indice}")
        with guarda:
            ordenes.append(orden)

    hilos = [threading.Thread(target=trabajo, args=(indice,)) for indice in range(25)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=10)
        if hilo.is_alive():
            raise TimeoutError("la compra concurrente no terminó")
    return _resumir(
        sistema,
        ordenes,
        "concurrencia",
        "Veinticinco compras sobre diez localidades",
    )


def ejecutar_todos() -> dict:
    escenarios = [
        escenario_estable(),
        escenario_rechazo(),
        escenario_transitorio(),
        escenario_caido(),
        escenario_recuperacion(),
        escenario_aviso(),
        escenario_reembolso(),
        escenario_concurrencia(),
    ]
    return {"caso": "Partitura", "empresa": "Casa Lírica Andina", "escenarios": escenarios}


def tabla(datos: dict) -> str:
    lineas = [
        f"{'Escenario':<42} {'Conf.':>6} {'Comp.':>6} {'Rech.':>6} {'Vend.':>6} {'Llam.':>6} Circuito"
    ]
    for item in datos["escenarios"]:
        lineas.append(
            f"{item['titulo']:<42} {item['confirmadas']:>6} {item['compensadas']:>6} "
            f"{item['rechazadas']:>6} {item['vendidas']:>6} {item['llamados_pasarela']:>6} "
            f"{item['circuito']}"
        )
    return "\n".join(lineas)
