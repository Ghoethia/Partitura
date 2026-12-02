"""Pruebas de los patrones de Partitura. Uso: python -m unittest partitura.pruebas"""

from __future__ import annotations

import unittest

from partitura.escenarios import ejecutar_todos
from partitura.sistema import Sistema


def _por_id() -> dict:
    return {item["id"]: item for item in ejecutar_todos()["escenarios"]}


class PruebasPartitura(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.datos = _por_id()

    def test_estreno_sano_confirma_todas_las_localidades(self) -> None:
        estable = self.datos["estable"]
        self.assertEqual(estable["confirmadas"], 8)
        self.assertEqual(estable["vendidas"], 8)
        self.assertEqual(estable["llamados_pasarela"], 8)
        self.assertEqual(estable["circuito"], "cerrado")
        self.assertEqual(estable["avisos"], 8)

    def test_el_rechazo_de_negocio_no_abre_el_circuito(self) -> None:
        rechazo = self.datos["rechazo"]
        self.assertEqual(rechazo["compensadas"], 1)
        self.assertEqual(rechazo["vendidas"], 0)
        self.assertEqual(rechazo["libres"], 4)
        self.assertEqual(rechazo["circuito"], "cerrado")
        self.assertEqual(rechazo["fallos_circuito"], 0)
        self.assertIn("liberar_reserva", rechazo["ejemplo"]["pasos"][-1])

    def test_el_reintento_absorbe_el_fallo_transitorio(self) -> None:
        transitorio = self.datos["transitorio"]
        self.assertEqual(transitorio["confirmadas"], 1)
        self.assertEqual(transitorio["llamados_pasarela"], 3)
        self.assertEqual(transitorio["circuito"], "cerrado")
        self.assertEqual(transitorio["fallos_circuito"], 0)

    def test_la_caida_abre_el_circuito_y_la_cuarta_no_llama(self) -> None:
        caido = self.datos["caido"]
        self.assertEqual(caido["compensadas"], 4)
        self.assertEqual(caido["vendidas"], 0)
        self.assertEqual(caido["llamados_pasarela"], 3)
        self.assertEqual(caido["circuito"], "abierto")
        self.assertIn("circuito abierto", caido["ejemplo"]["motivo"])

    def test_el_semiabierto_cierra_cuando_la_pasarela_responde(self) -> None:
        recuperacion = self.datos["recuperacion"]
        self.assertEqual(recuperacion["ejemplo"]["estado"], "confirmada")
        self.assertEqual(recuperacion["circuito"], "cerrado")
        self.assertEqual(recuperacion["vendidas"], 1)
        self.assertEqual(recuperacion["llamados_pasarela"], 4)

    def test_el_aviso_no_revierte_la_venta(self) -> None:
        aviso = self.datos["aviso"]
        self.assertEqual(aviso["ejemplo"]["estado"], "confirmada")
        self.assertEqual(aviso["vendidas"], 1)
        self.assertIn("aviso_publicado", aviso["ejemplo"]["pasos"])
        self.assertIn("buzón no disponible", aviso["ejemplo"]["advertencias"])

    def test_la_confirmacion_fallida_reembolsa_y_libera(self) -> None:
        reembolso = self.datos["reembolso"]
        self.assertEqual(reembolso["compensadas"], 1)
        self.assertEqual(reembolso["reembolsos"], 1)
        self.assertEqual(reembolso["vendidas"], 0)
        self.assertEqual(reembolso["libres"], 4)
        self.assertIn("compensada:reembolso", reembolso["ejemplo"]["pasos"])

    def test_veinticinco_hilos_no_venden_la_misma_localidad(self) -> None:
        carrera = self.datos["concurrencia"]
        self.assertEqual(carrera["confirmadas"], 10)
        self.assertEqual(carrera["rechazadas"], 15)
        self.assertEqual(carrera["vendidas"], 10)
        self.assertEqual(len(carrera["localidades_confirmadas"]), 10)
        self.assertEqual(len(set(carrera["localidades_confirmadas"])), 10)

    def test_la_puerta_exige_comprador_y_evento(self) -> None:
        sistema = Sistema.demo(asientos=2)
        with self.assertRaises(ValueError):
            sistema.comprar("   ")
        with self.assertRaises(ValueError):
            sistema.puerta.comprar("no-existe", "Ana Ríos")

    def test_sin_cupo_no_vuelve_a_llamar_a_la_pasarela(self) -> None:
        sistema = Sistema.demo(asientos=1)
        self.assertEqual(sistema.comprar("Ana Ríos").estado, "confirmada")
        agotada = sistema.comprar("Luis Peña")
        self.assertEqual(agotada.estado, "rechazada")
        self.assertEqual(agotada.motivo, "sin disponibilidad")
        self.assertEqual(sistema.caja.proveedor.llamados, 1)


if __name__ == "__main__":
    unittest.main()
