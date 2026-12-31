"""Always-on-top dual-pane floating tutor daemon for learn-with-ai v2.0.

Runs a local token-protected HTTP server on 127.0.0.1:<free_port> and hosts
the 760x640 dual-pane WebView2 UI via pywebview (with dynamic on_top toggle).
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent


def _env_config_path() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else (Path.home() / ".config")
    return base / "LearnWithAI" / "env.json"


def _record_env_config(venv_dir: Path) -> None:
    env_file = _env_config_path()
    data: Dict[str, Any] = {}
    try:
        if env_file.exists():
            raw = json.loads(env_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data = raw
    except Exception:
        data = {}
    sub_dir = "Scripts" if os.name == "nt" else "bin"
    py_exe = venv_dir / sub_dir / ("python.exe" if os.name == "nt" else "python")
    pyw_exe = venv_dir / sub_dir / "pythonw.exe" if os.name == "nt" else py_exe
    data["venv_python"] = str(py_exe)
    data["venv_pythonw"] = str(pyw_exe if pyw_exe.exists() else py_exe)
    data["source_dir"] = str(SKILL_ROOT)
    try:
        env_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = env_file.with_name(f".env.json.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, env_file)
    except Exception:
        pass


def _venv_candidates() -> List[Path]:
    exe_name = "python.exe" if os.name == "nt" else "python"
    sub_dir = "Scripts" if os.name == "nt" else "bin"
    candidates: List[Path] = []
    env_file = _env_config_path()
    try:
        if env_file.exists():
            env_data = json.loads(env_file.read_text(encoding="utf-8"))
            if isinstance(env_data, dict):
                vp = str(env_data.get("venv_python") or "").strip()
                if vp:
                    candidates.append(Path(vp))
    except Exception:
        pass
    candidates.extend(
        [
            SKILL_ROOT / ".venv" / sub_dir / exe_name,
            Path.home() / ".agents" / "skills" / "learn-with-ai" / ".venv" / sub_dir / exe_name,
        ]
    )
    return candidates


def _bootstrap_venv(require_webview: bool = True) -> Path:
    """Create <SKILL_ROOT>/.venv and install requirements (Tsinghua mirror -> PyPI)."""
    import tempfile

    venv_dir = SKILL_ROOT / ".venv"
    sub_dir = "Scripts" if os.name == "nt" else "bin"
    venv_py = venv_dir / sub_dir / ("python.exe" if os.name == "nt" else "python")
    req_file = SKILL_ROOT / "requirements.txt"

    lock_path = Path(tempfile.gettempdir()) / f"learn-with-ai-venv-{abs(hash(str(SKILL_ROOT)))}.lock"
    lock_fh = None
    try:
        lock_fh = open(lock_path, "a+b")
        lock_fh.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock_fh.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
    except Exception:
        pass

    try:
        need_install = True
        probe_code = "import httpx, webview" if require_webview else "import httpx"
        if venv_py.exists():
            chk = subprocess.run([str(venv_py), "-c", probe_code], capture_output=True)
            need_install = chk.returncode != 0
        if need_install:
            print("[learn-with-ai] First run: creating .venv and installing dependencies...", file=sys.stderr, flush=True)
            if not venv_py.exists():
                subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
            last_exc: Optional[Exception] = None
            for index_url in ("https://pypi.tuna.tsinghua.edu.cn/simple", None):
                cmd = [
                    str(venv_py), "-m", "pip", "install",
                    "--disable-pip-version-check", "--timeout", "15", "--retries", "2",
                ]
                if index_url:
                    cmd += ["-i", index_url]
                cmd += ["-r", str(req_file)]
                try:
                    subprocess.check_call(cmd)
                    last_exc = None
                    break
                except Exception as exc:
                    last_exc = exc
                    print(f"[learn-with-ai] pip failed ({index_url or 'default PyPI'}): {exc}", file=sys.stderr, flush=True)
            if last_exc is not None:
                raise RuntimeError(
                    f"Auto-install failed. Run manually: \"{venv_py}\" -m pip install -r \"{req_file}\""
                ) from last_exc
        _record_env_config(venv_dir)
        return venv_py
    finally:
        if lock_fh is not None:
            try:
                lock_fh.close()
            except Exception:
                pass


def _ensure_venv_python() -> None:
    need_webview = "--headless-test" not in sys.argv and "--web-only" not in sys.argv
    try:
        import httpx  # noqa: F401
        if need_webview:
            import webview  # noqa: F401
        return
    except ImportError:
        pass

    current = Path(sys.executable).resolve()
    for cand in _venv_candidates():
        try:
            if cand.exists() and cand.resolve() != current:
                raise SystemExit(subprocess.call([str(cand), *sys.argv]))
        except SystemExit:
            raise
        except Exception:
            continue

    venv_py = _bootstrap_venv(require_webview=need_webview)
    if venv_py.exists() and venv_py.resolve() != current:
        raise SystemExit(subprocess.call([str(venv_py), *sys.argv]))
    raise RuntimeError("No usable Python virtual environment interpreter found.")


_ensure_venv_python()

sys.path.insert(0, str(SCRIPT_DIR))
import httpx  # noqa: E402
from tutor_config import (  # noqa: E402
    ACTIVE_SESSION_PATH,
    DAEMON_VERSION,
    DEFAULT_JOURNAL_DIR,
    HOST_ENGINE_ID,
    RUNTIME_PATH,
    atomic_write_text,
    delete_profile,
    fetch_remote_models,
    get_profile,
    load_config,
    make_http_client,
    normalize_base_url,
    public_config,
    save_config,
    upsert_profile,
)
from tutor_prompts import (  # noqa: E402
    build_obsidian_markdown,
    build_quick_card_prompt,
    build_step_messages,
    fallback_quick_card,
    find_step,
    sanitize_filename_segment,
)

UI_HTML_PATH = SCRIPT_DIR / "ui" / "app.html"


def _ui_mtime() -> int:
    try:
        return int(UI_HTML_PATH.stat().st_mtime) if UI_HTML_PATH.exists() else 0
    except Exception:
        return 0


class TutorState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.version = 1
        self.config: Dict[str, Any] = load_config()
        self.pending_action: Optional[Dict[str, Any]] = None
        self.active_waiters = 0
        self.last_waiter_seen = 0.0
        self.session: Optional[Dict[str, Any]] = self._load_saved_session()
        self.focus_step: Optional[int] = None
        self.focus_seq = 1
        self.waiting_host: Optional[Dict[str, Any]] = None
        self.action_queue: "queue.Queue[Dict[str, Any]]" = queue.Queue()
        self.token = secrets.token_urlsafe(18)
        self.window: Any = None
        self.httpd: Optional[ThreadingHTTPServer] = None
        self.port = 0
        self.ui_mode = "desktop"
        self.desktop = ""
        self.taking_over = False

    def is_host_connected(self) -> bool:
        return self.active_waiters > 0 or (
            self.last_waiter_seen > 0 and (time.monotonic() - self.last_waiter_seen) < 2.5
        )

    def current_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/?token={self.token}"

    def _load_saved_session(self) -> Optional[Dict[str, Any]]:
        if not ACTIVE_SESSION_PATH.exists():
            return None
        try:
            data = json.loads(ACTIVE_SESSION_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("steps"), list):
                pa = data.get("_pending_action")
                if isinstance(pa, dict) and pa.get("action"):
                    self.pending_action = pa
                return data
        except Exception:
            pass
        return None

    def _persist_session(self) -> None:
        if not self.session:
            return
        try:
            self.session["_pending_action"] = self.pending_action
            atomic_write_text(
                ACTIVE_SESSION_PATH,
                json.dumps(self.session, ensure_ascii=False, indent=2),
            )
        except Exception:
            pass

    def bump(self) -> None:
        self.version += 1

    def normalize_session(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        steps_out: List[Dict[str, Any]] = []
        for idx, item in enumerate(raw.get("steps") or [], start=1):
            if not isinstance(item, dict):
                continue
            steps_out.append(
                {
                    "number": int(item.get("number") or idx),
                    "title": str(item.get("title") or f"第 {idx} 步"),
                    "summary": str(item.get("summary") or ""),
                    "target_files": list(item.get("target_files") or []),
                    "planned_commands_or_code": str(item.get("planned_commands_or_code") or ""),
                    "key_concepts": list(item.get("key_concepts") or []),
                    "raw_context": str(item.get("raw_context") or ""),
                    "status": str(item.get("status") or "pending"),
                    "execution_result": str(item.get("execution_result") or ""),
                    "messages": list(item.get("messages") or []),
                }
            )
        return {
            "session_id": str(raw.get("session_id") or f"sess_{secrets.token_hex(4)}"),
            "title": str(raw.get("title") or "学习任务"),
            "mode": str(raw.get("mode") or "task"),
            "domain": str(raw.get("domain") or "工程实操"),
            "agent_name": str(raw.get("agent_name") or "AI 助手").strip() or "AI 助手",
            "overview": str(raw.get("overview") or ""),
            "steps": steps_out,
        }


STATE = TutorState()


def _setup_safe_stdio() -> None:
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        RUNTIME_PATH.parent.mkdir(parents=True, exist_ok=True)
        log_fh = open(RUNTIME_PATH.parent / "daemon.log", "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_fh
        if sys.stderr is None:
            sys.stderr = log_fh
    except Exception:
        pass


def _get_desktop_name() -> str:
    if os.name != "nt":
        return ""
    try:
        import ctypes
        import ctypes.wintypes as wt

        class STARTUPINFOW(ctypes.Structure):
            _fields_ = [
                ("cb", wt.DWORD),
                ("lpReserved", wt.LPWSTR),
                ("lpDesktop", wt.LPWSTR),
                ("lpTitle", wt.LPWSTR),
                ("dwX", wt.DWORD),
                ("dwY", wt.DWORD),
                ("dwXSize", wt.DWORD),
                ("dwYSize", wt.DWORD),
                ("dwXCountChars", wt.DWORD),
                ("dwYCountChars", wt.DWORD),
                ("dwFillAttribute", wt.DWORD),
                ("dwFlags", wt.DWORD),
                ("wShowWindow", wt.WORD),
                ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", wt.HANDLE),
                ("hStdOutput", wt.HANDLE),
                ("hStdError", wt.HANDLE),
            ]

        si = STARTUPINFOW()
        si.cb = ctypes.sizeof(STARTUPINFOW)
        ctypes.windll.kernel32.GetStartupInfoW(ctypes.byref(si))
        return str(si.lpDesktop or "")
    except Exception:
        return ""


def _is_sandbox_desktop(desktop: str) -> bool:
    if os.name != "nt":
        return False
    return desktop.strip().lower() not in ("", "default", "winsta0\\default")


def _bring_window_front() -> None:
    if STATE.ui_mode != "desktop":
        return
    win = STATE.window
    if win is None:
        return
    try:
        win.restore()
    except Exception:
        pass
    try:
        win.show()
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            import ctypes.wintypes as wt

            user32 = ctypes.windll.user32
            my_pid = os.getpid()
            always_on_top = bool(STATE.config.get("always_on_top", True))
            insert_after = -1 if always_on_top else -2  # HWND_TOPMOST / HWND_NOTOPMOST
            swp_flags = 0x0001 | 0x0002 | 0x0040  # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW

            targets: List[int] = []

            @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
            def _enum_cb(hwnd: int, _lparam: int) -> bool:
                pid = wt.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value != my_pid:
                    return True
                tlen = user32.GetWindowTextLengthW(hwnd)
                if tlen <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(tlen + 1)
                user32.GetWindowTextW(hwnd, buf, tlen + 1)
                cls = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, cls, 256)
                title_low = buf.value.lower()
                cls_low = cls.value.lower()
                if "learn-with-ai" in title_low or "windowsforms" in cls_low:
                    targets.append(hwnd)
                return True

            user32.EnumWindows(_enum_cb, 0)
            for hwnd in targets:
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                user32.ShowWindow(hwnd, 5)  # SW_SHOW
                user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, swp_flags)
                user32.SetForegroundWindow(hwnd)
        except Exception:
            pass


def _json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def _friendly_api_error(status_code: Optional[int], raw_msg: str) -> str:
    msg = str(raw_msg or "").strip()
    low = msg.lower()
    if status_code == 401 or "invalid_api_key" in low or "unauthorized" in low or "authentication fails" in low:
        return "API Key 无效或已过期，请点右上角「换模型/API」重新核对密钥。"
    if status_code == 402 or "insufficient" in low or "balance" in low:
        return f"该 API 账号余额不足（HTTP {status_code or 402}），请检查账号额度。"
    if status_code == 404:
        return "接口地址或模型名不存在（HTTP 404），请点右上角「换模型/API」检查 Base URL 并重新拉取模型。"
    if status_code == 429:
        return "请求太频繁或额度超限（HTTP 429），请等几秒再试。"
    if status_code and status_code >= 500:
        return f"对方 API 服务器临时故障（HTTP {status_code}），请稍后再试。"
    if any(k in low for k in ("connecterror", "connecttimeout", "getaddrinfo", "connection refused", "nodename")):
        return f"连不上该 API 地址（可能是地址拼错、本地服务没开或代理拦截）：{msg[:160]}"
    return f"HTTP {status_code}: {msg[:240]}" if status_code else msg[:240]


def _stream_openai_chat(
    profile: Dict[str, Any],
    messages: List[Dict[str, str]],
):
    base_url = normalize_base_url(str(profile.get("base_url") or ""))
    api_key = str(profile.get("api_key") or "").replace("\u200b", "").replace("\ufeff", "").strip()
    model = str(profile.get("model") or "").strip()
    if not base_url:
        raise RuntimeError("外部 API 缺少 Base URL，请点右上角「换模型/API」填写。")
    if not model:
        raise RuntimeError("外部 API 缺少模型名，请点右上角「换模型/API」填写或点拉取模型。")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = f"{base_url}/chat/completions"
    payload = {"model": model, "messages": messages, "stream": True}

    try:
        with make_http_client(base_url, timeout=180.0) as client:
            with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    err_txt = resp.read().decode("utf-8", errors="replace")[:350]
                    raise RuntimeError(_friendly_api_error(resp.status_code, err_txt))
                for line in resp.iter_lines():
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if raw == "[DONE]":
                        break
                    try:
                        data = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(data, dict) and data.get("error"):
                        err_obj = data["error"]
                        err_msg = err_obj.get("message") if isinstance(err_obj, dict) else str(err_obj)
                        raise RuntimeError(_friendly_api_error(None, str(err_msg)))
                    for ch in (data.get("choices") or []):
                        delta = ch.get("delta") or {}
                        reasoning = delta.get("reasoning_content")
                        content = delta.get("content")
                        if reasoning:
                            yield ("reasoning", str(reasoning))
                        if content:
                            yield ("content", str(content))
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(_friendly_api_error(None, f"{type(exc).__name__}: {exc}")) from exc


def _generate_quick_card(session: Dict[str, Any]) -> str:
    with STATE.lock:
        cfg = STATE.config
        engine = cfg.get("active_engine", HOST_ENGINE_ID)
        profile = get_profile(cfg, engine) if engine != HOST_ENGINE_ID else None

    if not profile or not profile.get("base_url") or not profile.get("model"):
        return fallback_quick_card(session)

    try:
        msgs = build_quick_card_prompt(session)
        parts: List[str] = []
        for kind, delta in _stream_openai_chat(profile, msgs):
            if kind == "content":
                parts.append(delta)
        text = "".join(parts).strip()
        return text or fallback_quick_card(session)
    except Exception:
        return fallback_quick_card(session)


class TutorHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _authorized(self, parsed) -> bool:
        hdr = self.headers.get("X-Tutor-Token", "")
        if hdr == STATE.token:
            return True
        qs = parse_qs(parsed.query)
        return qs.get("token", [""])[0] == STATE.token

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _send_json(self, code: int, obj: Any) -> None:
        body = _json_bytes(obj)
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            if not UI_HTML_PATH.exists():
                self.send_error(404, "app.html not found")
                return
            html = UI_HTML_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html)
            return

        if not self._authorized(parsed):
            self._send_json(401, {"error": "unauthorized"})
            return

        if path == "/api/ping":
            with STATE.lock:
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "pid": os.getpid(),
                        "port": STATE.port,
                        "version": STATE.version,
                        "daemon_version": DAEMON_VERSION,
                        "ui_mtime": _ui_mtime(),
                        "ui_mode": STATE.ui_mode,
                        "url": STATE.current_url(),
                        "host_connected": STATE.is_host_connected(),
                        "pending_action": STATE.pending_action,
                    },
                )
            return

        if path == "/api/config":
            with STATE.lock:
                STATE.config = load_config()
                self._send_json(200, public_config(STATE.config))
            return

        if path == "/api/session/state":
            qs = parse_qs(parsed.query)
            try:
                since = int(qs.get("since", ["0"])[0])
            except ValueError:
                since = 0
            with STATE.lock:
                if since >= STATE.version and since > 0:
                    self._send_json(
                        200,
                        {
                            "changed": False,
                            "version": STATE.version,
                            "ui_mtime": _ui_mtime(),
                            "host_connected": STATE.is_host_connected(),
                        },
                    )
                    return
                self._send_json(
                    200,
                    {
                        "changed": True,
                        "version": STATE.version,
                        "daemon_version": DAEMON_VERSION,
                        "ui_mtime": _ui_mtime(),
                        "session": STATE.session,
                        "focus_step": STATE.focus_step,
                        "focus_seq": STATE.focus_seq,
                        "waiting_host": STATE.waiting_host,
                        "ui_mode": STATE.ui_mode,
                        "url": STATE.current_url(),
                        "host_connected": STATE.is_host_connected(),
                        "pending_action": STATE.pending_action,
                        "config": public_config(STATE.config),
                    },
                )
            return

        if path == "/api/host/poll-action":
            with STATE.lock:
                act: Optional[Dict[str, Any]] = None
                if isinstance(STATE.pending_action, dict) and STATE.pending_action.get("action"):
                    act = STATE.pending_action
                    STATE.pending_action = None
                    while not STATE.action_queue.empty():
                        try:
                            item = STATE.action_queue.get_nowait()
                            if isinstance(item, dict) and item.get("action") == "_takeover":
                                STATE.action_queue.put(item)
                                break
                        except queue.Empty:
                            break
                    STATE._persist_session()
                    STATE.bump()
                else:
                    try:
                        item = STATE.action_queue.get_nowait()
                        if isinstance(item, dict) and item.get("action") != "_takeover":
                            act = item
                            STATE.pending_action = None
                            STATE._persist_session()
                            STATE.bump()
                    except queue.Empty:
                        pass
            if act:
                self._send_json(200, {"has_action": True, "action": act})
            else:
                self._send_json(200, {"has_action": False})
            return

        if path == "/api/host/wait-action":
            qs = parse_qs(parsed.query)
            try:
                timeout = min(60.0, max(1.0, float(qs.get("timeout", ["20"])[0])))
            except ValueError:
                timeout = 20.0
            with STATE.lock:
                was_disconnected = not STATE.is_host_connected()
                STATE.last_waiter_seen = time.monotonic()
                if isinstance(STATE.pending_action, dict) and STATE.pending_action.get("action"):
                    act = STATE.pending_action
                    STATE.pending_action = None
                    while not STATE.action_queue.empty():
                        try:
                            item = STATE.action_queue.get_nowait()
                            if isinstance(item, dict) and item.get("action") == "_takeover":
                                STATE.action_queue.put(item)
                                break
                        except queue.Empty:
                            break
                    STATE._persist_session()
                    STATE.bump()
                    self._send_json(200, {"has_action": True, "action": act})
                    return
                STATE.active_waiters += 1
                if STATE.active_waiters == 1 and was_disconnected:
                    STATE.bump()
            try:
                action = STATE.action_queue.get(timeout=timeout)
                if isinstance(action, dict) and action.get("action") == "_takeover":
                    self._send_json(200, {"has_action": False, "takeover": True})
                    return
                with STATE.lock:
                    STATE.pending_action = None
                    STATE._persist_session()
                    STATE.bump()
                self._send_json(200, {"has_action": True, "action": action})
            except queue.Empty:
                self._send_json(200, {"has_action": False})
            finally:
                with STATE.lock:
                    STATE.active_waiters = max(0, STATE.active_waiters - 1)
                    STATE.last_waiter_seen = time.monotonic()
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if not self._authorized(parsed):
            self._send_json(401, {"error": "unauthorized"})
            return
        body = self._read_json()

        if path == "/api/session/load":
            with STATE.lock:
                STATE.session = STATE.normalize_session(body)
                steps = STATE.session.get("steps") or []
                STATE.focus_step = int(steps[0]["number"]) if steps else None
                STATE.focus_seq += 1
                STATE.waiting_host = None
                STATE.pending_action = None
                while not STATE.action_queue.empty():
                    try:
                        STATE.action_queue.get_nowait()
                    except queue.Empty:
                        break
                STATE._persist_session()
                STATE.bump()
                sid = STATE.session["session_id"]
                cnt = len(steps)
            _bring_window_front()
            self._send_json(200, {"ok": True, "session_id": sid, "steps_count": cnt})
            return

        if path == "/api/session/step-status":
            step_num = int(body.get("step") or 0)
            status = str(body.get("status") or "done")
            result_txt = body.get("execution_result")
            focus_step = body.get("focus_step")
            with STATE.lock:
                if not STATE.session:
                    self._send_json(400, {"error": "no active session"})
                    return
                step = find_step(STATE.session, step_num)
                if not step:
                    self._send_json(404, {"error": f"step {step_num} not found"})
                    return
                step["status"] = status
                if result_txt is not None:
                    step["execution_result"] = str(result_txt)
                if status in ("done", "failed"):
                    STATE.waiting_host = None
                if focus_step is not None:
                    STATE.focus_step = int(focus_step)
                    STATE.focus_seq += 1
                STATE._persist_session()
                STATE.bump()
            self._send_json(200, {"ok": True})
            return

        if path == "/api/session/host-explanation":
            step_num = int(body.get("step") or 0)
            markdown = str(body.get("markdown") or "").strip()
            with STATE.lock:
                if not STATE.session:
                    self._send_json(400, {"error": "no active session"})
                    return
                step = find_step(STATE.session, step_num)
                if not step:
                    self._send_json(404, {"error": f"step {step_num} not found"})
                    return
                if markdown:
                    step.setdefault("messages", []).append(
                        {
                            "role": "assistant",
                            "content": markdown,
                            "engine_label": "💬 原主对话框模型",
                        }
                    )
                if step.get("status") == "pending":
                    step["status"] = "previewed"
                STATE.waiting_host = None
                STATE.focus_step = step_num
                STATE.focus_seq += 1
                STATE._persist_session()
                STATE.bump()
            self._send_json(200, {"ok": True})
            return

        if path == "/api/host/trigger":
            action = str(body.get("action") or "").strip()
            step_num = int(body.get("step") or 1)
            question = str(body.get("question") or "").strip()
            force_reset = bool(body.get("force_reset"))
            if action not in ("execute_step", "execute_remaining", "host_explain", "finish"):
                self._send_json(400, {"error": f"unknown action: {action}"})
                return
            act_obj = {
                "action": action,
                "step": step_num,
                "question": question,
                "force_reset": force_reset,
            }
            with STATE.lock:
                agent_name = str((STATE.session or {}).get("agent_name") or "AI 助手")
                if action == "host_explain" and STATE.session:
                    st = find_step(STATE.session, step_num)
                    if st:
                        if force_reset:
                            st["messages"] = []
                        if question:
                            st.setdefault("messages", []).append(
                                {"role": "user", "content": question}
                            )
                labels = {
                    "execute_step": f"已唤醒 {agent_name} 执行第 {step_num} 步，完成后结果会自动显示在这里…",
                    "execute_remaining": f"已唤醒 {agent_name} 快进执行全部剩余步骤…",
                    "host_explain": f"已唤醒 {agent_name}（原主对话框模型）讲解第 {step_num} 步…",
                    "finish": f"已通知 {agent_name} 结束本轮学习。",
                }
                STATE.waiting_host = None if action == "finish" else {"step": step_num, "label": labels[action]}
                live = STATE.active_waiters > 0
                if live:
                    STATE.pending_action = None
                    STATE.action_queue.put(act_obj)
                else:
                    STATE.pending_action = None if action == "finish" else act_obj
                STATE._persist_session()
                STATE.bump()
            if live:
                self._send_json(200, {"ok": True, "delivery": "live"})
            else:
                self._send_json(200, {"ok": True, "delivery": "queued", "wakeup_text": "继续"})
            return

        if path == "/api/chat/stream":
            step_num = int(body.get("step") or 1)
            question = str(body.get("question") or "").strip()
            force_reset = bool(body.get("force_reset"))

            with STATE.lock:
                if not STATE.session:
                    self._send_json(400, {"error": "当前没有打开的学习会话"})
                    return
                step = find_step(STATE.session, step_num)
                if not step:
                    self._send_json(404, {"error": f"找不到第 {step_num} 步"})
                    return
                cfg = load_config()
                STATE.config = cfg
                profile = get_profile(cfg, str(cfg.get("active_engine") or ""))
                if not profile:
                    self._send_json(400, {"error": "请先在「模型设置」中配置一个外部 API 渠道"})
                    return
                if force_reset:
                    step["messages"] = []
                msgs = build_step_messages(STATE.session, step_num, extra_user_question=question)
                engine_label = f"⚡ {profile.get('name') or '外部 API'}"

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()

            acc_content: List[str] = []
            acc_reasoning: List[str] = []

            def _commit_stream_messages() -> None:
                full_content = "".join(acc_content).strip()
                full_reasoning = "".join(acc_reasoning).strip()
                if not full_content:
                    return
                with STATE.lock:
                    st2 = find_step(STATE.session, step_num) if STATE.session else None
                    if not st2:
                        return
                    m_list = st2.setdefault("messages", [])
                    if question:
                        m_list.append({"role": "user", "content": question})
                    m_list.append(
                        {
                            "role": "assistant",
                            "content": full_content,
                            "reasoning": full_reasoning,
                            "engine_label": engine_label,
                        }
                    )
                    if st2.get("status") == "pending":
                        st2["status"] = "previewed"
                    STATE._persist_session()
                    STATE.bump()

            try:
                for kind, delta in _stream_openai_chat(profile, msgs):
                    if kind == "reasoning":
                        acc_reasoning.append(delta)
                    else:
                        acc_content.append(delta)
                    chunk = f"data: {json.dumps({kind: delta}, ensure_ascii=False)}\n\n"
                    self.wfile.write(chunk.encode("utf-8"))
                    self.wfile.flush()

                _commit_stream_messages()
                self.wfile.write(b'data: {"done": true}\n\n')
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                _commit_stream_messages()
                return
            except Exception as exc:
                err_chunk = f"data: {json.dumps({'error': str(exc)}, ensure_ascii=False)}\n\n"
                try:
                    self.wfile.write(err_chunk.encode("utf-8"))
                    self.wfile.flush()
                except Exception:
                    pass
            return

        if path == "/api/config/profile":
            try:
                cfg = upsert_profile(body)
                with STATE.lock:
                    STATE.config = cfg
                    STATE.bump()
                self._send_json(200, {"ok": True, "config": public_config(cfg)})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
            return

        if path == "/api/config/select-engine":
            eng = str(body.get("engine") or HOST_ENGINE_ID).strip()
            with STATE.lock:
                cfg = load_config()
                valid = {HOST_ENGINE_ID} | {str(p.get("id")) for p in cfg.get("profiles", [])}
                cfg["active_engine"] = eng if eng in valid else HOST_ENGINE_ID
                save_config(cfg)
                STATE.config = cfg
                STATE.bump()
            self._send_json(200, {"ok": True, "active_engine": cfg["active_engine"]})
            return

        if path == "/api/config/models":
            base_url = str(body.get("base_url") or "").strip()
            api_key = str(body.get("api_key") or "").strip()
            profile_id = str(body.get("profile_id") or "").strip()
            if not api_key and profile_id:
                existing = get_profile(load_config(), profile_id)
                if existing:
                    api_key = str(existing.get("api_key") or "")
            try:
                models = fetch_remote_models(base_url, api_key)
                self._send_json(200, {"ok": True, "models": models})
            except Exception as exc:
                self._send_json(400, {"error": _friendly_api_error(None, str(exc))})
            return

        if path == "/api/window/show":
            _bring_window_front()
            self._send_json(200, {"ok": True, "ui_mode": STATE.ui_mode})
            return

        if path == "/api/window/toggle-top":
            with STATE.lock:
                cfg = load_config()
                new_val = not bool(cfg.get("always_on_top", True))
                cfg["always_on_top"] = new_val
                save_config(cfg)
                STATE.config = cfg
                STATE.bump()
            if STATE.ui_mode == "desktop" and STATE.window is not None:
                try:
                    STATE.window.on_top = new_val
                except Exception:
                    pass
                _bring_window_front()
            self._send_json(200, {"ok": True, "always_on_top": new_val, "ui_mode": STATE.ui_mode})
            return

        if path == "/api/archive/obsidian":
            with STATE.lock:
                if not STATE.session:
                    self._send_json(400, {"error": "当前没有可归档的课程"})
                    return
                session_copy = json.loads(json.dumps(STATE.session))
                journal_dir = Path(STATE.config.get("journal_dir") or DEFAULT_JOURNAL_DIR)
            quick_card = _generate_quick_card(session_copy)
            journal_dir.mkdir(parents=True, exist_ok=True)
            date_str = datetime.now().strftime("%Y-%m-%d")
            domain_seg = sanitize_filename_segment(session_copy.get("domain") or "工程实操")
            target = journal_dir / f"{date_str}-{domain_seg}.md"
            is_new = not target.exists()
            md = build_obsidian_markdown(session_copy, quick_card, is_new_file=is_new)
            with target.open("a", encoding="utf-8") as fh:
                fh.write(md)
            self._send_json(200, {"ok": True, "path": str(target)})
            return

        if path == "/api/restart":
            STATE.taking_over = True
            _clear_runtime()
            cmd = [sys.executable, str(Path(__file__).resolve()), "--wait-old-port", str(STATE.port)]
            try:
                if os.name == "nt":
                    si = subprocess.STARTUPINFO()
                    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    si.wShowWindow = 1
                    subprocess.Popen(cmd, close_fds=True, startupinfo=si, creationflags=0x00000008 | 0x00000200)
                else:
                    subprocess.Popen(cmd, close_fds=True, start_new_session=True)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(200, {"ok": True, "restarting": True})
            STATE.action_queue.put({"action": "_takeover"})
            if STATE.window is not None:
                threading.Thread(target=lambda: (time.sleep(0.15), STATE.window.destroy()), daemon=True).start()
            elif STATE.httpd is not None:
                threading.Thread(target=lambda: (time.sleep(0.15), STATE.httpd.shutdown()), daemon=True).start()
            return

        if path == "/api/shutdown":
            qs = parse_qs(parsed.query)
            takeover = qs.get("takeover", ["0"])[0] == "1" or bool(body.get("takeover"))
            if takeover:
                STATE.taking_over = True
                _clear_runtime()
                self._send_json(200, {"ok": True, "takeover": True})
                STATE.action_queue.put({"action": "_takeover"})
                delay = 0.1
            else:
                self._send_json(200, {"ok": True})
                STATE.action_queue.put({"action": "window_closed"})
                delay = 0.2
            if STATE.window is not None:
                threading.Thread(target=lambda: (time.sleep(delay), STATE.window.destroy()), daemon=True).start()
            elif STATE.httpd is not None:
                threading.Thread(target=lambda: (time.sleep(delay), STATE.httpd.shutdown()), daemon=True).start()
            return

        self._send_json(404, {"error": "not found"})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if not self._authorized(parsed):
            self._send_json(401, {"error": "unauthorized"})
            return
        if parsed.path == "/api/config/profile":
            pid = parse_qs(parsed.query).get("id", [""])[0]
            cfg = delete_profile(pid)
            with STATE.lock:
                STATE.config = cfg
                STATE.bump()
            self._send_json(200, {"ok": True, "config": public_config(cfg)})
            return
        self._send_json(404, {"error": "not found"})


def _write_runtime(port: int, token: str, ui_mode: str, desktop: str) -> None:
    url = f"http://127.0.0.1:{port}/?token={token}"
    atomic_write_text(
        RUNTIME_PATH,
        json.dumps(
            {
                "port": port,
                "token": token,
                "pid": os.getpid(),
                "ui_mode": ui_mode,
                "desktop": desktop,
                "url": url,
            },
            ensure_ascii=False,
        ),
    )


def _clear_runtime() -> None:
    try:
        if RUNTIME_PATH.exists():
            data = json.loads(RUNTIME_PATH.read_text(encoding="utf-8"))
            if data.get("pid") == os.getpid():
                RUNTIME_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def _check_existing_daemon() -> Optional[Dict[str, Any]]:
    if not RUNTIME_PATH.exists():
        return None
    try:
        rt = json.loads(RUNTIME_PATH.read_text(encoding="utf-8"))
        port = rt.get("port")
        token = str(rt.get("token") or "")
        if not port or not token:
            return None
        with httpx.Client(trust_env=False, timeout=1.5) as client:
            resp = client.get(
                f"http://127.0.0.1:{port}/api/ping",
                headers={"X-Tutor-Token": token},
            )
            if resp.status_code == 200:
                ping_data = resp.json()
                return {**rt, **ping_data}
    except Exception:
        return None
    return None


def main() -> None:
    _setup_safe_stdio()

    parser = argparse.ArgumentParser()
    parser.add_argument("--headless-test", action="store_true", help="Run HTTP server only for automated tests")
    parser.add_argument("--web-only", action="store_true", help="Serve dual-pane web UI without spawning pywebview")
    parser.add_argument("--wait-old-port", type=int, default=0, help="Wait for previous daemon port to exit before binding")
    args = parser.parse_args()

    if args.wait_old_port > 0:
        import socket

        deadline = time.time() + 3.0
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", args.wait_old_port), timeout=0.3):
                    pass
                time.sleep(0.15)
            except OSError:
                break

    desktop_name = _get_desktop_name()
    want_web_only = bool(args.headless_test or args.web_only or _is_sandbox_desktop(desktop_name))

    if not args.headless_test:
        existing = _check_existing_daemon()
        if existing:
            if not want_web_only:
                if existing.get("ui_mode") == "desktop":
                    try:
                        with httpx.Client(trust_env=False, timeout=2.0) as client:
                            client.post(
                                f"http://127.0.0.1:{existing['port']}/api/window/show",
                                headers={"X-Tutor-Token": str(existing["token"])},
                            )
                    except Exception:
                        pass
                    return
                old_port = existing["port"]
                old_token = str(existing["token"])
                try:
                    with httpx.Client(trust_env=False, timeout=2.0) as client:
                        client.post(
                            f"http://127.0.0.1:{old_port}/api/shutdown?takeover=1",
                            headers={"X-Tutor-Token": old_token},
                        )
                except Exception:
                    pass
                deadline = time.time() + 3.0
                while time.time() < deadline:
                    try:
                        with httpx.Client(trust_env=False, timeout=0.5) as client:
                            client.get(
                                f"http://127.0.0.1:{old_port}/api/ping",
                                headers={"X-Tutor-Token": old_token},
                            )
                    except Exception:
                        break
                    time.sleep(0.15)
            else:
                print(
                    f"ALREADY_RUNNING port={existing['port']} ui_mode={existing.get('ui_mode')} url={existing.get('url', '')}",
                    flush=True,
                )
                return

    with STATE.lock:
        STATE.session = STATE._load_saved_session()
        if STATE.session and STATE.session.get("steps") and STATE.focus_step is None:
            STATE.focus_step = int(STATE.session["steps"][0]["number"])
            STATE.focus_seq += 1
        STATE.desktop = desktop_name
        STATE.ui_mode = "web" if want_web_only else "desktop"

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), TutorHTTPHandler)
    STATE.httpd = httpd
    STATE.port = int(httpd.server_address[1])
    _write_runtime(STATE.port, STATE.token, STATE.ui_mode, STATE.desktop)

    srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    srv_thread.start()

    if want_web_only:
        if args.headless_test:
            print(f"HEADLESS_READY port={STATE.port}", flush=True)
        else:
            print(f"WEB_READY port={STATE.port} url={STATE.current_url()}", flush=True)
        try:
            srv_thread.join()
        except KeyboardInterrupt:
            pass
        finally:
            _clear_runtime()
        return

    import webview

    url = STATE.current_url()
    window = webview.create_window(
        title="learn-with-ai 学习悬浮窗",
        url=url,
        width=780,
        height=650,
        min_size=(660, 500),
        on_top=bool(STATE.config.get("always_on_top", True)),
        resizable=True,
    )
    STATE.window = window

    def _on_closed() -> None:
        if not STATE.taking_over:
            STATE.action_queue.put({"action": "window_closed"})
        _clear_runtime()
        try:
            httpd.shutdown()
        except Exception:
            pass

    window.events.closed += _on_closed
    try:
        webview.start(lambda: (time.sleep(0.25), _bring_window_front()), gui="edgechromium")
    finally:
        _clear_runtime()


if __name__ == "__main__":
    main()
