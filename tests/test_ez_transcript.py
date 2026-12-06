import json
import os
import stat
import sys
import threading
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ez_transcript as ezt  # noqa: E402


@pytest.fixture
def isolated_config(tmp_path, monkeypatch):
    cfg_path = tmp_path / ".ez_transcript_config.json"
    monkeypatch.setattr(ezt, "CONFIG_FILE", cfg_path)
    return cfg_path


@pytest.fixture
def http_server(isolated_config):
    srv = HTTPServer(("127.0.0.1", 0), ezt.EZHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        srv.shutdown()
        srv.server_close()


def test_format_whisper_segments_all_formats():
    data = {
        "text": "Olá mundo. Segundo bloco.",
        "segments": [
            {"start": 0.0, "end": 1.25, "text": " Olá mundo. "},
            {"start": 1.25, "end": 3.5, "text": "Segundo bloco."},
        ],
    }

    srt_out = ezt.format_whisper_segments(data, "srt", True)
    assert "1\n00:00:00,000 --> 00:00:01,250\nOlá mundo." in srt_out
    assert "2\n00:00:01,250 --> 00:00:03,500\nSegundo bloco." in srt_out

    vtt_out = ezt.format_whisper_segments(data, "vtt", True)
    assert vtt_out.startswith("WEBVTT\n\n")
    assert "00:00:00.000 --> 00:00:01.250\nOlá mundo." in vtt_out

    md_tc = ezt.format_whisper_segments(data, "md", True)
    assert "**[00:00:00.000 --> 00:00:01.250]** Olá mundo." in md_tc

    md_plain = ezt.format_whisper_segments(data, "md", False)
    assert md_plain == "Olá mundo.\n\nSegundo bloco."

    txt_tc = ezt.format_whisper_segments(data, "txt", True)
    assert "[00:00:00.000 --> 00:00:01.250] Olá mundo." in txt_tc

    txt_plain = ezt.format_whisper_segments(data, "txt", False)
    assert txt_plain == "Olá mundo.\nSegundo bloco."


def test_format_whisper_segments_fallback_without_segments():
    data = {"text": "Texto único sem segmentos.", "segments": []}
    assert ezt.format_whisper_segments(data, "txt", False) == "Texto único sem segmentos."
    assert "00:00:00,000 --> 00:00:00,000\nTexto único sem segmentos." in ezt.format_whisper_segments(data, "srt", True)


def test_transcribe_with_groq_uses_verbose_json_and_text(tmp_path, monkeypatch):
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"fake")
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    def fake_ffmpeg(cmd, **kwargs):
        Path(cmd[-1]).write_bytes(b"ID3fakemp3")
        return MagicMock(returncode=0)

    monkeypatch.setattr(ezt.subprocess, "run", fake_ffmpeg)

    captured_formats = []

    def fake_post(url, headers=None, files=None, data=None, timeout=None):
        captured_formats.append(data["response_format"])
        resp = MagicMock()
        resp.status_code = 200
        if data["response_format"] == "verbose_json":
            resp.json.return_value = {
                "segments": [{"start": 0.0, "end": 2.0, "text": "Teste Groq"}]
            }
        else:
            resp.text = "Texto corrido Groq"
        return resp

    monkeypatch.setattr(ezt.requests, "post", fake_post)

    handler = object.__new__(ezt.EZHandler)
    emitted = []
    handler._emit = lambda obj: emitted.append(obj)

    for fmt, tc, expected_rf in [
        ("vtt", True, "verbose_json"),
        ("srt", False, "verbose_json"),
        ("md", True, "verbose_json"),
        ("txt", False, "text"),
    ]:
        res = handler._transcribe_with_groq(media, f"t_{fmt}_{tc}", out_dir, fmt, tc, "gsk_secret_1234567890")
        assert res["status"] == "ok"
        assert (out_dir / f"t_{fmt}_{tc}.{fmt}").exists()

    assert captured_formats == ["verbose_json", "verbose_json", "verbose_json", "text"]
    assert "vtt" not in captured_formats


def test_transcribe_with_groq_never_leaks_api_key_on_error(tmp_path, monkeypatch):
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"fake")
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    def fake_ffmpeg(cmd, **kwargs):
        Path(cmd[-1]).write_bytes(b"ID3fakemp3")
        return MagicMock(returncode=0)

    monkeypatch.setattr(ezt.subprocess, "run", fake_ffmpeg)

    secret = "gsk_super_secret_token_987654"

    def fake_post(*args, **kwargs):
        resp = MagicMock()
        resp.status_code = 401
        resp.text = f"Invalid key {secret} provided"
        return resp

    monkeypatch.setattr(ezt.requests, "post", fake_post)

    handler = object.__new__(ezt.EZHandler)
    emitted = []
    handler._emit = lambda obj: emitted.append(obj)

    res = handler._transcribe_with_groq(media, "err_test", out_dir, "md", True, secret)
    assert res["status"] == "error"
    assert secret not in res["error"]
    assert all(secret not in json.dumps(e) for e in emitted)


def test_clean_subtitle_text_youtube_rolling_vtt():
    raw_vtt = """WEBVTT
Kind: captions
Language: en

00:00:00.000 --> 00:00:02.089 align:start position:0%
 
These<00:00:00.200><c> models</c><00:00:00.899><c> are</c> smart&nbsp;today

00:00:02.089 --> 00:00:02.099 align:start position:0%
These models are smart today
 

00:00:02.099 --> 00:00:04.000 align:start position:0%
These models are smart today
and very fast
"""
    txt = ezt.clean_subtitle_text(raw_vtt, "txt", False)
    assert txt == "These models are smart today\nand very fast"

    md_tc = ezt.clean_subtitle_text(raw_vtt, "md", True)
    assert "**[00:00:00.000 --> 00:00:02.089]** These models are smart today" in md_tc
    assert "**[00:00:02.099 --> 00:00:04.000]** and very fast" in md_tc
    assert "00:00:02.089 --> 00:00:02.099" not in md_tc

    srt = ezt.clean_subtitle_text(raw_vtt, "srt", True)
    assert "00:00:00,000 --> 00:00:02,089" in srt
    assert "<c>" not in srt
    assert "align:start" not in srt


def test_extract_lang_from_sub_filename():
    assert ezt.extract_lang_from_sub_filename(Path("sub.pt-BR.vtt")) == "pt-BR"
    assert ezt.extract_lang_from_sub_filename(Path("sub.en-orig.vtt")) == "en-orig"
    assert ezt.extract_lang_from_sub_filename(Path("sub.en.srt")) == "en"
    assert ezt.extract_lang_from_sub_filename(Path("sub.vtt")) == ""


def test_process_url_discovers_dynamic_vtt_suffixes(tmp_path, monkeypatch):
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    class FakeYDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def extract_info(self, url, download=False):
            return {
                "title": "Video Teste: PT/BR",
                "language": "pt-BR",
                "subtitles": {"pt-BR": [{"ext": "vtt"}]},
                "automatic_captions": {},
            }

        def download(self, urls):
            outtmpl = self.opts["outtmpl"]
            base = Path(outtmpl.replace("sub.%(ext)s", ""))
            (base / "sub.pt-BR.vtt").write_text(
                "WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nOlá Brasil\n",
                encoding="utf-8",
            )

    monkeypatch.setattr(ezt.yt_dlp, "YoutubeDL", FakeYDL)

    handler = object.__new__(ezt.EZHandler)
    emitted = []
    handler._emit = lambda obj: emitted.append(obj)

    res = handler._process_url(
        "https://www.youtube.com/watch?v=test123",
        out_dir,
        "md",
        True,
        False,
        ["pt-BR"],
        {"groq_key": ""},
    )
    assert res["status"] == "ok"
    assert len(res["files"]) == 1
    saved = Path(res["files"][0]["path"])
    assert saved.exists()
    assert "Olá Brasil" in saved.read_text(encoding="utf-8")


def test_process_url_handles_download_error_honestly(tmp_path, monkeypatch):
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    class FailingYDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def extract_info(self, url, download=False):
            return {
                "title": "Broken Video",
                "subtitles": {},
                "automatic_captions": {"en": [{"ext": "vtt"}]},
            }

        def download(self, urls):
            raise RuntimeError("HTTP Error 429: Too Many Requests")

    monkeypatch.setattr(ezt.yt_dlp, "YoutubeDL", FailingYDL)

    handler = object.__new__(ezt.EZHandler)
    emitted = []
    handler._emit = lambda obj: emitted.append(obj)

    res = handler._process_url(
        "https://www.youtube.com/watch?v=fail123",
        out_dir,
        "md",
        True,
        False,
        [],
        {"groq_key": ""},
    )
    assert res["status"] == "error"
    assert res["files"] == []
    assert any("429" in e.get("log", "") for e in emitted)


def test_universal_default_folder_and_no_hardcoded_user_paths():
    assert ezt.get_default_output_dir() == Path.home() / "Downloads"
    assert ezt.get_default_config()["output_dir"] == str(Path.home() / "Downloads")
    source = Path(ezt.__file__).read_text(encoding="utf-8")
    assert "/Users/" not in source
    assert "C:\\Users\\" not in source


def test_security_config_permissions_and_settings_masking(http_server, isolated_config):
    secret = "gsk_test_1234567890abcdef"
    ezt.save_config({"output_dir": str(isolated_config.parent), "groq_key": secret})

    if os.name == "posix":
        mode = stat.S_IMODE(isolated_config.stat().st_mode)
        assert mode == 0o600

    res = requests.get(f"{http_server}/api/settings", timeout=5)
    assert res.status_code == 200
    body = res.json()
    assert body["has_groq_key"] is True
    assert secret not in json.dumps(body)
    assert body["groq_key_hint"].startswith("gsk_te")


def test_open_folder_endpoint_opens_exact_requested_dir(http_server, tmp_path, monkeypatch):
    opened_paths = []
    monkeypatch.setattr(ezt, "open_folder_in_os", lambda p: (opened_paths.append(p), p.mkdir(parents=True, exist_ok=True), p)[-1])

    custom_dir = tmp_path / "my_custom_exports"
    assert not custom_dir.exists()

    res = requests.post(
        f"{http_server}/api/open-folder",
        json={"output_dir": str(custom_dir)},
        timeout=5,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["ok"] is True
    assert Path(data["path"]) == custom_dir.resolve()
    assert custom_dir.exists()
    assert opened_paths == [custom_dir.resolve()]


def test_transcribe_endpoint_honest_summary_on_zero_files(http_server, tmp_path):
    target_dir = tmp_path / "batch_out"
    res = requests.post(
        f"{http_server}/api/transcribe",
        json={
            "inputs": str(tmp_path / "does_not_exist.mp4"),
            "output_dir": str(target_dir),
            "format": "md",
            "timecode": True,
            "whisper": False,
        },
        timeout=5,
    )
    assert res.status_code == 200
    events = [json.loads(line) for line in res.text.splitlines() if line.strip()]
    item_evts = [e["item_result"] for e in events if "item_result" in e]
    summary_evt = next(e for e in events if "summary" in e)

    assert len(item_evts) == 1
    assert item_evts[0]["status"] == "error"
    assert summary_evt["summary"]["saved_files"] == 0
    assert summary_evt["summary"]["error_items"] == 1
    assert "Concluído! Arquivos salvos" not in res.text
    assert ezt.load_config()["output_dir"] == str(target_dir)


def test_config_file_path_per_os(monkeypatch, tmp_path):
    darwin_path = ezt.get_config_file_path("darwin")
    assert darwin_path.parts[-3:] == ("Application Support", "EZ Transcript", "config.json")

    fake_appdata = tmp_path / "AppDataRoaming"
    monkeypatch.setenv("APPDATA", str(fake_appdata))
    win_path = ezt.get_config_file_path("win32")
    assert win_path == fake_appdata / "EZ Transcript" / "config.json"

    fake_xdg = tmp_path / "xdg_cfg"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(fake_xdg))
    linux_path = ezt.get_config_file_path("linux")
    assert linux_path == fake_xdg / "ez-transcript" / "config.json"


def test_open_config_folder_endpoint(http_server, isolated_config, monkeypatch):
    revealed = []
    monkeypatch.setattr(ezt, "reveal_file_in_os", lambda p: (revealed.append(p), p)[-1])

    res = requests.post(f"{http_server}/api/open-config-folder", json={}, timeout=5)
    assert res.status_code == 200
    data = res.json()
    assert data["ok"] is True
    assert Path(data["path"]) == isolated_config
    assert revealed == [isolated_config]


def test_settings_includes_config_path_and_persists_ui_lang(http_server, isolated_config):
    secret = "gsk_keep_this_key_123456"
    ezt.save_config({"output_dir": str(isolated_config.parent), "groq_key": secret, "ui_lang": "pt"})

    res_get = requests.get(f"{http_server}/api/settings", timeout=5)
    assert res_get.status_code == 200
    cfg = res_get.json()
    assert "config_path" in cfg and cfg["config_path"]
    assert cfg["ui_lang"] == "pt"

    res_post = requests.post(f"{http_server}/api/settings", json={"ui_lang": "en"}, timeout=5)
    assert res_post.status_code == 200
    updated = res_post.json()
    assert updated["ui_lang"] == "en"
    assert updated["has_groq_key"] is True
    assert ezt.load_config()["groq_key"] == secret

    res_invalid = requests.post(f"{http_server}/api/settings", json={"ui_lang": "xx"}, timeout=5)
    assert res_invalid.status_code == 200
    assert res_invalid.json()["ui_lang"] == "en"


def test_html_contains_i18n_flags_and_clear_button(http_server):
    res = requests.get(f"{http_server}/", timeout=5)
    assert res.status_code == 200
    html_text = res.text
    for lang in ("pt", "en", "ru", "zh"):
        assert f'data-lang="{lang}"' in html_text
    assert "clearWorkspace()" in html_text
    assert "openConfigFolder()" in html_text


def test_html_contains_crt_monitor_shell(http_server):
    res = requests.get(f"{http_server}/", timeout=5)
    assert res.status_code == 200
    html_text = res.text
    for marker in ("crt-chassis", "crt-screen", "crt-glitch-layer", "toggleCrtFx()", "crt-led-io"):
        assert marker in html_text
