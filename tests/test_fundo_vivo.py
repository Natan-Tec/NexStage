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


def raw(base, path, body=None, cookie=None):
    headers = {"Cookie": cookie} if cookie else {}
    request = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), method="GET" if body is None else "POST", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers


def test_remote_pin_and_permissions(tmp_path, monkeypatch):
    fv = load(tmp_path, monkeypatch)
    (fv.VIDEOS / "a.webm").write_bytes(b"x" * 100)
    local = fv.make_server(0)
    threading.Thread(target=local.serve_forever, daemon=True).start()
    lbase = f"http://127.0.0.1:{local.server_address[1]}"
    try:
        status, data = call(lbase, "/api/remote", {"on": True})
        assert data["on"] and len(data["pin"]) == 4
        rbase = f"http://127.0.0.1:{fv.Remote.port()}"
        assert raw(rbase, "/remoto")[0] == 200
        assert raw(rbase, "/api/remote/info")[0] == 401
        assert raw(rbase, "/api/play", {"name": "a.webm"})[0] == 401
        wrong = "0000" if data["pin"] != "0000" else "1111"
        assert raw(rbase, "/api/auth", {"pin": wrong})[0] == 403
        status, _, headers = raw(rbase, "/api/auth", {"pin": data["pin"]})
        assert status == 200
        cookie = headers["Set-Cookie"].split(";")[0]
        assert raw(rbase, "/api/play", {"name": "a.webm"}, cookie)[0] == 200
        assert raw(rbase, "/api/black", {"black": True}, cookie)[0] == 200
        assert json.loads(raw(rbase, "/api/remote/info", cookie=cookie)[1])["black"] is True
        for forbidden in ("/api/delete", "/api/upload", "/api/remote", "/api/quit", "/api/monitor"):
            assert raw(rbase, forbidden, {"name": "a.webm"}, cookie)[0] == 404, forbidden
        assert raw(rbase, "/api/videos", cookie=cookie)[0] == 404
        monkeypatch.setattr(fv, "open_projection", lambda base: base.endswith(f":{fv.LOCAL_PORT}") or (_ for _ in ()).throw(AssertionError(base)))
        assert raw(rbase, "/api/projection/open", {}, cookie)[0] == 200
        assert raw(rbase, "/api/projection/open", {})[0] == 401
        assert "projectionOpen" in json.loads(raw(rbase, "/api/remote/info", cookie=cookie)[1])
        assert (fv.VIDEOS / "a.webm").exists()
        for _ in range(5):
            raw(rbase, "/api/auth", {"pin": wrong})
        assert raw(rbase, "/api/auth", {"pin": data["pin"]})[0] == 429
        call(lbase, "/api/remote/pin", {})
        assert raw(rbase, "/api/remote/info", cookie=cookie)[0] == 401  # PIN novo derruba o cookie antigo
    finally:
        fv.Remote.stop()
        local.shutdown()
