"""CLI bridge controller connecting Antigravity / Agent tools to tutor_daemon.py."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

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


def _venv_candidates() -> list[Path]:
    exe_name = "python.exe" if os.name == "nt" else "python"
    sub_dir = "Scripts" if os.name == "nt" else "bin"
    candidates: list[Path] = []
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


def _bootstrap_venv() -> Path:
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
        if venv_py.exists():
            chk = subprocess.run([str(venv_py), "-c", "import httpx"], capture_output=True)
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
    try:
        import httpx  # noqa: F401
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
    venv_py = _bootstrap_venv()
    if venv_py.exists() and venv_py.resolve() != current:
        raise SystemExit(subprocess.call([str(venv_py), *sys.argv]))
    raise RuntimeError("No usable Python virtual environment interpreter found.")


_ensure_venv_python()

sys.path.insert(0, str(SCRIPT_DIR))
import httpx  # noqa: E402
from tutor_config import DAEMON_VERSION, iter_runtime_paths, resolve_venv_python  # noqa: E402


def _parent_process_agent_name() -> Optional[str]:
    if os.name != "nt":
        return None
    try:
        import ctypes
        import ctypes.wintypes as wt

        TH32CS_SNAPPROCESS = 0x00000002

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wt.DWORD),
                ("cntUsage", wt.DWORD),
                ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD),
                ("szExeFile", wt.WCHAR * 260),
            ]

        kernel32 = ctypes.windll.kernel32
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snap == -1 or snap == ctypes.c_void_p(-1).value:
            return None
        procs: Dict[int, tuple[int, str]] = {}
        try:
            pe = PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
            while ok:
                procs[int(pe.th32ProcessID)] = (int(pe.th32ParentProcessID), str(pe.szExeFile or "").lower())
                ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
        finally:
            kernel32.CloseHandle(snap)

        rules = [
            ("dsh", "dsh"),
            ("cursor", "Cursor"),
            ("claude", "Claude Code"),
            ("codex", "Codex"),
            ("workbuddy", "WorkBuddy"),
            ("opencode", "OpenCode"),
            ("antigravity", "反重力"),
        ]
        pid = os.getpid()
        seen = set()
        for _ in range(8):
            info = procs.get(pid)
            if not info or pid in seen:
                break
            seen.add(pid)
            ppid, exe = info
            for needle, label in rules:
                if needle in exe:
                    return label
            pid = ppid
    except Exception:
        return None
    return None


def _detect_agent_name(explicit: Optional[str] = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    script_low = str(SCRIPT_DIR).lower()
    if any(k.startswith("DSH_") for k in os.environ) or "\\.dsh\\" in script_low or "/.dsh/" in script_low:
        return "dsh"
    if os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_ENTRYPOINT") or ".claude" in script_low:
        return "Claude Code"
    if os.environ.get("CURSOR_TRACE_ID") or os.environ.get("CURSOR_AGENT") or ".cursor" in script_low:
        return "Cursor"
    if any(k.startswith("CODEX_") for k in os.environ) or ".codex" in script_low:
        return "Codex"
    if ".workbuddy" in script_low:
        return "WorkBuddy"
    parent_hit = _parent_process_agent_name()
    if parent_hit:
        return parent_hit
    if os.environ.get("ANTIGRAVITY_AGENT"):
        return "反重力"
    return "AI 助手"


def _read_runtime_candidates() -> list[Dict[str, Any]]:
    out: list[Dict[str, Any]] = []
    for rp in iter_runtime_paths():
        if not rp.exists():
            continue
        try:
            data = json.loads(rp.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("port") and data.get("token"):
                out.append(data)
        except Exception:
            pass
    return out


def _ping_one(rt: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        with httpx.Client(trust_env=False, timeout=2.0) as client:
            resp = client.get(
                f"http://127.0.0.1:{rt['port']}/api/ping",
                headers={"X-Tutor-Token": str(rt["token"])},
            )
            if resp.status_code == 200:
                ping_data = resp.json() if resp.content else {}
                if isinstance(ping_data, dict):
                    merged = {**rt, **ping_data}
                    merged.setdefault("url", f"http://127.0.0.1:{merged['port']}/?token={merged['token']}")
                    return merged
                return rt
    except Exception:
        return None
    return None


def _ping(rt: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    if rt is not None:
        return _ping_one(rt)
    for cand in _read_runtime_candidates():
        hit = _ping_one(cand)
        if hit:
            return hit
    return None


def _ensure_daemon(wait_sec: float = 15.0) -> Dict[str, Any]:
    rt = _ping()
    if rt and rt.get("daemon_version") == DAEMON_VERSION:
        return rt
    if rt and rt.get("daemon_version") != DAEMON_VERSION:
        old_port = rt["port"]
        old_token = str(rt["token"])
        restarted = False
        try:
            with httpx.Client(trust_env=False, timeout=2.5) as client:
                r = client.post(
                    f"http://127.0.0.1:{old_port}/api/restart",
                    headers={"X-Tutor-Token": old_token},
                )
                restarted = r.status_code == 200
                if not restarted:
                    client.post(
                        f"http://127.0.0.1:{old_port}/api/shutdown?takeover=1",
                        headers={"X-Tutor-Token": old_token},
                    )
        except Exception:
            pass
        deadline = time.time() + 3.0
        while time.time() < deadline:
            if _ping_one(rt) is None:
                break
            time.sleep(0.15)
        if restarted:
            deadline2 = time.time() + 6.0
            while time.time() < deadline2:
                new_rt = _ping()
                if new_rt and new_rt.get("daemon_version") == DAEMON_VERSION:
                    return new_rt
                time.sleep(0.25)
        new_rt = _ping()
        if new_rt and new_rt.get("daemon_version") == DAEMON_VERSION:
            return new_rt

    daemon_script = SCRIPT_DIR / "tutor_daemon.py"
    py_exe = resolve_venv_python(SCRIPT_DIR, prefer_windowless=True)
    kwargs: Dict[str, Any] = {"close_fds": True}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 1  # SW_SHOWNORMAL (override Node.js windowsHide)
        kwargs["startupinfo"] = si
        flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(
                [str(py_exe), str(daemon_script)],
                creationflags=flags | 0x01000000,  # CREATE_BREAKAWAY_FROM_JOB
                **kwargs,
            )
        except Exception:
            subprocess.Popen(
                [str(py_exe), str(daemon_script)],
                creationflags=flags,
                **kwargs,
            )
    else:
        subprocess.Popen([str(py_exe), str(daemon_script)], start_new_session=True, **kwargs)

    deadline = time.time() + wait_sec
    while time.time() < deadline:
        rt = _ping()
        if rt:
            return rt
        time.sleep(0.35)
    raise RuntimeError("悬浮窗进程启动超时，请确认已安装 pywebview 且 WebView2 可用。")


def _post(rt: Dict[str, Any], path: str, payload: Dict[str, Any], timeout: float = 15.0) -> Dict[str, Any]:
    with httpx.Client(trust_env=False, timeout=timeout) as client:
        resp = client.post(
            f"http://127.0.0.1:{rt['port']}{path}",
            headers={"X-Tutor-Token": str(rt["token"])},
            json=payload,
        )
        data = resp.json() if resp.content else {}
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code}: {data}")
        return data


def _wait_for_action(rt: Dict[str, Any]) -> Dict[str, Any]:
    with httpx.Client(trust_env=False, timeout=30.0) as client:
        while True:
            need_reconnect = False
            try:
                resp = client.get(
                    f"http://127.0.0.1:{rt['port']}/api/host/wait-action?timeout=20",
                    headers={"X-Tutor-Token": str(rt["token"])},
                )
                if resp.status_code != 200:
                    need_reconnect = True
                else:
                    data = resp.json()
                    if data.get("has_action"):
                        return data["action"]
                    if data.get("takeover"):
                        need_reconnect = True
            except Exception:
                need_reconnect = True

            if need_reconnect:
                reconnected = False
                for _ in range(15):
                    time.sleep(0.35)
                    new_rt = _ping()
                    if new_rt:
                        rt = new_rt
                        reconnected = True
                        break
                if not reconnected:
                    return {"action": "window_closed"}


def _read_text_arg(text: Optional[str], file_path: Optional[str], use_stdin: bool = False) -> str:
    if use_stdin:
        return sys.stdin.read()
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    return text or ""


def main() -> None:
    parser = argparse.ArgumentParser(description="learn-with-ai floating tutor controller")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ping")
    sub.add_parser("ensure-daemon")
    sub.add_parser("close")
    sub.add_parser("poll")

    for name in ("start", "load"):
        p = sub.add_parser(name)
        p.add_argument("--session-file", default=None)
        p.add_argument("--stdin", action="store_true")
        p.add_argument("--agent-name", default=None)
        p.add_argument("--wait", action="store_true")

    p_exec = sub.add_parser("mark-executing")
    p_exec.add_argument("--step", type=int, required=True)

    p_res = sub.add_parser("push-result")
    p_res.add_argument("--step", type=int, required=True)
    p_res.add_argument("--status", choices=["done", "failed"], default="done")
    p_res.add_argument("--result", default=None)
    p_res.add_argument("--result-file", default=None)
    p_res.add_argument("--stdin", action="store_true")
    p_res.add_argument("--focus-step", type=int, default=None)
    p_res.add_argument("--wait", action="store_true")

    p_exp = sub.add_parser("push-explanation")
    p_exp.add_argument("--step", type=int, required=True)
    p_exp.add_argument("--markdown", default=None)
    p_exp.add_argument("--markdown-file", default=None)
    p_exp.add_argument("--stdin", action="store_true")
    p_exp.add_argument("--wait", action="store_true")

    p_wait = sub.add_parser("wait")
    p_wait.add_argument("--once", action="store_true")

    args = parser.parse_args()

    if args.cmd == "ping":
        rt = _ping()
        if rt:
            print(
                f"RUNNING port={rt['port']} pid={rt.get('pid')} "
                f"ui_mode={rt.get('ui_mode', 'unknown')} "
                f"host_connected={bool(rt.get('host_connected'))} "
                f"url={rt.get('url', '')}"
            )
            raise SystemExit(0)
        print("NOT_RUNNING")
        raise SystemExit(1)

    if args.cmd == "ensure-daemon":
        rt = _ensure_daemon()
        print(f"READY port={rt['port']} pid={rt.get('pid')} ui_mode={rt.get('ui_mode', 'unknown')} url={rt.get('url', '')}")
        return

    if args.cmd == "close":
        rt = _ping()
        if rt:
            _post(rt, "/api/shutdown", {})
        print("CLOSED")
        return

    if args.cmd in ("start", "load"):
        rt = _ensure_daemon()
        raw_json = _read_text_arg(None, args.session_file, use_stdin=args.stdin)
        if not raw_json.strip():
            raise RuntimeError("请通过 --session-file 或 --stdin 提供会话 JSON")
        session = json.loads(raw_json)
        if not session.get("agent_name"):
            session["agent_name"] = _detect_agent_name(args.agent_name)
        elif args.agent_name:
            session["agent_name"] = args.agent_name.strip()
        _post(rt, "/api/session/load", session)
        if not args.wait:
            print(
                json.dumps(
                    {
                        "ok": True,
                        "port": rt["port"],
                        "ui_mode": rt.get("ui_mode"),
                        "url": rt.get("url"),
                        "agent_name": session["agent_name"],
                        "loaded": True,
                    },
                    ensure_ascii=False,
                )
            )
            return
        action = _wait_for_action(rt)
        print(json.dumps(action, ensure_ascii=False))
        return

    rt = _ping()
    if not rt:
        print(json.dumps({"action": "window_closed", "error": "daemon not running"}, ensure_ascii=False))
        raise SystemExit(1)

    if args.cmd == "poll":
        with httpx.Client(trust_env=False, timeout=5.0) as client:
            resp = client.get(
                f"http://127.0.0.1:{rt['port']}/api/host/poll-action",
                headers={"X-Tutor-Token": str(rt["token"])},
            )
            data = resp.json() if resp.content else {"has_action": False}
            print(json.dumps(data, ensure_ascii=False))
        return

    if args.cmd == "mark-executing":
        _post(rt, "/api/session/step-status", {"step": args.step, "status": "executing"})
        print(json.dumps({"ok": True}, ensure_ascii=False))
        return

    if args.cmd == "push-result":
        payload: Dict[str, Any] = {
            "step": args.step,
            "status": args.status,
            "execution_result": _read_text_arg(args.result, args.result_file, use_stdin=args.stdin),
        }
        if args.focus_step is not None:
            payload["focus_step"] = args.focus_step
        _post(rt, "/api/session/step-status", payload)
        if not args.wait:
            print(json.dumps({"ok": True}, ensure_ascii=False))
            return
        action = _wait_for_action(rt)
        print(json.dumps(action, ensure_ascii=False))
        return

    if args.cmd == "push-explanation":
        md = _read_text_arg(args.markdown, args.markdown_file, use_stdin=args.stdin)
        _post(rt, "/api/session/host-explanation", {"step": args.step, "markdown": md})
        if not args.wait:
            print(json.dumps({"ok": True}, ensure_ascii=False))
            return
        action = _wait_for_action(rt)
        print(json.dumps(action, ensure_ascii=False))
        return

    if args.cmd == "wait":
        action = _wait_for_action(rt)
        print(json.dumps(action, ensure_ascii=False))


if __name__ == "__main__":
    main()
