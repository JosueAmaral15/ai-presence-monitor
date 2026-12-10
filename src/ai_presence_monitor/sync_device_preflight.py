from __future__ import annotations

import importlib.util
import os
import platform
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping

SUPPORTED_PYTHON_MIN = (3, 10)
SUPPORTED_PYTHON_MAX = (3, 12)
ANDROID_SHARED_PREFIXES = ("/sdcard", "/storage/emulated", "/mnt/sdcard")


@dataclass(frozen=True)
class SyncDevicePreflight:
    platform: str
    architecture: str
    python_version: str
    python_supported: bool
    cryptography_available: bool
    termux_environment: bool
    private_state_path: str
    private_state_path_safe: bool
    one_shot_sync_supported: bool
    desktop_integration_supported: bool
    systemd_available: bool
    blockers: tuple[str, ...]
    limitations: tuple[str, ...]

    def sanitized(self) -> dict[str, object]:
        return asdict(self)


def collect_sync_device_preflight(
    *,
    state_dir: Path | None = None,
    environ: Mapping[str, str] | None = None,
    system: str | None = None,
    machine: str | None = None,
    python_version: tuple[int, int, int] | None = None,
    cryptography_available: bool | None = None,
    systemd_available: bool | None = None,
) -> SyncDevicePreflight:
    env = os.environ if environ is None else environ
    platform_name = platform.system() if system is None else system
    architecture = platform.machine() if machine is None else machine
    version = sys.version_info[:3] if python_version is None else python_version
    crypto = (
        importlib.util.find_spec("cryptography") is not None
        if cryptography_available is None
        else cryptography_available
    )
    termux = _is_termux(env)
    candidate = (state_dir or Path.home() / ".local" / "state" / "ai-presence-monitor").expanduser()
    safe_path = _private_state_path_safe(candidate)
    python_ok = SUPPORTED_PYTHON_MIN <= version[:2] <= SUPPORTED_PYTHON_MAX
    linux = platform_name == "Linux"
    has_systemd = (
        Path("/run/systemd/system").is_dir()
        if systemd_available is None
        else systemd_available
    )

    blockers: list[str] = []
    if not linux:
        blockers.append("linux_required")
    if not python_ok:
        blockers.append("unsupported_python")
    if not crypto:
        blockers.append("cryptography_missing")
    if not safe_path:
        blockers.append("unsafe_state_path")

    limitations: list[str] = []
    if termux:
        limitations.extend(
            (
                "desktop_tray_not_validated",
                "systemd_user_service_not_validated",
                "deb_package_not_validated",
                "codex_gui_not_validated",
            )
        )
    elif linux and not has_systemd:
        limitations.append("systemd_user_service_unavailable")

    one_shot = not blockers
    desktop = one_shot and not termux
    return SyncDevicePreflight(
        platform=platform_name,
        architecture=architecture,
        python_version=".".join(str(part) for part in version),
        python_supported=python_ok,
        cryptography_available=crypto,
        termux_environment=termux,
        private_state_path=str(candidate),
        private_state_path_safe=safe_path,
        one_shot_sync_supported=one_shot,
        desktop_integration_supported=desktop,
        systemd_available=has_systemd,
        blockers=tuple(blockers),
        limitations=tuple(limitations),
    )


def _is_termux(environ: Mapping[str, str]) -> bool:
    prefix = environ.get("PREFIX", "")
    return bool(
        environ.get("TERMUX_VERSION")
        or environ.get("TERMUX_APP_PID")
        or "com.termux" in prefix
    )


def _private_state_path_safe(path: Path) -> bool:
    absolute = path.absolute()
    text = str(absolute)
    if any(text == prefix or text.startswith(prefix + "/") for prefix in ANDROID_SHARED_PREFIXES):
        return False
    return absolute.is_absolute() and ".." not in path.parts
