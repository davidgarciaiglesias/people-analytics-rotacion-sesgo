"""Aplicación visual local para explorar la auditoría sintética de sesgo."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from auditoria_v2 import SimulationConfig, run_audit  # noqa: E402


class DashboardHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if urlparse(self.path).path not in ("/", "/index.html"):
            self._send(404, b"No encontrado", "text/plain; charset=utf-8")
            return
        page = (ROOT / "src" / "dashboard.html").read_bytes()
        self._send(200, page, "text/html; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/api/audit":
            self._send(404, b'{"error":"No encontrado"}', "application/json")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 10_000:
                raise ValueError("La solicitud es demasiado grande")
            payload = json.loads(self.rfile.read(length) or b"{}")
            config = SimulationConfig(
                n_employees=int(payload.get("n_employees", 1500)),
                seed=int(payload.get("seed", 2026)),
                penalty_women=float(payload.get("penalty_women", 0.30)),
                penalty_reduced_hours=float(payload.get("penalty_reduced_hours", 0.20)),
            )
            result: dict[str, Any] = run_audit(config)
            body = json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            body = json.dumps({"error": str(error)}, ensure_ascii=False).encode("utf-8")
            self._send(400, body, "application/json; charset=utf-8")
        except Exception as error:  # Evita devolver trazas técnicas al navegador.
            body = json.dumps({"error": f"No se pudo completar la auditoría: {error}"},
                              ensure_ascii=False).encode("utf-8")
            self._send(500, body, "application/json; charset=utf-8")

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[dashboard] {self.address_string()} - {format % args}")


def main() -> None:
    address = ("127.0.0.1", 8501)
    server = ThreadingHTTPServer(address, DashboardHandler)
    print("Panel listo en http://127.0.0.1:8501 (Ctrl+C para detenerlo)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPanel detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
