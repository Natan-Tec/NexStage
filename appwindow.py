"""Abre o controlador e a projeção em janelas do NexStage (modo "aplicativo" do Chrome/Edge/Chromium).

Sem barra de endereço nem abas; usa o navegador já instalado, com um perfil só do NexStage.
A projeção abre em tela cheia no monitor escolhido. Se nenhum navegador compatível existir,
quem chama volta ao modo antigo (aba normal do navegador).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

_PROCESSES: dict[str, subprocess.Popen] = {}

# Menos coisas rodando em segundo plano no Chrome/Edge do NexStage (nada disso afeta vídeo, áudio ou fontes).
LEAN_FLAGS = [
    "--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
    "--disable-default-apps", "--disable-breakpad", "--disable-domain-reliability", "--disable-client-side-phishing-detection",
    "--metrics-recording-only", "--no-pings", "--password-store=basic", "--disable-search-engine-choice-screen",
    "--disable-features=Translate,OptimizationHints,MediaRouter,InterestFeedContentSuggestions,AutofillServerCommunication,CertificateTransparencyComponentUpdater",
]


def find_browser() -> str | None:
    override = os.environ.get("NEXSTAGE_BROWSER", "").strip()
    if override and Path(override).is_file():
        return override
    candidates: list[str] = []
    if sys.platform == "win32":
        roots = [os.environ.get(name, "") for name in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")]
        for root in filter(None, roots):
            candidates += [
                rf"{root}\Microsoft\Edge\Application\msedge.exe",
                rf"{root}\Google\Chrome\Application\chrome.exe",
                rf"{root}\BraveSoftware\Brave-Browser\Application\brave.exe",
            ]
    elif sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    else:
        for name in ("google-chrome", "google-chrome-stable", "microsoft-edge", "microsoft-edge-stable",
                     "chromium", "chromium-browser", "brave-browser"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    return next((path for path in candidates if Path(path).is_file()), None)


def monitors() -> list[dict[str, Any]]:
    """Monitores em pixels físicos: ``x, y, width, height, primary``. Lista vazia se não der para detectar."""
    try:
        if sys.platform == "win32":
            return _monitors_windows()
        if sys.platform.startswith("linux"):
            return _monitors_linux()
    except Exception:  # noqa: BLE001 - detectar monitores nunca pode derrubar o app
        pass
    return []


def _monitors_linux() -> list[dict[str, Any]]:
    exe = shutil.which("xrandr")
    if not exe:
        return []
    output = subprocess.run([exe, "--query"], capture_output=True, text=True, timeout=4).stdout
    found = []
    for line in output.splitlines():
        match = re.match(r"^(\S+) connected( primary)? (\d+)x(\d+)\+(\d+)\+(\d+)", line)
        if match:
            name, primary, width, height, x, y = match.groups()
            found.append({"name": name, "primary": bool(primary), "width": int(width), "height": int(height), "x": int(x), "y": int(y)})
    if found and not any(item["primary"] for item in found):
        found[0]["primary"] = True
    return found


def _monitors_windows() -> list[dict[str, Any]]:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    previous = None
    try:  # só nesta thread: coordenadas físicas reais, sem mexer no resto do programa
        user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        previous = user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:  # noqa: BLE001
        previous = None

    class MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    found: list[dict[str, Any]] = []
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def callback(handle, _dc, _rect, _data):
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(MonitorInfo)
        if user32.GetMonitorInfoW(handle, ctypes.byref(info)):
            rect = info.rcMonitor
            found.append({"name": f"Monitor {len(found) + 1}", "primary": bool(info.dwFlags & 1),
                          "x": rect.left, "y": rect.top, "width": rect.right - rect.left, "height": rect.bottom - rect.top})
        return 1

    try:
        user32.EnumDisplayMonitors(None, None, callback_type(callback), 0)
    finally:
        if previous:
            try:
                user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(previous))
            except Exception:  # noqa: BLE001
                pass
    return found


def pick_monitor(index: int = 0) -> dict[str, Any] | None:
    """``index`` 1..N escolhe o monitor; 0 = automático (o primeiro que não é o principal, senão o principal)."""
    found = monitors()
    if not found:
        return None
    if 1 <= index <= len(found):
        return found[index - 1]
    return next((item for item in found if not item["primary"]), found[0])


def _build_command(browser: str, url: str, profile: Path, kind: str, monitor: dict[str, Any] | None) -> list[str]:
    command = [
        browser, f"--app={url}", f"--user-data-dir={profile}",
        "--no-first-run", "--no-default-browser-check",
        "--autoplay-policy=no-user-gesture-required",
        *LEAN_FLAGS,
    ]
    if kind == "projection":
        if monitor:
            # a origem precisa cair dentro do monitor; o modo quiosque então preenche a tela dele
            command += [f"--window-position={monitor['x'] + 40},{monitor['y'] + 40}", "--window-size=1280,720"]
        command.append("--kiosk")
    else:
        command += ["--window-size=1440,900"]
    command += os.environ.get("NEXSTAGE_BROWSER_ARGS", "").split()  # ajustes avançados / testes
    return command


def open_window(url: str, profile_root: Path, kind: str = "controller", monitor: dict[str, Any] | None = None) -> bool:
    browser = find_browser()
    if not browser:
        return False
    profile = profile_root / kind
    profile.mkdir(parents=True, exist_ok=True)
    if kind == "projection":
        close_window("projection")  # só uma projeção por vez
    flags = 0
    if sys.platform == "win32":
        flags = 0x08000000  # CREATE_NO_WINDOW
    try:
        _PROCESSES[kind] = subprocess.Popen(
            _build_command(browser, url, profile, kind, monitor),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
    except OSError:
        return False
    return True


def close_window(kind: str) -> bool:
    process = _PROCESSES.pop(kind, None)
    if not process or process.poll() is not None:
        return False
    process.terminate()
    return True


def is_open(kind: str) -> bool:
    process = _PROCESSES.get(kind)
    return bool(process and process.poll() is None)
