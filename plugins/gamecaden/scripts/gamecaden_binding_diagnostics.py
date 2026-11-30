"""Explain a retired Claude Code cache pin before a project dispatches local I/O.

Copy this file beside a project-owned caller so it survives removal of the
pinned package. The host registry identifies possible replacements only.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat


_MARKER = ".orphaned_at"
_SCOPES = ("local", "project", "user")


def _version(value):
    # Gamecaden release versions are single path components.
    return isinstance(value, str) and re.fullmatch(r"[0-9][A-Za-z0-9.+-]*", value) is not None


def _registered_version(config, market, package, project):
    registry = config / "plugins" / "installed_plugins.json"
    try:
        data = json.loads(registry.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or data.get("version") != 2 or not isinstance(data.get("plugins"), dict):
            return None
        entries = data["plugins"].get(f"gamecaden@{market}")
        if not isinstance(entries, list) or any(not isinstance(entry, dict) or entry.get("scope") not in _SCOPES
                                                for entry in entries):
            return None
        for scope in _SCOPES:
            matches = [entry for entry in entries if entry["scope"] == scope]
            if scope != "user":
                matches = [entry for entry in matches if isinstance(entry.get("projectPath"), str)
                           and Path(entry["projectPath"]) == project]
            if matches:
                break
        else:
            return None
        # Ambiguous or stale entries at the effective scope cannot select a
        # replacement. Never fall through to a different scope in that case.
        version = matches[0].get("version")
        if not _version(version) or version == package.name:
            return None
        candidate = package.parent / version
        if any(entry.get("version") != version or not isinstance(entry.get("installPath"), str)
               or Path(entry["installPath"]) != candidate for entry in matches):
            return None
        if not stat.S_ISDIR(candidate.lstat().st_mode):
            return None
        try:
            (candidate / _MARKER).lstat()
        except FileNotFoundError:
            return version
    except (OSError, UnicodeError, ValueError, RecursionError):
        pass
    return None


def migration_hint(package_root, package_version, project_root, *, unexpected_files=None, language="en"):
    """Return a diagnostic, or None to retain the caller's original error.

    With no extra-file list, only a missing package root is eligible. Supply
    the complete unexpected-file list only after all pinned resources match.
    """
    if unexpected_files is not None and set(unexpected_files) != {_MARKER}:
        return None
    package = Path(package_root)
    if not _version(package_version) or package.name != package_version:
        return None
    try:
        config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")).expanduser()
        parts = package.relative_to(config / "plugins" / "cache").parts
        if not package.is_absolute() or len(parts) != 3 or parts[1] != "gamecaden" or parts[0] == "..":
            return None
        if unexpected_files is None:
            try:
                package.lstat()
            except FileNotFoundError:
                pass
            else:
                return None
        elif not stat.S_ISREG((package / _MARKER).lstat().st_mode):
            return None
    except (OSError, ValueError, RuntimeError):
        return None

    registered = _registered_version(config, parts[0], package, Path(project_root))
    if unexpected_files is None and registered is None:
        return None
    if language == "zh" or language.startswith("zh-"):
        reason = "缓存目录已缺失" if unexpected_files is None else f"缓存含退役标记 {_MARKER}"
        host = f"Claude 为此项目登记的安装版本为 {registered}。" if registered else ""
        return (f"binding_migration_required — 项目绑定的 Gamecaden {package_version} {reason}。{host}"
                "本次 I/O 请求尚未发送。请核验要使用的安装包，在获准换绑后一起更新路径、版本和清单摘要，"
                "再通过项目原入口重试。")
    reason = "is missing" if unexpected_files is None else f"has the retirement marker {_MARKER}"
    host = f" Claude registers version {registered} for this project." if registered else ""
    return (f"binding_migration_required — the cache for the project's Gamecaden {package_version} pin {reason}.{host} "
            "The I/O request was not sent. Verify the intended package, update the path, version and manifest digest "
            "together when the rebind is authorized, then retry through the project entrypoint.")
