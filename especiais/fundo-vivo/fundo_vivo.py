"""Fundo Vivo: toca vídeos de fundo (live wallpapers) em tela cheia no projetor.

Feito para ficar por trás do Louvor JA (que tem fundo transparente e fica sempre na frente).
Só Python (biblioteca padrão) + HTML/CSS/JS. Reaproveita o appwindow.py do NexStage para abrir as janelas
sem barra do navegador. Os vídeos ficam numa pasta; o painel mostra uma miniatura de cada um e um clique troca.

Pasta dos vídeos (padrão): ~/FundoVivo/videos   (mude com a variável FUNDO_VIVO_HOME)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))  # appwindow.py fica na raiz do repositório do NexStage
import appwindow  # noqa: E402

WEB = HERE / "web"
HOME = Path(os.environ.get("FUNDO_VIVO_HOME") or Path.home() / "FundoVivo")
VIDEOS = HOME / "videos"
THUMBS = HOME / "thumbs"
SETTINGS = HOME / "settings.json"
VIDEO_SUFFIXES = {".mp4", ".webm", ".mov", ".m4v", ".mkv"}
MAX_UPLOAD = 4 * 1024 * 1024 * 1024
DEFAULT_PORT = 4320


class Store:
    def __init__(self) -> None:
        VIDEOS.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Condition()
        self.revision = 1
        self.state: dict[str, Any] = {"video": "", "black": False}
        self.settings: dict[str, Any] = {"monitor": 0}
        try:
            saved = json.loads(SETTINGS.read_text(encoding="utf-8"))
            self.settings["monitor"] = int(saved.get("monitor", 0))
            self.state["video"] = str(saved.get("video", ""))
        except (OSError, ValueError, TypeError):
            pass
        if self.state["video"] and not (VIDEOS / self.state["video"]).is_file():
            self.state["video"] = ""

    def save(self) -> None:
        payload = {"monitor": self.settings["monitor"], "video": self.state["video"]}
        temporary = SETTINGS.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, SETTINGS)

    def update(self, **changes: Any) -> dict[str, Any]:
        with self.lock:
            self.state.update(changes)
            self.revision += 1
            self.lock.notify_all()
            snapshot = {"revision": self.revision, **self.state}
        self.save()
        return snapshot

    def wait(self, since: int, timeout: float = 20.0) -> dict[str, Any]:
        with self.lock:
            if self.revision <= since:
                self.lock.wait(timeout)
            return {"revision": self.revision, **self.state}


STORE = Store()
_thumb_lock = threading.Lock()


def safe_name(name: str) -> str:
    return Path(urllib.parse.unquote(name)).name.strip()


def list_videos() -> list[dict[str, Any]]:
    items = []
    for path in sorted(VIDEOS.iterdir(), key=lambda item: item.name.lower()):
        if path.is_file() and path.suffix.lower() in VIDEO_SUFFIXES:
            items.append({"name": path.name, "size": path.stat().st_size})
    return items


def find_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:  # o NexStage instalado traz o ffmpeg dentro do imageio-ffmpeg
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        return None


def thumbnail(source: Path) -> Path | None:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return None
    stat = source.stat()
    key = hashlib.sha1(source.name.encode()).hexdigest()[:16]
    thumb = THUMBS / f"{key}-{stat.st_size}-{int(stat.st_mtime)}.jpg"
    with _thumb_lock:
        if thumb.is_file():
            return thumb
        THUMBS.mkdir(parents=True, exist_ok=True)
        for old in THUMBS.glob(f"{key}-*"):
            old.unlink(missing_ok=True)
        temporary = thumb.with_name(thumb.stem + ".tmp.jpg")
        flags = 0x08000000 if sys.platform == "win32" else 0  # sem janela de console no Windows
        for position in ("1", "0"):
            subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", position, "-i", str(source),
                 "-frames:v", "1", "-vf", "scale=480:-2", str(temporary)],
                capture_output=True, timeout=60, creationflags=flags,
            )
            if temporary.is_file() and temporary.stat().st_size > 0:
                os.replace(temporary, thumb)
                return thumb
        temporary.unlink(missing_ok=True)
    return None


def open_projection(base_url: str) -> bool:
    return appwindow.open_window(base_url + "/player", HOME / "browser", "projection", appwindow.pick_monitor(int(STORE.settings["monitor"])))


class Handler(BaseHTTPRequestHandler):
    server_version = "FundoVivo/1.0"

    def log_message(self, *_args: Any) -> None:
        return

    def send_json(self, payload: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_file(self, target: Path, cache: int = 0, ranges: bool = False) -> None:
        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        size = target.stat().st_size
        start, end, status = 0, size - 1, HTTPStatus.OK
        header = self.headers.get("Range") if ranges else None
        if header:
            match = re.match(r"bytes=(\d*)-(\d*)", header)
            if match and (match.group(1) or match.group(2)):
                if match.group(1):
                    start = int(match.group(1))
                    end = min(int(match.group(2)), size - 1) if match.group(2) else size - 1
                else:
                    start = max(0, size - int(match.group(2)))
                if start > end or start >= size:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                status = HTTPStatus.PARTIAL_CONTENT
        self.send_response(status)
        self.send_header("Content-Type", mimetypes.guess_type(target.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", f"public, max-age={cache}" if cache else "no-cache")
        if ranges:
            self.send_header("Accept-Ranges", "bytes")
        if status == HTTPStatus.PARTIAL_CONTENT:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with target.open("rb") as source:
                source.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = source.read(min(256 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # o navegador cancelou (troca de vídeo): normal

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path, query = parsed.path, urllib.parse.parse_qs(parsed.query)
        if path == "/":
            self.serve_file(WEB / "index.html")
        elif path == "/player":
            self.serve_file(WEB / "player.html")
        elif path == "/api/state":
            self.send_json(STORE.wait(int(query.get("since", ["0"])[0])))
        elif path == "/api/videos":
            self.send_json({
                "videos": list_videos(), "folder": str(VIDEOS), "projectionOpen": appwindow.is_open("projection"),
                "monitors": appwindow.monitors(), "monitor": STORE.settings["monitor"], "browser": bool(appwindow.find_browser()),
                **STORE.state,
            })
        elif path.startswith("/video/"):
            target = VIDEOS / safe_name(path[len("/video/"):])
            if target.parent.resolve() != VIDEOS.resolve():
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            self.serve_file(target, ranges=True)
        elif path.startswith("/thumb/"):
            source = VIDEOS / safe_name(path[len("/thumb/"):])
            thumb = thumbnail(source) if source.is_file() and source.parent.resolve() == VIDEOS.resolve() else None
            if thumb:
                self.serve_file(thumb, cache=3600)
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        try:
            data = json.loads(self.rfile.read(min(length, 1_000_000)) or b"{}")
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        if path == "/api/upload":
            self.handle_upload(urllib.parse.parse_qs(parsed.query).get("name", [""])[0])
            return
        payload = self.read_json()
        if path == "/api/play":
            name = safe_name(str(payload.get("name", "")))
            if name and not (VIDEOS / name).is_file():
                self.send_json({"error": "Vídeo não encontrado."}, HTTPStatus.NOT_FOUND)
                return
            self.send_json(STORE.update(video=name, black=False))
        elif path == "/api/black":
            self.send_json(STORE.update(black=bool(payload.get("black"))))
        elif path == "/api/monitor":
            STORE.settings["monitor"] = max(0, int(payload.get("monitor") or 0))
            STORE.save()
            self.send_json({"ok": True})
        elif path == "/api/projection/open":
            if open_projection(base):
                self.send_json({"ok": True})
            else:
                self.send_json({"error": "Não encontrei o Chrome ou o Edge para abrir a projeção."}, HTTPStatus.BAD_REQUEST)
        elif path == "/api/projection/close":
            self.send_json({"closed": appwindow.close_window("projection")})
        elif path == "/api/delete":
            name = safe_name(str(payload.get("name", "")))
            target = VIDEOS / name
            if name and target.is_file() and target.parent.resolve() == VIDEOS.resolve():
                target.unlink()
                if STORE.state["video"] == name:
                    STORE.update(video="")
            self.send_json({"ok": True})
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def handle_upload(self, raw_name: str) -> None:
        name = safe_name(raw_name)
        if Path(name).suffix.lower() not in VIDEO_SUFFIXES:
            self.send_json({"error": "Use um vídeo (mp4, webm, mov, m4v ou mkv)."}, HTTPStatus.BAD_REQUEST)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_UPLOAD:
            self.send_json({"error": "Arquivo vazio ou grande demais."}, HTTPStatus.BAD_REQUEST)
            return
        target = VIDEOS / name
        temporary = target.with_name(target.name + ".part")
        remaining = length
        with temporary.open("wb") as out:
            while remaining > 0:
                chunk = self.rfile.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                out.write(chunk)
                remaining -= len(chunk)
        if remaining:
            temporary.unlink(missing_ok=True)
            self.send_json({"error": "Envio interrompido."}, HTTPStatus.BAD_REQUEST)
            return
        os.replace(temporary, target)
        self.send_json({"ok": True, "name": name})


def make_server(port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    for candidate in range(port, port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            server.daemon_threads = True
            return server
        except OSError:
            continue
    raise SystemExit("Nenhuma porta livre encontrada.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fundo Vivo")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-window", action="store_true", help="não abrir o painel sozinho")
    args = parser.parse_args()
    server = make_server(args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}"
    print(f"Fundo Vivo em {url}\nVídeos em: {VIDEOS}")
    if not args.no_window:
        def open_panel() -> None:
            if not appwindow.open_window(url, HOME / "browser", "controller"):
                import webbrowser
                webbrowser.open(url)
        threading.Timer(0.5, open_panel).start()
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        appwindow.close_window("projection")
        appwindow.close_window("controller")


if __name__ == "__main__":
    main()
