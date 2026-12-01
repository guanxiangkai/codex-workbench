"""本机原生请求账户路由就绪检查；不运行网关、不读取认证内容。"""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time

_MAX_FILE_BYTES = 64 * 1024
_MAX_RECEIPTS = 128
_CHATGPT_PARENT = "/Applications/ChatGPT.app/Contents/MacOS/ChatGPT"
_CHATGPT_HELPER_PREFIX = "/Applications/ChatGPT.app/Contents/Frameworks/Codex Framework.framework/Versions/"
_CHATGPT_HELPER_SUFFIX = "/Helpers/Codex (Aperitif).app/Contents/MacOS/Codex (Aperitif)"
_EMBEDDED_CLI = "CodexCLI.app/Contents/MacOS/codex"
_DESKTOP_CLI_BUNDLE = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli")


def _local_path(path: Path, *, directory: bool = False) -> Path:
    if not path.is_absolute():
        raise ValueError("runtime_path_must_be_absolute")
    info = path.lstat()
    valid_kind = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if not valid_kind or info.st_uid != os.getuid():
        raise ValueError("invalid_runtime_path")
    if not directory and info.st_nlink != 1:
        raise ValueError("runtime_file_must_have_one_link")
    resolved = path.resolve(strict=True)
    if any(part in {"Mobile Documents", "CloudStorage", "iCloud"} for part in resolved.parts):
        raise ValueError("runtime_path_must_be_local")
    return resolved


def _open_regular(path: Path) -> int:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1):
        os.close(fd)
        raise ValueError("invalid_runtime_file")
    return fd


def _regular_json(path: Path) -> dict:
    fd = _open_regular(path)
    with os.fdopen(fd, "rb") as stream:
        data = stream.read(_MAX_FILE_BYTES + 1)
    if len(data) > _MAX_FILE_BYTES:
        raise ValueError("runtime_file_too_large")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError("invalid_runtime_json")
    return value


def _ps(pid: int, field: str) -> str:
    # Read only public process metadata; never inspect arguments or environment.
    result = subprocess.run(
        ["ps", "-p", str(pid), "-o", field], check=True,
        capture_output=True, text=True, timeout=1,
        env={**os.environ, "LC_ALL": "C"},
    )
    return result.stdout.strip()


def _chatgpt_process_chain(ppid: int) -> bool:
    """Accept the direct app-server parent and the current Electron helper chain."""
    parent = _ps(ppid, "comm=")
    if parent == _CHATGPT_PARENT:
        return True
    if not (parent.startswith(_CHATGPT_HELPER_PREFIX)
            and parent.endswith(_CHATGPT_HELPER_SUFFIX)):
        return False
    version = parent[len(_CHATGPT_HELPER_PREFIX):-len(_CHATGPT_HELPER_SUFFIX)]
    if not version or "/" in version:
        return False
    grandparent = _ps(ppid, "ppid=")
    return grandparent.isdigit() and _ps(int(grandparent), "comm=") == _CHATGPT_PARENT


def _stat_key(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _bundle_file_digest(path: Path) -> str:
    # App updates may be installed by root; never follow a substituted symlink.
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError("bundle_symlink_not_allowed")
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid not in (0, os.getuid()):
        raise ValueError("invalid_bundle_file")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bundle_fingerprint(bundle: Path) -> dict:
    """Identify the embedded CLI and its companion resources."""
    entries = []
    for relative in ("codex-package.json", _EMBEDDED_CLI,
                     "bin/codex-code-mode-host", "codex-path/rg"):
        path = bundle / relative
        entries.append([relative, _bundle_file_digest(path)])
    package = json.loads((bundle / "codex-package.json").read_text())
    resources = bundle / "codex-resources"
    resources_hash = None
    if resources.is_dir():
        digest = hashlib.sha256()
        for path in sorted(resources.rglob("*")):
            relative, info = path.relative_to(resources), path.lstat()
            if stat.S_ISDIR(info.st_mode):
                digest.update(b"D\0" + str(relative).encode() + b"\0")
            elif stat.S_ISREG(info.st_mode):
                record = {"kind": "file", "path": str(relative), "length": info.st_size,
                          "mode": stat.S_IMODE(info.st_mode) & 0o111,
                          "sha256": _bundle_file_digest(path)}
                digest.update(json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n")
            else:
                raise ValueError("invalid_bundle_resource")
        resources_hash = digest.hexdigest()
    entries.append(["codex-resources", resources_hash])
    return {"version": package["version"], "target": package["target"],
            "sha256": hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()}


@lru_cache(maxsize=8)
def _binary_digest(path: Path, expected_stat: tuple[int, ...]) -> str:
    digest = hashlib.sha256()
    fd = _open_regular(path)
    with os.fdopen(fd, "rb") as stream:
        if _stat_key(os.fstat(stream.fileno())) != expected_stat:
            raise ValueError("runtime_binary_changed")
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        if _stat_key(os.fstat(stream.fileno())) != expected_stat:
            raise ValueError("runtime_binary_changed")
    return digest.hexdigest()


def _receipt_status(root: Path, manifest: dict) -> tuple[bool, str | None]:
    receipts = _local_path(root / "receipts", directory=True)
    paths = []
    # Bound enumeration as well as parsing and process lookups.
    for path in receipts.glob("*.json"):
        paths.append(path)
        if len(paths) > _MAX_RECEIPTS:
            return False, "native_runtime_receipts_invalid"
    now_ms = int(time.time() * 1000)
    for path in paths:
        try:
            receipt = _regular_json(path)
            if (type(receipt.get("schema")) is not int or receipt["schema"] != 1
                    or receipt.get("mode") != "request_account_snapshot"
                    or receipt.get("response_completed") is not True
                    or not isinstance(receipt.get("thread_id"), str)
                    or not receipt["thread_id"]
                    or type(receipt.get("pid")) is not int
                    or type(receipt.get("ppid")) is not int
                    or type(receipt.get("observed_at_ms")) is not int
                    or not isinstance(receipt.get("account_id"), str)
                    or not receipt["account_id"]):
                continue
            pid, ppid, observed = receipt["pid"], receipt["ppid"], receipt["observed_at_ms"]
            if pid <= 0 or ppid <= 0 or observed <= 0 or observed > now_ms:
                continue
            if (path.name != f"{pid}.json"
                    or receipt.get("executable") != manifest["executable"]
                    or receipt.get("database") != manifest["database"]):
                continue
            if (_ps(pid, "comm=") != manifest["executable"]
                    or _ps(pid, "ppid=") != str(ppid)
                    or not _chatgpt_process_chain(ppid)):
                continue
            started_ms = int(datetime.strptime(
                _ps(pid, "lstart="), "%a %b %d %H:%M:%S %Y"
            ).timestamp() * 1000)
            if started_ms > observed:
                continue
            return True, None
        except (OSError, ValueError, TypeError, KeyError, OverflowError,
                subprocess.SubprocessError):
            continue
    return False, "native_runtime_receipt_unready"


def _upgrade_status(root: Path, current: dict | None) -> dict | None:
    """Expose only current-bundle automatic upgrade state to status consumers."""
    try:
        report = _regular_json(root / "upgrade" / "status.json")
        if current is None or report.get("bundle") != current:
            return None
        phase = report.get("phase")
        if phase not in {"building", "validating", "blocked"}:
            return None
        blocked = phase == "blocked"
        result = {"routing_ready": False, "routing_reason":
                  "native_runtime_upgrade_blocked" if blocked else "native_runtime_upgrade_pending",
                  "routing_mode": "native_request_snapshot", "upgrade_phase": phase,
                  "routing_message": "原生运行时自动适配失败，工作台将在冷却后重试" if blocked else "正在适配新版原生运行时，模型请求暂时等待"}
        if phase == "blocked" and isinstance(report.get("retry_after"), (int, float)):
            result["upgrade_retry_after"] = report["retry_after"]
        return result
    except (OSError, ValueError, TypeError, KeyError):
        return None


def _verified_installation(data_dir: Path) -> tuple[Path, Path, Path, dict]:
    data_dir = _local_path(Path(data_dir), directory=True)
    root = _local_path(data_dir / "native-account-runtime", directory=True)
    manifest = _regular_json(root / "installation.json")
    if (type(manifest.get("schema")) is not int or manifest["schema"] != 1
            or not isinstance(manifest.get("database"), str)
            or not isinstance(manifest.get("executable"), str)
            or not isinstance(manifest.get("sha256"), str)):
        raise ValueError("invalid_runtime_manifest")
    db = _local_path(Path(manifest["database"]))
    exe = _local_path(Path(manifest["executable"]))
    _local_path(exe.parent, directory=True)
    if (manifest["database"] != str(data_dir / "workbench.sqlite3")
            or db != data_dir / "workbench.sqlite3"
            or manifest["executable"] != str(exe)):
        raise ValueError("invalid_runtime_binding")
    if _binary_digest(exe, _stat_key(exe.stat())) != manifest["sha256"]:
        raise ValueError("runtime_binary_digest_mismatch")
    return root, db, exe, manifest


def launch_verified_runtime(data_dir: Path, args: list[str]) -> None:
    """入口由桌面启动。桌面升级或运行时损坏时，停止启动而不改用内置 CLI。"""
    root, db, exe, manifest = _verified_installation(data_dir)
    if not exe.is_relative_to(root) or not os.access(exe, os.X_OK):
        raise ValueError("invalid_runtime_executable")
    if manifest.get("bundle") != _bundle_fingerprint(_DESKTOP_CLI_BUNDLE):
        raise ValueError("native_runtime_bundle_mismatch")
    env = os.environ.copy()
    if env.get("CODEX_WORKBENCH_EXPLICIT_ACCOUNT") == "1":
        # Account-specific callers have already selected the official account home.
        env.pop("CODEX_WORKBENCH_ACCOUNT_DB", None)
        env.pop("CODEX_WORKBENCH_RUNTIME_RECEIPTS", None)
    else:
        receipts = _local_path(root / "receipts", directory=True)
        if stat.S_IMODE(receipts.stat().st_mode) != 0o700:
            raise ValueError("invalid_runtime_receipt_directory")
        env["CODEX_WORKBENCH_ACCOUNT_DB"] = str(db)
        env["CODEX_WORKBENCH_RUNTIME_RECEIPTS"] = str(receipts)
    os.execve(exe, [str(exe), *args], env)


def default_routing_status(data_dir: Path, config_path: Path | None = None) -> dict:
    """核对已加载的桌面适配器；偏好写入成功不等于接入已生效。"""
    result = {"routing_ready": False, "routing_reason": "native_runtime_unavailable",
              "routing_mode": "native_request_snapshot"}
    try:
        root, db, _, manifest = _verified_installation(data_dir)
        updater_config = manifest.get("updater_config")
        bundle = _DESKTOP_CLI_BUNDLE
        if isinstance(updater_config, str):
            config_path = Path(updater_config)
            if (config_path.name != "config.json" or config_path.parent.parent != root / "launchers"
                    or len(config_path.parent.name) != 64
                    or any(c not in "0123456789abcdef" for c in config_path.parent.name)
                    or _local_path(config_path) != config_path):
                return result
            config = _regular_json(config_path)
            if config.get("runtime") != str(root) or config.get("database") != str(db):
                return result
            bundle = Path(config["bundle"])
        if not isinstance(manifest.get("bundle"), dict):
            return {**result, "routing_reason": "native_runtime_bundle_mismatch"}
        current = _bundle_fingerprint(bundle)
        upgrade = _upgrade_status(root, current)
        if upgrade is not None:
            return upgrade
        if manifest["bundle"] != current:
            return {**result, "routing_reason": "native_runtime_bundle_mismatch"}
        ready, reason = _receipt_status(root, manifest)
        return {**result, "routing_ready": ready, "routing_reason": reason}
    except (OSError, ValueError, TypeError, KeyError):
        return result


if __name__ == "__main__":
    import sys

    try:
        if len(sys.argv) < 2:
            raise ValueError("missing_runtime_directory")
        launch_verified_runtime(Path(sys.argv[1]), sys.argv[2:])
    except (OSError, ValueError, TypeError, KeyError):
        print("Codex 工作台运行时尚未通过当前桌面版本的校验。模型请求已暂停。",
              file=sys.stderr)
        sys.exit(os.EX_CONFIG)
