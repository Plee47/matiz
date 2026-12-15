"""Monta o site e serve em http://localhost:8000 para ver a página no seu computador.

python scripts/servir.py [porta]
"""

import functools
import http.server
import sys

from montar_site import SAIDA, montar


class SemCache(http.server.SimpleHTTPRequestHandler):
    """Sem cache, para cada mudança aparecer ao recarregar a página."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    montar()
    servidor = http.server.ThreadingHTTPServer(
        ("127.0.0.1", porta), functools.partial(SemCache, directory=SAIDA)
    )
    print(f"Abra http://localhost:{porta}  (Ctrl+C para sair)")
    servidor.serve_forever()
