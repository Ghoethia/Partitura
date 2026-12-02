"""Prototipo HTTP de Partitura. Uso: python -m partitura.servidor"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from partitura.sistema import EVENTO, Sistema

WEB = Path(__file__).resolve().parent / "web"
ESTADO = {"sistema": Sistema.demo()}
MODOS = {"sano", "rechazo", "caido", "transitorio"}


def estado_publico() -> dict:
    sistema = ESTADO["sistema"]
    return {
        "evento": sistema.cartelera.obtener(EVENTO),
        "localidades": sistema.aforo.listar(),
        "circuito": sistema.caja.circuito.estado,
        "fallos": sistema.caja.circuito.fallos,
        "modo": sistema.caja.proveedor.modo,
        "llamados": sistema.caja.proveedor.llamados,
        "enfriamiento": sistema.caja.circuito.enfriamiento,
        "ordenes": [orden.a_dict() for orden in reversed(sistema.puerta.recientes())],
    }


class Manejador(BaseHTTPRequestHandler):
    def log_message(self, formato: str, *args) -> None:
        return

    def _json(self, carga: dict, codigo: int = 200) -> None:
        cuerpo = json.dumps(carga, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer(self) -> dict:
        longitud = int(self.headers.get("Content-Length", "0") or 0)
        if longitud <= 0:
            return {}
        bruto = self.rfile.read(longitud)
        return json.loads(bruto.decode("utf-8"))

    def do_GET(self) -> None:
        ruta = urlparse(self.path).path
        if ruta in {"/", "/index.html"}:
            pagina = (WEB / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(pagina)))
            self.end_headers()
            self.wfile.write(pagina)
            return
        if ruta == "/api/estado":
            self._json(estado_publico())
            return
        if ruta == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        self._json({"error": "no encontrado"}, 404)

    def do_POST(self) -> None:
        ruta = urlparse(self.path).path
        try:
            cuerpo = self._leer()
        except json.JSONDecodeError:
            self._json({"error": "json inválido"}, 400)
            return
        sistema = ESTADO["sistema"]
        if ruta == "/api/comprar":
            try:
                orden = sistema.comprar(str(cuerpo.get("comprador", "")))
            except ValueError as exc:
                self._json({"error": str(exc)}, 400)
                return
            self._json({"orden": orden.a_dict(), "estado": estado_publico()})
            return
        if ruta == "/api/modo":
            modo = str(cuerpo.get("modo", ""))
            if modo not in MODOS:
                self._json({"error": "modo no reconocido"}, 400)
                return
            sistema.caja.proveedor.modo = modo
            self._json(estado_publico())
            return
        if ruta == "/api/reiniciar":
            ESTADO["sistema"] = Sistema.demo()
            self._json(estado_publico())
            return
        self._json({"error": "no encontrado"}, 404)


def main() -> None:
    puerto = int(os.environ.get("PORT", "8080"))
    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Manejador)
    print(f"Partitura en http://127.0.0.1:{puerto}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
