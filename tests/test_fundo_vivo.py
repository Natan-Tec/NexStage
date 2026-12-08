import importlib
import json
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(tmp_path, monkeypatch):
    monkeypatch.setenv("FUNDO_VIVO_HOME", str(tmp_path))
    monkeypatch.syspath_prepend(str(ROOT / "especiais" / "fundo-vivo"))
    sys.modules.pop("fundo_vivo", None)
    return importlib.import_module("fundo_vivo")


def call(base, path, body=None):
    request = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def test_play_black_and_persist(tmp_path, monkeypatch):
    fv = load(tmp_path, monkeypatch)
    (fv.VIDEOS / "a.webm").write_bytes(b"x" * 100)
    server = fv.make_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        assert [v["name"] for v in call(base, "/api/videos")[1]["videos"]] == ["a.webm"]
        assert call(base, "/api/play", {"name": "nao-existe.webm"})[0] == 404
        status, state = call(base, "/api/play", {"name": "a.webm"})
        assert status == 200 and state["video"] == "a.webm" and state["black"] is False
        assert call(base, "/api/black", {"black": True})[1]["black"] is True
        assert call(base, "/api/play", {"name": "../../etc/passwd"})[0] == 404  # só nomes dentro da pasta
        request = urllib.request.Request(base + "/video/a.webm", headers={"Range": "bytes=10-19"})
        with urllib.request.urlopen(request) as response:
            assert response.status == 206 and len(response.read()) == 10
        assert call(base, "/api/upload?name=ruim.exe", {})[0] == 400
    finally:
        server.shutdown()
    assert json.loads(fv.SETTINGS.read_text())["video"] == "a.webm"
