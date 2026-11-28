import os
import stat
import time

import appwindow


def fake_browser(tmp_path):
    log = tmp_path / "args.txt"
    script = tmp_path / "fakebrowser"
    script.write_text(f'#!/bin/sh\necho "$@" > "{log}"\nsleep 5\n')
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script, log


def test_open_controller_and_projection(tmp_path, monkeypatch):
    script, log = fake_browser(tmp_path)
    monkeypatch.setenv("NEXSTAGE_BROWSER", str(script))
    assert appwindow.open_window("http://x/", tmp_path / "p", "controller")
    time.sleep(0.4)
    text = log.read_text()
    assert "--app=http://x/" in text and "--kiosk" not in text
    monitor = {"x": 1920, "y": 0, "width": 1920, "height": 1080}
    assert appwindow.open_window("http://x/output", tmp_path / "p", "projection", monitor)
    time.sleep(0.4)
    text = log.read_text()
    assert "--kiosk" in text and "--window-position=1960,40" in text
    assert appwindow.is_open("projection")
    assert appwindow.close_window("projection")
    assert appwindow.close_window("controller")


def test_no_browser_returns_false(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXSTAGE_BROWSER", str(tmp_path / "nao-existe"))
    monkeypatch.setattr(appwindow, "find_browser", lambda: None)
    assert appwindow.open_window("http://x/", tmp_path, "controller") is False


def test_pick_monitor(monkeypatch):
    mons = [{"x": 0, "y": 0, "width": 1, "height": 1, "primary": True}, {"x": 5, "y": 0, "width": 1, "height": 1, "primary": False}]
    monkeypatch.setattr(appwindow, "monitors", lambda: mons)
    assert appwindow.pick_monitor(0)["x"] == 5
    assert appwindow.pick_monitor(1)["x"] == 0
    monkeypatch.setattr(appwindow, "monitors", lambda: [mons[0]])
    assert appwindow.pick_monitor(0)["x"] == 0
    monkeypatch.setattr(appwindow, "monitors", lambda: [])
    assert appwindow.pick_monitor(0) is None
