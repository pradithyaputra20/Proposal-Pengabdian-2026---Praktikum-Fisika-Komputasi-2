"""CLI entrypoint to run the local Smart Integrated Power Grid & Bug Preventer server."""

from __future__ import annotations

import argparse
import errno
import sys
import threading
from pathlib import Path

from .server import GridHTTPServer, run_simulation_loop
from .service import GridControllerService

DEFAULT_PORT = 8000
MAX_FALLBACK_OFFSET = 20


def bind_grid_server(
    host: str,
    requested_port: int | None,
    service: GridControllerService,
    frontend_dir: Path,
) -> tuple[GridHTTPServer, bool]:
    """Bind GridHTTPServer, auto-selecting a free port when requested_port is None and 8000 is busy."""
    if requested_port is not None:
        return GridHTTPServer((host, requested_port), service=service, frontend_dir=frontend_dir), False

    candidates = [DEFAULT_PORT + offset for offset in range(MAX_FALLBACK_OFFSET + 1)] + [0]
    last_exc: OSError | None = None
    for idx, port in enumerate(candidates):
        try:
            srv = GridHTTPServer((host, port), service=service, frontend_dir=frontend_dir)
            return srv, idx > 0
        except OSError as exc:
            last_exc = exc
            if exc.errno not in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", 10048)):
                raise
    assert last_exc is not None
    raise last_exc


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Smart Integrated Power Grid & Bug Preventer Local Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help=f"Port HTTP lokal (default: {DEFAULT_PORT}, otomatis mencari port kosong jika sedang dipakai)",
    )
    parser.add_argument("--db", default="backend/data/grid_prototype.db")
    parser.add_argument("--frontend", default="frontend")
    args = parser.parse_args(argv)

    service = GridControllerService(db_path=args.db)
    stop_event = threading.Event()
    server: GridHTTPServer | None = None
    try:
        frontend_dir = Path(args.frontend).resolve()
        try:
            server, used_fallback = bind_grid_server(
                host=args.host,
                requested_port=args.port,
                service=service,
                frontend_dir=frontend_dir,
            )
        except OSError as exc:
            target_port = args.port if args.port is not None else DEFAULT_PORT
            print(
                f"[GridMaster] Port {args.host}:{target_port} sedang digunakan ({exc.strerror}). "
                f"Jalankan `python3 run_local.py` tanpa --port untuk memilih port kosong otomatis, "
                f"atau gunakan `--port 8765`.",
                file=sys.stderr,
            )
            raise SystemExit(1) from None

        bound_host, bound_port = server.server_address[:2]
        if used_fallback:
            print(
                f"[GridMaster] Port {DEFAULT_PORT} sedang digunakan proses lain -> "
                f"beralih otomatis ke port {bound_port}."
            )

        sim_thread = threading.Thread(
            target=run_simulation_loop,
            args=(service, stop_event, 1.0),
            daemon=True,
        )
        sim_thread.start()

        print(f"[GridMaster] Local server listening at http://{bound_host}:{bound_port} (DB: {args.db})")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[GridMaster] Shutting down...")
    finally:
        stop_event.set()
        if server is not None:
            server.shutdown()
            server.server_close()
        service.close()


if __name__ == "__main__":
    main()
