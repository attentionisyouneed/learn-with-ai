"""Runtime configuration and HTTP client helpers for learn-with-ai v2.1.

User API keys and profiles live strictly in %APPDATA%/LearnWithAI local settings,
never inside the skill repository or distributed zip package.
By default, NO external API profile is pre-configured — users add their own
OpenAI-compatible APIs in the floating tutor's Settings dialog, and the active
engine defaults cleanly to "host-dialog" (the owning Agent conversation).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

DAEMON_VERSION = "2.3.1"
HOST_ENGINE_ID = "host-dialog"


def _default_journal_dir() -> str:
    """Resolve default journal dir without assuming any specific drive letter.

    Priority: <source_dir>/journal from env.json -> ~/Documents/LearnWithAI-Notes.
    """
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else (Path.home() / ".config")
    env_paths = [base / "LearnWithAI" / "env.json"]
    override = os.environ.get("LEARN_WITH_AI_DATA_DIR", "").strip()
    if override:
        env_paths.insert(0, Path(override) / "env.json")
    for ep in env_paths:
        try:
            if not ep.exists():
                continue
            data = json.loads(ep.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            src = str(data.get("source_dir") or "").strip()
            if not src:
                continue
            src_path = Path(src).expanduser()
            anchor = src_path.anchor
            if src_path.is_absolute() and (not anchor or Path(anchor).exists()):
                return str(src_path / "journal")
        except Exception:
            continue
    return str(Path.home() / "Documents" / "LearnWithAI-Notes")


DEFAULT_JOURNAL_DIR = _default_journal_dir()


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp_{os.getpid()}_{secrets.token_hex(4)}"
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
        path.write_text(content, encoding="utf-8")


def _primary_data_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else (Path.home() / ".config")
    return base / "LearnWithAI"


def _fallback_data_dir() -> Path:
    return Path(tempfile.gettempdir()) / "LearnWithAI"


def _dir_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / f".probe_{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except Exception:
        return False


PRIMARY_DATA_DIR = _primary_data_dir()
FALLBACK_DATA_DIR = _fallback_data_dir()


def get_data_dir() -> Path:
    override = os.environ.get("LEARN_WITH_AI_DATA_DIR", "").strip()
    if override:
        data_dir = Path(override)
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir
    if _dir_writable(PRIMARY_DATA_DIR):
        return PRIMARY_DATA_DIR
    FALLBACK_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return FALLBACK_DATA_DIR


DATA_DIR = get_data_dir()
CONFIG_FILENAME = "config" ".json"
CONFIG_PATH = DATA_DIR / CONFIG_FILENAME
RUNTIME_PATH = DATA_DIR / "runtime.json"
ACTIVE_SESSION_PATH = DATA_DIR / "active_session.json"
ENV_CONFIG_PATH = DATA_DIR / "env.json"


def iter_runtime_paths() -> List[Path]:
    override = os.environ.get("LEARN_WITH_AI_DATA_DIR", "").strip()
    if override:
        return [Path(override) / "runtime.json"]
    out: List[Path] = []
    seen = set()
    for d in (PRIMARY_DATA_DIR, DATA_DIR, FALLBACK_DATA_DIR):
        p = d / "runtime.json"
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def resolve_venv_python(script_dir: Optional[Path] = None, prefer_windowless: bool = False) -> Path:
    exe_names: List[str] = []
    if prefer_windowless and os.name == "nt":
        exe_names.append("pythonw.exe")
    exe_names.append("python.exe" if os.name == "nt" else "python")

    env_paths = [ENV_CONFIG_PATH]
    prim_env = PRIMARY_DATA_DIR / "env.json"
    if str(prim_env).lower() != str(ENV_CONFIG_PATH).lower():
        env_paths.append(prim_env)

    # 1. env.json explicit paths
    for ep in env_paths:
        if not ep.exists():
            continue
        try:
            env_data = json.loads(ep.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(env_data, dict):
            continue
        keys = ["venv_pythonw", "venv_python"] if (prefer_windowless and os.name == "nt") else ["venv_python"]
        for k in keys:
            val = str(env_data.get(k) or "").strip()
            if val and Path(val).exists():
                return Path(val)

    # 2. Well-known venv roots: current script's parent .venv -> ~/.agents fallback
    roots: List[Path] = []
    if script_dir is not None:
        roots.append(Path(script_dir).resolve().parent)
    else:
        roots.append(Path(__file__).resolve().parent.parent)
    roots.append(Path.home() / ".agents" / "skills" / "learn-with-ai")

    sub_dirs = ("Scripts",) if os.name == "nt" else ("bin",)
    for exe in exe_names:
        for root in roots:
            for sd in sub_dirs:
                cand = root / ".venv" / sd / exe
                if cand.exists():
                    return cand

    return Path(sys.executable)


def default_config() -> Dict[str, Any]:
    return {
        "active_engine": HOST_ENGINE_ID,
        "profiles": [],
        "journal_dir": DEFAULT_JOURNAL_DIR,
        "always_on_top": True,
    }


def load_config() -> Dict[str, Any]:
    cfg = default_config()
    src = CONFIG_PATH
    if not src.exists():
        prim = PRIMARY_DATA_DIR / CONFIG_FILENAME
        if not os.environ.get("LEARN_WITH_AI_DATA_DIR", "").strip() and prim.exists():
            src = prim
        else:
            return cfg
    try:
        raw = json.loads(src.read_text(encoding="utf-8"))
    except Exception:
        return cfg
    if not isinstance(raw, dict):
        return cfg
    if isinstance(raw.get("profiles"), list):
        cfg["profiles"] = [p for p in raw["profiles"] if isinstance(p, dict) and p.get("id")]
    if isinstance(raw.get("active_engine"), str) and raw["active_engine"].strip():
        cfg["active_engine"] = raw["active_engine"].strip()
    if isinstance(raw.get("journal_dir"), str) and raw["journal_dir"].strip():
        cfg["journal_dir"] = raw["journal_dir"].strip()
    if isinstance(raw.get("always_on_top"), bool):
        cfg["always_on_top"] = raw["always_on_top"]

    valid_ids = {HOST_ENGINE_ID} | {str(p.get("id")) for p in cfg["profiles"]}
    if cfg["active_engine"] not in valid_ids:
        cfg["active_engine"] = HOST_ENGINE_ID
    return cfg


def save_config(cfg: Dict[str, Any]) -> Path:
    atomic_write_text(CONFIG_PATH, json.dumps(cfg, ensure_ascii=False, indent=2))
    return CONFIG_PATH


def public_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Return config safe for UI display (masks API keys)."""
    profiles_pub: List[Dict[str, Any]] = []
    for p in cfg.get("profiles", []):
        key = str(p.get("api_key") or "")
        masked = f"{key[:4]}***{key[-3:]}" if len(key) > 8 else ("***" if key else "")
        profiles_pub.append(
            {
                "id": p.get("id"),
                "name": p.get("name", ""),
                "base_url": p.get("base_url", ""),
                "model": p.get("model", ""),
                "has_key": bool(key),
                "api_key_masked": masked,
            }
        )
    return {
        "active_engine": cfg.get("active_engine", HOST_ENGINE_ID),
        "profiles": profiles_pub,
        "journal_dir": cfg.get("journal_dir", DEFAULT_JOURNAL_DIR),
        "always_on_top": bool(cfg.get("always_on_top", True)),
        "config_path": str(CONFIG_PATH),
    }


def normalize_base_url(url: str) -> str:
    raw = str(url or "").replace("\u200b", "").replace("\ufeff", "").replace("：", ":")
    raw = raw.strip().strip('"').strip("'").rstrip("/")
    if not raw:
        return ""
    # Fix missing colon in scheme, e.g. "https//api.deepseek.com"
    raw = re.sub(r"^(https?)//+", r"\1://", raw, flags=re.IGNORECASE)
    # Collapse duplicated leading schemes, e.g. "https://https//api.deepseek.com"
    while True:
        m = re.match(r"^https?://+(https?)(?::?//+|\s*/+)(.+)$", raw, flags=re.IGNORECASE)
        if not m:
            break
        raw = f"{m.group(1).lower()}://{m.group(2)}"
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    # Strip accidental full endpoint suffixes
    raw = re.sub(r"/(?:chat/completions|completions|models)/?$", "", raw, flags=re.IGNORECASE).rstrip("/")
    parsed = urlparse(raw)
    if not parsed.path or parsed.path == "/":
        raw = raw + "/v1"
    return raw


def is_local_url(url: str) -> bool:
    if not url:
        return False
    raw = url.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw
    host = (urlparse(raw).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "::1")


def make_http_client(base_url: str, timeout: float = 120.0):
    import httpx

    return httpx.Client(
        trust_env=not is_local_url(base_url),
        timeout=httpx.Timeout(timeout, connect=15.0),
    )


def get_profile(cfg: Dict[str, Any], profile_id: str) -> Optional[Dict[str, Any]]:
    for p in cfg.get("profiles", []):
        if str(p.get("id")) == str(profile_id):
            return p
    return None


def upsert_profile(profile_data: Dict[str, Any]) -> Dict[str, Any]:
    cfg = load_config()
    name = str(profile_data.get("name") or "").strip()
    base_url = normalize_base_url(str(profile_data.get("base_url") or ""))
    model = str(profile_data.get("model") or "").strip()
    raw_key = str(profile_data.get("api_key") or "").replace("\u200b", "").replace("\ufeff", "").strip().strip('"').strip("'")
    if raw_key.lower().startswith("bearer "):
        raw_key = raw_key[7:].strip()
    pid = str(profile_data.get("id") or "").strip()

    if not base_url:
        raise ValueError("请填写 Base URL（例如 https://api.deepseek.com/v1）")

    existing = get_profile(cfg, pid) if pid else None
    effective_key = raw_key if raw_key else (str(existing.get("api_key") or "").replace("\u200b", "").replace("\ufeff", "").strip() if existing else "")

    if effective_key and not effective_key.isascii():
        raise ValueError("API Key 中包含中文字符或不可见特殊符号，请重新复制纯英文数字密钥")

    if not existing and not effective_key and not is_local_url(base_url):
        raise ValueError("新增外部 API 时请填写 API Key（若要修改已有渠道，请点上方列表右侧的『编辑』）")

    if not model:
        try:
            models = fetch_remote_models(base_url, effective_key)
        except Exception as exc:
            raise ValueError(
                f"未能自动拉取模型列表（{exc}），请检查 Base URL 与 API Key，或手动填写 Model 名称"
            ) from exc
        model = next(
            (m for m in models if not any(x in m.lower() for x in ("embed", "rerank", "tts", "whisper"))),
            models[0],
        )

    if not name:
        name = model or urlparse(base_url).hostname or "自定义 API"

    if existing:
        existing["name"] = name
        existing["base_url"] = base_url
        existing["model"] = model
        # Keep old key if edit form left password field blank
        if raw_key:
            existing["api_key"] = raw_key
        target_id = str(existing["id"])
    else:
        target_id = pid or f"prof_{secrets.token_hex(4)}"
        cfg["profiles"].append(
            {
                "id": target_id,
                "name": name,
                "base_url": base_url,
                "api_key": effective_key,
                "model": model,
            }
        )

    cfg["active_engine"] = target_id
    save_config(cfg)
    return cfg


def delete_profile(profile_id: str) -> Dict[str, Any]:
    cfg = load_config()
    cfg["profiles"] = [p for p in cfg.get("profiles", []) if str(p.get("id")) != str(profile_id)]
    if cfg.get("active_engine") == profile_id:
        cfg["active_engine"] = (
            str(cfg["profiles"][0]["id"]) if cfg["profiles"] else HOST_ENGINE_ID
        )
    save_config(cfg)
    return cfg


def fetch_remote_models(base_url: str, api_key: str) -> List[str]:
    norm = normalize_base_url(base_url)
    if not norm:
        raise RuntimeError("Base URL 不能为空")
    headers: Dict[str, str] = {}
    if api_key and api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"
    url = f"{norm}/models"
    with make_http_client(norm, timeout=15.0) as client:
        resp = client.get(url, headers=headers)
    if resp.status_code != 200:
        raise RuntimeError(f"请求 {url} 失败：HTTP {resp.status_code} {resp.text[:200]}")
    try:
        payload = resp.json()
    except Exception as exc:
        raise RuntimeError(f"返回的不是有效 JSON：{exc}") from exc
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list):
        raise RuntimeError("返回 JSON 缺少 data 列表")
    models = [str(item.get("id")).strip() for item in data if isinstance(item, dict) and item.get("id")]
    if not models:
        raise RuntimeError("接口连接成功，但未返回任何模型")
    return models
