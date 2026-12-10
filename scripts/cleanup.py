#!/usr/bin/env python3
"""macOS Claude 换号彻底清理与只读审计脚本（支持关闭浏览器后精准清理目标域名 Cookies 与 IndexedDB，不碰书签和密码）。"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import uuid

# 绝对保护白名单：绝不允许作为删除或移动目标
PROTECTED_CLAUDE_ENTRIES = {
    "CLAUDE.md", "agents", "backups", "commands", "debug", "file-history",
    "history.jsonl", "hooks", "mcp-servers", "plans", "plugins", "projects",
    "scheduled-tasks", "scripts", "session-env", "sessions", "settings.json",
    "settings.local.json", "skills", "tasks", "todos", "usage-data",
}
PROTECTED_DESKTOP_ENTRIES = {
    "claude_desktop_config.json", "claude-code-sessions",
    "local-agent-mode-sessions", "scratch-workspaces",
}

# 可再生缓存与日志（safe 与 full 都会清理）
SAFE_MOVE_RELATIVE = [
    ".claude/cache",
    ".claude/stats-cache.json",
    ".claude/telemetry",
    ".claude/usage.jsonl",
    ".claude/usage.with-fix.jsonl",
    "Library/Caches/claude-cli-nodejs",
    "Library/Logs/Claude",
] + [
    "Library/Application Support/Claude/" + name
    for name in (
        "Cache", "Code Cache", "GPUCache", "DawnGraphiteCache",
        "DawnWebGPUCache", "GPUPersistentCache", "GraphiteDawnCache",
        "Crashpad", "sentry", "window-state.json", "vm-support-probe.json",
    )
]
SAFE_MOVE_GLOBS = [
    ".claude/policy-limits.json*",
    ".claude/remote-settings.json*",
    "Library/Caches/com.anthropic.claudefordesktop*",
    "Library/Logs/DiagnosticReports/Claude*",
    "Library/Application Support/CrashReporter/Claude*",
]

# CLI / Desktop 账号与隐藏缓存键（safe 与 full 都会清理）
ACCOUNT_CACHE_KEYS = (
    "oauthAccount",
    "accountUuid",
    "oauth:tokenCache",
    "oauth:tokenCacheV2",
    "lastKnownAccountUuid",
    "additionalModelCostsCache",
    "additionalModelOptionsCache",
    "autoCompactWindowsCache",
    "cachedChromeExtensionInstalled",
    "cachedDynamicConfigs",
    "cachedExperimentData",
    "cachedExperimentFeatures",
    "cachedExtraUsageDisabledReason",
    "cachedGrowthBookFeatures",
    "cachedGrowthBookFeaturesAt",
    "cachedStatsigGates",
    "clientDataCache",
    "clientDataCacheSlots",
    "feedbackSurveyState",
    "groveConfigCache",
    "metricsStatusCache",
    "modelAccessCache",
    "orgModelDefaultCache",
    "passesEligibilityCache",
    "s1mAccessCache",
)

# full 模式轮换的本机身份键 + 清理的时间键
IDENTITY_ROTATE_KEYS = ("userID", "machineID", "anonymousId")
FULL_EXTRA_DROP_KEYS = ("firstStartTime",)

# full 模式额外清理的 Desktop 登录态、设备记录与隐藏系统目录（保留 MCP 配置和本地会话）
FULL_MOVE_RELATIVE = [
    "Library/Application Support/Claude/" + name
    for name in (
        "Cookies", "Cookies-journal", "Local Storage", "Session Storage",
        "IndexedDB", "Network", "Preferences", "TransportSecurity",
        "Trust Tokens", "Trust Tokens-journal", "Shared Dictionary",
        "WebStorage", "DIPS", "DIPS-wal",
        "ant-did", "ant-device-registry.json",
    )
] + [
    "Library/Application Support/Claude-3p",
    "Library/Application Support/com.anthropic.claudefordesktop",
    "Library/HTTPStorages/com.anthropic.claudefordesktop",
    "Library/WebKit/com.anthropic.claudefordesktop",
    "Library/Preferences/com.anthropic.claudefordesktop.plist",
    "Library/Saved Application State/com.anthropic.claudefordesktop.savedState",
    ".config/claude-code",
]
FULL_MOVE_GLOBS = [
    "Library/Preferences/ByHost/com.anthropic.claudefordesktop*.plist",
]

# macOS 登录钥匙串清理白名单服务名（仅 full 模式）
KEYCHAIN_SERVICES = (
    "Claude Code-credentials",
    "Claude Safe Storage",
    "Claude Code-write-check",
)

# 浏览器只读盘点配置
TARGET_DOMAINS = ("claude.ai", "claude.com", "anthropic.com", "stripe.com", "link.com")
CLAUDE_EXTENSION_IDS = ("fcoeoabgfenejglbffodgkkbkcdhcgfn",)
CHROMIUM_BROWSERS = (
    ("Google Chrome", "Library/Application Support/Google/Chrome"),
    ("Microsoft Edge", "Library/Application Support/Microsoft Edge"),
    ("Arc", "Library/Application Support/Arc/User Data"),
    ("Brave", "Library/Application Support/BraveSoftware/Brave-Browser"),
)
SHELL_RC_FILES = (".zshrc", ".zprofile", ".bashrc", ".bash_profile")
TARGET_DOMAIN_RE = re.compile(
    r"(?:^|[._/:-])(?:claude\.ai|claude\.com|anthropic\.com|stripe\.com|link\.com)(?:[._/:-]|$)",
    re.IGNORECASE,
)


def matches_target_domain(name: str) -> bool:
    return bool(TARGET_DOMAIN_RE.search(name))


def safe_path(home: Path, path: Path) -> Path:
    resolved_home = home.resolve()
    try:
        rel = path.relative_to(resolved_home)
    except ValueError as exc:
        raise RuntimeError(f"路径越界，拒绝访问: {path}") from exc

    # 拒绝路径链路中出现符号链接
    cur = resolved_home
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise RuntimeError(f"拒绝符号链接路径: {cur}")

    # 保护白名单强校验
    if len(rel.parts) >= 2 and rel.parts[0] == ".claude" and rel.parts[1] in PROTECTED_CLAUDE_ENTRIES:
        if rel.parts[1] != "backups":
            raise RuntimeError(f"命中绝对保护路径，拒绝操作: {path}")
    if (
        len(rel.parts) >= 4
        and rel.parts[:3] == ("Library", "Application Support", "Claude")
        and rel.parts[3] in PROTECTED_DESKTOP_ENTRIES
    ):
        raise RuntimeError(f"命中 Desktop 保护路径，拒绝操作: {path}")
    return path


def inventory(path: Path) -> dict[str, dict[str, object]]:
    def file_info(p: Path) -> dict[str, object]:
        if p.is_symlink():
            raise RuntimeError(f"目标内含符号链接，停止: {p}")
        if p.is_dir():
            return {"type": "directory"}
        if not p.is_file():
            raise RuntimeError(f"目标含非普通文件，停止: {p}")
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return {"sha256": h.hexdigest(), "size": p.stat().st_size}

    result = {".": file_info(path)}
    if path.is_dir():
        for child in sorted(path.rglob("*")):
            result[str(child.relative_to(path))] = file_info(child)
    return result


def write_json_atomic(path: Path, data: object) -> None:
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o600
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.clean-")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def check_processes() -> None:
    r = subprocess.run(["ps", "-axo", "pid=,comm=,args="], capture_output=True, text=True, check=True)
    my_pid = str(os.getpid())
    active = []
    for line in r.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) < 2 or parts[0] == my_pid:
            continue
        comm = Path(parts[1]).name.lower()
        args = parts[2] if len(parts) == 3 else ""
        first_arg = Path(args.split(None, 1)[0]).name.lower() if args else ""
        if comm in {"claude", "claude-code"} or first_arg in {"claude", "claude-code"} or "/Claude.app/" in args:
            active.append(line.strip())
    if active:
        raise RuntimeError("检测到 Claude Code 或 Claude Desktop 仍在运行，请先正常退出后再执行清理。")

    pid = os.getppid()
    for _ in range(20):
        pr = subprocess.run(["ps", "-p", str(pid), "-o", "ppid=,comm="], capture_output=True, text=True, check=True)
        parts = pr.stdout.strip().split(None, 1)
        if len(parts) != 2:
            break
        if Path(parts[1]).name.lower() in {"claude", "claude-code"}:
            raise RuntimeError("不能由正在运行的 Claude Code 清理自身目录，请切换到 Codex、Gemini 或普通终端执行。")
        nxt = int(parts[0])
        if nxt <= 1 or nxt == pid:
            break
        pid = nxt


def running_under_claude() -> bool:
    pid = os.getppid()
    for _ in range(20):
        pr = subprocess.run(["ps", "-p", str(pid), "-o", "ppid=,comm="], capture_output=True, text=True, check=False)
        parts = pr.stdout.strip().split(None, 1)
        if len(parts) != 2:
            return False
        if Path(parts[1]).name.lower() in {"claude", "claude-code"}:
            return True
        nxt = int(parts[0])
        if nxt <= 1 or nxt == pid:
            return False
        pid = nxt
    return False


def audit_keychain() -> list[str]:
    if sys.platform != "darwin":
        return []
    r = subprocess.run(["security", "dump-keychain"], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        return []
    services = set()
    for block in r.stdout.split("keychain: "):
        if not any(w in block.lower() for w in ("claude", "anthropic")):
            continue
        m = re.search(r'"svce"<blob>="([^"]+)"', block)
        if m:
            services.add(m.group(1))
    return sorted(services)


def delete_keychain_services(services: list[str]) -> dict[str, int]:
    deleted: dict[str, int] = {}
    for svc in services:
        if svc not in KEYCHAIN_SERVICES:
            continue
        count = 0
        for _ in range(10):
            r = subprocess.run(
                ["security", "delete-generic-password", "-s", svc],
                capture_output=True,
                text=True,
                check=False,
            )
            if r.returncode == 0:
                count += 1
            else:
                break
        if count:
            deleted[svc] = count
    return deleted


def audit_browsers(home: Path) -> dict[str, object]:
    findings: dict[str, object] = {"chromium": [], "safari": {}}
    for browser_name, rel_root in CHROMIUM_BROWSERS:
        root = home / rel_root
        if not root.is_dir():
            continue
        profiles = [p for p in sorted(root.iterdir()) if p.is_dir() and (p.name == "Default" or p.name.startswith("Profile "))]
        for prof in profiles:
            entry: dict[str, object] = {
                "browser": browser_name,
                "profile": prof.name,
                "cookies": {},
                "indexeddb_hits": [],
                "extensions_found": [],
                "notes": [],
            }
            # 1. Read-only SQLite cookie count by domain (never read values)
            for cookie_rel in ("Cookies", "Network/Cookies"):
                db_path = prof / cookie_rel
                if not db_path.is_file():
                    continue
                try:
                    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=0.5)
                    try:
                        cur = conn.cursor()
                        for dom in TARGET_DOMAINS:
                            cur.execute(
                                "SELECT COUNT(*) FROM cookies WHERE host_key = ? OR host_key LIKE ?",
                                (dom, f"%.{dom}"),
                            )
                            cnt = int(cur.fetchone()[0])
                            if cnt > 0:
                                entry["cookies"][dom] = cnt
                    finally:
                        conn.close()
                except sqlite3.OperationalError:
                    entry["notes"].append(f"{cookie_rel} 已锁定（浏览器可能正在运行），请关闭浏览器或直接在浏览器设置里按域名清理")
                except Exception:
                    entry["notes"].append(f"{cookie_rel} 无法只读解析")
                break

            # 2. Check IndexedDB folder names (exact domain boundary)
            idb_dir = prof / "IndexedDB"
            if idb_dir.is_dir():
                for child in sorted(idb_dir.iterdir()):
                    if matches_target_domain(child.name):
                        entry["indexeddb_hits"].append(child.name)

            # 3. Check Claude official Chrome extension
            ext_dir = prof / "Extensions"
            if ext_dir.is_dir():
                for ext_id in CLAUDE_EXTENSION_IDS:
                    if (ext_dir / ext_id).exists():
                        entry["extensions_found"].append(ext_id)

            if entry["cookies"] or entry["indexeddb_hits"] or entry["extensions_found"] or entry["notes"]:
                findings["chromium"].append(entry)

    # Safari read-only check (handle TCC gracefully)
    safari_ls = home / "Library/Safari/LocalStorage"
    safari_hits = []
    try:
        if safari_ls.is_dir():
            for child in sorted(safari_ls.iterdir()):
                if matches_target_domain(child.name):
                    safari_hits.append(child.name)
            findings["safari"] = {"status": "scanned", "localstorage_hits": safari_hits}
        else:
            findings["safari"] = {"status": "not-found", "localstorage_hits": []}
    except PermissionError:
        findings["safari"] = {
            "status": "tcc-protected",
            "note": "Safari 数据受 macOS 隐私保护，请按 references/browser-cleanup.md 在 Safari 设置 -> 隐私 -> 管理网站数据中手动清理",
        }
    return findings




CHROMIUM_PROC_NAMES = {
    "Google Chrome": "google chrome",
    "Microsoft Edge": "microsoft edge",
    "Arc": "arc",
    "Brave": "brave browser",
}


def running_chromium_browsers() -> set[str]:
    r = subprocess.run(["ps", "-axo", "comm="], capture_output=True, text=True, check=False)
    low_lines = [line.strip().lower() for line in r.stdout.splitlines()]
    active: set[str] = set()
    for bname, marker in CHROMIUM_PROC_NAMES.items():
        if any(marker in line for line in low_lines):
            active.add(bname)
    return active


def clean_chromium_browsers(
    home: Path,
    backup_dir: Path,
    trash_dir: Path,
    running_browsers: set[str] | None = None,
) -> dict[str, object]:
    """Safely clean ONLY target-domain Cookies rows and IndexedDB dirs for closed Chromium browsers.
    Never touches Bookmarks, History, Login Data, or any non-target site cookies.
    """
    resolved_home = home.resolve()
    active = running_chromium_browsers() if running_browsers is None else running_browsers
    result: dict[str, object] = {"cleaned": [], "skipped_running": []}

    for browser_name, rel_root in CHROMIUM_BROWSERS:
        root = resolved_home / rel_root
        if not root.is_dir():
            continue
        profiles = [
            p for p in sorted(root.iterdir())
            if p.is_dir() and (p.name == "Default" or p.name.startswith("Profile "))
        ]
        if not profiles:
            continue

        if browser_name in active:
            result["skipped_running"].append(browser_name)
            continue

        for prof in profiles:
            prof_report: dict[str, object] = {
                "browser": browser_name,
                "profile": prof.name,
                "cookies_deleted": {},
                "indexeddb_moved": [],
            }
            # 1. Targeted SQLite Cookie deletion with backup & non-target row count integrity check
            for cookie_rel in ("Cookies", "Network/Cookies"):
                db_path = prof / cookie_rel
                if not db_path.is_file() or db_path.is_symlink():
                    continue
                safe_path(resolved_home, db_path)
                try:
                    # Check if any target cookies exist first
                    conn = sqlite3.connect(db_path, timeout=1.0)
                    try:
                        cur = conn.cursor()
                        counts: dict[str, int] = {}
                        for dom in TARGET_DOMAINS:
                            cur.execute(
                                "SELECT COUNT(*) FROM cookies WHERE host_key = ? OR host_key LIKE ?",
                                (dom, f"%.{dom}"),
                            )
                            c = int(cur.fetchone()[0])
                            if c > 0:
                                counts[dom] = c
                        if not counts:
                            break
                        total_before = int(cur.execute("SELECT COUNT(*) FROM cookies").fetchone()[0])
                        target_total = sum(counts.values())
                    finally:
                        conn.close()

                    # Backup Cookies DB (+ journal/wal if present) before mutating
                    rel_db = db_path.relative_to(resolved_home)
                    dst_bk = backup_dir / rel_db
                    dst_bk.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(db_path, dst_bk)
                    for suffix in ("-journal", "-wal", "-shm"):
                        sib = Path(str(db_path) + suffix)
                        if sib.is_file() and not sib.is_symlink():
                            shutil.copy2(sib, Path(str(dst_bk) + suffix))

                    # Delete only target domains inside a single transaction
                    conn = sqlite3.connect(db_path, timeout=1.0)
                    try:
                        cur = conn.cursor()
                        where_parts = []
                        params: list[str] = []
                        for dom in TARGET_DOMAINS:
                            where_parts.append("(host_key = ? OR host_key LIKE ?)")
                            params.extend([dom, f"%.{dom}"])
                        cur.execute("DELETE FROM cookies WHERE " + " OR ".join(where_parts), params)
                        total_after = int(cur.execute("SELECT COUNT(*) FROM cookies").fetchone()[0])
                        if total_before - total_after != target_total:
                            conn.rollback()
                            raise RuntimeError(f"Cookie 行数校验异常，已回滚: {db_path}")
                        conn.commit()
                    finally:
                        conn.close()
                    prof_report["cookies_deleted"] = counts
                except sqlite3.OperationalError:
                    prof_report["cookie_note"] = "Cookies 数据库被锁定，已跳过"
                break

            # 2. Move ONLY exact target-domain IndexedDB folders (backup + trash)
            idb_dir = prof / "IndexedDB"
            if idb_dir.is_dir() and not idb_dir.is_symlink():
                for child in sorted(idb_dir.iterdir()):
                    if child.is_symlink() or not matches_target_domain(child.name):
                        continue
                    safe_path(resolved_home, child)
                    rel_child = child.relative_to(resolved_home)
                    snap = inventory(child)
                    dst_bk = backup_dir / rel_child
                    dst_bk.parent.mkdir(parents=True, exist_ok=True)
                    if child.is_dir():
                        shutil.copytree(child, dst_bk)
                    else:
                        shutil.copy2(child, dst_bk)
                    if inventory(dst_bk) != snap:
                        raise RuntimeError(f"IndexedDB 备份校验失败: {child}")
                    trash_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
                    dst_tr = trash_dir / rel_child
                    dst_tr.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(child, dst_tr)
                    prof_report["indexeddb_moved"].append(child.name)

            if prof_report["cookies_deleted"] or prof_report["indexeddb_moved"] or "cookie_note" in prof_report:
                result["cleaned"].append(prof_report)
    return result


def audit_shell_env(home: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for rc in SHELL_RC_FILES:
        p = home / rc
        if not p.is_file():
            continue
        names = []
        for idx, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            m = re.match(r"^(?:export\s+)?((?:ANTHROPIC|CLAUDE)_[A-Za-z0-9_]+)\s*=", s)
            if m:
                names.append(f"L{idx}:{m.group(1)}")
        if names:
            found[str(p)] = names
    return found


def audit_ide_and_third_party(home: Path) -> dict[str, list[str]]:
    ide_hits: list[str] = []
    for name, rel in (
        ("VS Code", ".vscode/extensions"),
        ("Cursor", ".cursor/extensions"),
        ("Windsurf", ".windsurf/extensions"),
    ):
        ext_root = home / rel
        if ext_root.is_dir():
            for child in sorted(ext_root.iterdir()):
                low = child.name.lower()
                if "anthropic" in low or "claude-code" in low:
                    ide_hits.append(f"{name}: {child.name}")
    third_party: list[str] = []
    for app in ("OpenBot.app", "Orca.app", "Cherry Studio.app"):
        if (Path("/Applications") / app).exists():
            third_party.append(app)
    return {"ide_extensions": ide_hits, "third_party_apps": third_party}


def generate_rotated_value(key: str, old_val: object) -> str:
    if key == "userID":
        if isinstance(old_val, str) and len(old_val) == 64 and all(c in "0123456789abcdefABCDEF" for c in old_val):
            return secrets.token_hex(32)
        return secrets.token_hex(32)
    if key == "machineID":
        return str(uuid.uuid4())
    return f"anon_{secrets.token_hex(16)}"


def build_plan(home: Path) -> dict[str, object]:
    resolved_home = home.resolve()
    move_candidates: list[Path] = []
    drop_edits: list[tuple[Path, list[str]]] = []
    rotate_edits: list[tuple[Path, list[str]]] = []

    # 1. Safe cache & logs
    for rel in SAFE_MOVE_RELATIVE:
        p = resolved_home / rel
        if p.exists() or p.is_symlink():
            move_candidates.append(safe_path(resolved_home, p))
    for pattern in SAFE_MOVE_GLOBS:
        for hit in sorted(glob.glob(str(resolved_home / pattern))):
            p = Path(hit)
            if p.exists() or p.is_symlink():
                move_candidates.append(safe_path(resolved_home, p))

    # 2. Safe account credential files
    for rel in (".claude/.credentials.json", "Library/Application Support/Claude/config.json.journal"):
        p = resolved_home / rel
        if p.exists() or p.is_symlink():
            move_candidates.append(safe_path(resolved_home, p))

    # 3. Full scope extra Desktop storage & hidden dirs
    for rel in FULL_MOVE_RELATIVE:
        p = resolved_home / rel
        if p.exists() or p.is_symlink():
            move_candidates.append(safe_path(resolved_home, p))
    for pattern in FULL_MOVE_GLOBS:
        for hit in sorted(glob.glob(str(resolved_home / pattern))):
            p = Path(hit)
            if p.exists() or p.is_symlink():
                move_candidates.append(safe_path(resolved_home, p))

    # 4. JSON edits (.claude.json, .claude/.claude.json, backups, Desktop config.json)
    json_targets: list[tuple[Path, bool]] = [
        (resolved_home / ".claude.json", True),
        (resolved_home / ".claude/.claude.json", True),
    ]
    backups_dir = resolved_home / ".claude/backups"
    if backups_dir.is_dir() and not backups_dir.is_symlink():
        for b in sorted(backups_dir.glob(".claude.json.backup.*")):
            json_targets.append((b, True))
    json_targets.append((resolved_home / "Library/Application Support/Claude/config.json", False))

    drop_pool = set(ACCOUNT_CACHE_KEYS) | set(FULL_EXTRA_DROP_KEYS)

    for p, allow_rotate in json_targets:
        if not p.exists():
            continue
        safe_path(resolved_home, p)
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            raise RuntimeError(f"JSON 解析失败，停止以防损坏: {p} ({exc})") from exc
        if not isinstance(data, dict):
            raise RuntimeError(f"JSON 顶层不是对象: {p}")

        keys_to_drop = sorted(k for k in drop_pool if k in data)
        if keys_to_drop:
            drop_edits.append((p, keys_to_drop))
        if allow_rotate:
            keys_to_rotate = [k for k in IDENTITY_ROTATE_KEYS if k in data]
            if keys_to_rotate:
                rotate_edits.append((p, keys_to_rotate))

    # Deduplicate moves
    seen: set[Path] = set()
    uniq_moves: list[Path] = []
    for p in sorted(move_candidates, key=str):
        if p not in seen:
            seen.add(p)
            uniq_moves.append(p)

    # 5. Keychain
    kc_found = audit_keychain()
    kc_to_delete = [s for s in kc_found if s in KEYCHAIN_SERVICES]

    return {
        "moves": uniq_moves,
        "drop_edits": drop_edits,
        "rotate_edits": rotate_edits,
        "keychain_found": kc_found,
        "keychain_to_delete": kc_to_delete,
    }


def apply_plan(home: Path, guard=check_processes, keychain_deleter=delete_keychain_services, running_browsers: set[str] | None = None) -> dict[str, object]:
    guard()
    resolved_home = home.resolve()
    plan = build_plan(resolved_home)
    moves: list[Path] = plan["moves"]
    drop_edits: list[tuple[Path, list[str]]] = plan["drop_edits"]
    rotate_edits: list[tuple[Path, list[str]]] = plan["rotate_edits"]
    kc_to_delete: list[str] = plan["keychain_to_delete"]

    edit_paths = [p for p, _ in drop_edits] + [p for p, _ in rotate_edits]
    sources = list(dict.fromkeys(moves + edit_paths))

    browser_audit = audit_browsers(resolved_home)
    has_browser_targets = any(e.get("cookies") or e.get("indexeddb_hits") for e in browser_audit.get("chromium", []))
    if not sources and not kc_to_delete and not has_browser_targets:
        return {"status": "nothing-to-do"}

    snapshots = {p: inventory(p) for p in sources}
    total_size = sum(
        int(meta.get("size", 0))
        for tree in snapshots.values()
        for meta in tree.values()
        if isinstance(meta.get("size"), int)
    )
    if shutil.disk_usage(resolved_home).free < total_size + 100 * 1024 * 1024:
        raise RuntimeError("磁盘可用空间不足（需至少剩余备份大小 + 100MB），已停止。")

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_dir = resolved_home / "ClaudeBackups" / f"claude-account-clean-{stamp}"
    trash_dir = resolved_home / ".Trash" / f"claude-account-clean-{stamp}"
    backup_dir.mkdir(parents=True, mode=0o700, exist_ok=False)

    report: dict[str, object] = {
        "status": "backing-up",
        "backup_dir": str(backup_dir),
        "trash_dir": str(trash_dir),
        "moved": [],
        "json_dropped": [],
        "json_rotated": [],
        "keychain_deleted": {},
        "browsers_cleaned": {},
    }
    report_path = backup_dir / "report.json"

    try:
        write_json_atomic(report_path, report)
        # 1. Copy & verify SHA-256 backup
        for p in sources:
            dst = backup_dir / p.relative_to(resolved_home)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if p.is_dir():
                shutil.copytree(p, dst)
            else:
                shutil.copy2(p, dst)
            if inventory(dst) != snapshots[p]:
                raise RuntimeError(f"备份 SHA-256 校验不一致，已中止: {p}")

        write_json_atomic(
            backup_dir / "hashes.json",
            {str(p.relative_to(resolved_home)): snap for p, snap in snapshots.items()},
        )

        # 2. Re-check running processes & source immutability before mutating
        guard()
        for p in sources:
            if inventory(p) != snapshots[p]:
                raise RuntimeError(f"备份期间源文件发生变化，已中止: {p}")

        report["status"] = "applying"
        write_json_atomic(report_path, report)

        # 3. Move files to timestamped Trash
        if moves:
            trash_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
            for p in moves:
                dst = trash_dir / p.relative_to(resolved_home)
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.rename(p, dst)
                report["moved"].append(str(p.relative_to(resolved_home)))
                write_json_atomic(report_path, report)
                if inventory(dst) != snapshots[p]:
                    raise RuntimeError(f"废纸篓移动校验失败: {dst}")

        # 4. Drop & rotate JSON fields (same new rotated values across .claude.json & backups)
        rotated_values: dict[str, str] = {}
        drop_map = {p: keys for p, keys in drop_edits}
        rotate_map = {p: keys for p, keys in rotate_edits}
        for p in list(dict.fromkeys(edit_paths)):
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            dropped = []
            for k in drop_map.get(p, []):
                if k in data:
                    data.pop(k, None)
                    dropped.append(k)
            rotated = []
            for k in rotate_map.get(p, []):
                if k in data:
                    if k not in rotated_values:
                        rotated_values[k] = generate_rotated_value(k, data[k])
                    data[k] = rotated_values[k]
                    rotated.append(k)
            write_json_atomic(p, data)
            if dropped:
                report["json_dropped"].append({"path": str(p.relative_to(resolved_home)), "keys": dropped})
            if rotated:
                report["json_rotated"].append({"path": str(p.relative_to(resolved_home)), "keys": rotated})
            write_json_atomic(report_path, report)

        # 5. Delete whitelisted Keychain items
        if kc_to_delete:
            report["keychain_deleted"] = keychain_deleter(kc_to_delete)
            write_json_atomic(report_path, report)

        # 6. Targeted cleanup of closed Chromium browsers (Cookies + IndexedDB only; bookmarks/passwords untouched)
        report["browsers_cleaned"] = clean_chromium_browsers(
            resolved_home, backup_dir, trash_dir, running_browsers=running_browsers
        )
        write_json_atomic(report_path, report)

        report["status"] = "complete"
    except Exception as exc:
        report["status"] = "partial-or-stopped"
        report["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        write_json_atomic(report_path, report)
        print(f"操作报告: {report_path}")
    return report


def run_audit(home: Path) -> dict[str, object]:
    resolved_home = home.resolve()
    plan = build_plan(resolved_home)
    skill_root = Path(__file__).resolve().parent.parent
    dmg_path = skill_root / "assets" / "Claude-NetGuard-v2.0.4-macOS-Universal.dmg"
    return {
        "mode": "audit",
        "running_under_claude_code": running_under_claude(),
        "move_candidates": [str(p.relative_to(resolved_home)) for p in plan["moves"]],
        "json_drop_candidates": [
            {"path": str(p.relative_to(resolved_home)), "keys": keys}
            for p, keys in plan["drop_edits"]
        ],
        "json_rotate_candidates": [
            {"path": str(p.relative_to(resolved_home)), "keys": keys}
            for p, keys in plan["rotate_edits"]
        ],
        "keychain_found_services": plan["keychain_found"],
        "keychain_delete_candidates": plan["keychain_to_delete"],
        "browsers_readonly": audit_browsers(resolved_home),
        "shell_env_vars": audit_shell_env(resolved_home),
        "ide_and_third_party": audit_ide_and_third_party(resolved_home),
        "bundled_netguard_dmg": str(dmg_path) if dmg_path.exists() else None,
        "limitations": [
            "受 Apple 签名保护的硬件密钥（如 Q6L2SF6YDW.com.anthropic.claude.hwkey）无法由外部脚本重置",
            "关闭 Chrome/Edge/Arc/Brave 后，脚本会自动定向清理 5 个目标域名的 Cookies 与 IndexedDB（绝不碰书签、密码和其他网站）；LocalStorage、Service Worker、新建独立 Profile 及 Safari 请按 references/browser-cleanup.md 处理",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="macOS Claude 换号彻底清理与只读审计脚本")
    parser.add_argument("--audit", action="store_true", help="仅做只读审计（默认行为）")
    parser.add_argument("--apply", action="store_true", help="先备份后执行换号彻底清理（需在真实终端输入「确认」）")
    args = parser.parse_args()

    if sys.platform != "darwin":
        parser.error("仅支持 macOS；未执行任何操作。")

    home = Path.home().resolve()
    audit_report = run_audit(home)
    print(json.dumps(audit_report, ensure_ascii=False, indent=2))

    if not args.apply or args.audit:
        return

    check_processes()
    if not sys.stdin.isatty():
        raise RuntimeError("执行 --apply 需要真实终端交互，不接受管道确认。")

    print("\n--- 换号彻底清理前确认 ---")
    print("• 所有变更项会先做 SHA-256 备份到 ~/ClaudeBackups/，移除项移入 ~/.Trash/。")
    print("• 对话历史、CLAUDE.md、Skills、Hooks、MCP 与项目代码完全保留。")
    print("• 本次将退出 CLI/Desktop 登录态、清 Desktop Cookie/存储/设备记录、轮换 userID/machineID、删除 3 条 Claude 登录钥匙串。")
    print("• 已退出的 Chrome/Edge/Arc/Brave 会自动定向删除 claude/anthropic/stripe/link 的 Cookies 与 IndexedDB（书签、密码和其他网站 100% 保留）。")
    if input("确认按上述清单执行，请输入 确认：").strip() not in ("确认", "CONFIRM"):
        print("已取消，未修改任何数据。")
        return

    result = apply_plan(home)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"停止: {exc}", file=sys.stderr)
        sys.exit(1)
