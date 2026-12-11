"""Print the environment fields accepted by Corroborate. Requires Python 3.9+."""

from __future__ import annotations

import os
import sys

INVALID_TZ_MESSAGE = (
    "TZ is not an IANA time zone; set a valid zone such as Asia/Tokyo or unset TZ, "
    "or report the statement as inconclusive."
)
try:
    import argparse
    import json
    import math
    import platform
    import re
    import subprocess
    from datetime import datetime, timedelta, timezone
    from pathlib import Path
    from runpy import run_path
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except RuntimeError as error:
    # On macOS, Python 3.9 can fail to import time with an invalid explicit TZ.
    if "TZ" not in os.environ or str(error) != "invalid GMT offset":
        raise
    print(INVALID_TZ_MESSAGE, file=sys.stderr)
    raise SystemExit(2) from None

# Load the sibling script by path so the CLI also works under python -I.
redact_evidence = run_path(str(Path(__file__).resolve().with_name("redact.py")))[
    "redact_evidence"
]

IDENTITY_NAMES = {
    "host",
    "hostname",
    "host_name",
    "computer",
    "computername",
    "computer_name",
    "machine",
    "machinename",
    "machine_name",
    "nodename",
    "node_name",
    "user",
    "username",
    "user_name",
    "login",
    "logname",
    "log_name",
    "uid",
    "whoami",
    "home",
    "homedir",
    "home_dir",
    "email",
    "mail",
    "account",
    "account_id",
}
CREDENTIAL_NAME_PARTS = (
    "token",
    "secret",
    "password",
    "passwd",
    "pwd",
    "credential",
    "api_key",
    "apikey",
    "auth",
    "session",
    "cookie",
    "private_key",
)
RUNTIME_COMMANDS = {
    "node": ("node", "--version"),
    "java": ("java", "--version"),
    "go": ("go", "version"),
    "ruby": ("ruby", "--version"),
    "dotnet": ("dotnet", "--version"),
    "rust": ("rustc", "--version"),
    "php": ("php", "--version"),
    "deno": ("deno", "--version"),
    "bun": ("bun", "--version"),
}
OS_NAME = re.compile(r"[a-z0-9_.-]{1,32}")
OS_VERSION = re.compile(r"[0-9A-Za-z._-]{1,32}")
ARCH = re.compile(r"[a-z0-9_]{1,16}")
ZONE_NAME = re.compile(r"[A-Za-z0-9_+/-]{1,64}")
LANG = re.compile(
    r"(?:[A-Za-z]{2,3}(?:_(?:[A-Z]{2}|[0-9]{3}))?|C|POSIX)"
    r"(?:\.[A-Za-z0-9_-]+)?(?:@[A-Za-z0-9_-]+)?"
)
RUNTIME_VERSION = re.compile(r"[0-9A-Za-z.+_-]{1,32}")
VERSION_BANNER = re.compile(
    r"^(?:go version go|[A-Za-z][A-Za-z0-9_-]*(?: version)?[ \t]+)?"
    r'"?v?([0-9][A-Za-z0-9.+_-]{0,31})(?=[\s"]|$)'
)
FLAG_NAME = re.compile(r"[a-z][a-z0-9_]{0,31}")
FLAG_VALUE = re.compile(r"[A-Za-z0-9_.+-]{1,64}")
# The datetime.UTC alias requires Python 3.11.
UTC_ZONE = timezone.utc  # noqa: UP017


def os_version(system: str) -> str:
    if system == "darwin":
        return platform.mac_ver()[0]
    if system == "windows":
        return platform.version()
    if system == "linux":
        try:
            lines = Path("/etc/os-release").read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            lines = []
        for line in lines:
            name, _, value = line.partition("=")
            if name == "VERSION_ID":
                return value.strip().strip("\"'")
    return platform.release()


def load_zone(name: str) -> ZoneInfo | timezone | None:
    if name == "UTC":
        return UTC_ZONE
    if (
        not ZONE_NAME.fullmatch(name)
        or name.startswith(("+", "-", "posix/", "right/"))
        or name in {"localtime", "posixrules", "Factory"}
    ):
        return None
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        return None


class InvalidTimeZone(ValueError):
    """The test's explicit TZ could not be represented in the fingerprint."""


def local_zone() -> tuple[str, ZoneInfo | timezone]:
    explicit_tz = os.environ.get("TZ")
    if explicit_tz is not None:
        name = explicit_tz.removeprefix(":")
        zone = load_zone(name)
        if zone is None:
            raise InvalidTimeZone(INVALID_TZ_MESSAGE)
        return name, zone
    try:
        target = Path("/etc/localtime").readlink().as_posix()
    except OSError:
        return "UTC", UTC_ZONE
    _, separator, name = target.rpartition("zoneinfo/")
    zone = load_zone(name) if separator else None
    return (name, zone) if zone is not None else ("UTC", UTC_ZONE)


def probe_runtime(name: str) -> str | None:
    try:
        result = subprocess.run(
            RUNTIME_COMMANDS[name],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode == 0:
        for banner in (result.stdout, result.stderr):
            match = VERSION_BANNER.match(banner.lstrip())
            if match:
                return match[1]
    return None


def parse_flags(arguments: list[str]) -> dict[str, str | int | float | bool]:
    flags = {}
    for argument in arguments:
        name, separator, value = argument.partition("=")
        normalized = name.lower()
        if (
            normalized in IDENTITY_NAMES
            or normalized.removesuffix("_name") in IDENTITY_NAMES
            or re.search("hostname|username|logname|computername|email", normalized)
            or any(part in normalized for part in CREDENTIAL_NAME_PARTS)
        ):
            continue
        if redact_evidence(value, credentials_only=True)[1]:
            continue
        if (
            not separator
            or not FLAG_NAME.fullmatch(name)
            or not FLAG_VALUE.fullmatch(value)
        ):
            raise ValueError(
                "use --flag name=value with a server-compatible name and value"
            )
        # Preserve identifier strings and numbers that a JSON number cannot carry exactly.
        try:
            decoded = json.loads(value)
        except ValueError:
            decoded = None
        if (
            isinstance(decoded, bool)
            or (isinstance(decoded, int) and abs(decoded) <= 2**53 - 1)
            or (isinstance(decoded, float) and math.isfinite(decoded))
        ):
            flags[name] = decoded
        else:
            flags[name] = value
    if len(flags) > 10:
        raise ValueError("at most 10 distinct case flags are supported")
    return flags


def collect_fingerprint(runtimes: list[str], flags: dict) -> dict:
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = {"aarch64": "arm64", "amd64": "x86_64"}.get(machine, machine)
    if not OS_NAME.fullmatch(system) or not ARCH.fullmatch(arch):
        raise ValueError("could not identify a server-compatible OS and architecture")
    name, zone = local_zone()
    offset = datetime.now(zone).utcoffset() or timedelta()
    result = {
        "os": system,
        "arch": arch,
        "tz": name,
        "utc_offset_minutes": int(offset.total_seconds() / 60),
    }

    version = OS_VERSION.match(os_version(system))
    if version:
        result["os_version"] = version[0]
    lang = os.environ.get("LANG", "")
    if len(lang) <= 32 and LANG.fullmatch(lang):
        result["lang"] = lang

    python_version = platform.python_version()
    versions = (
        {"python": python_version} if RUNTIME_VERSION.fullmatch(python_version) else {}
    )
    for runtime in dict.fromkeys(runtimes):
        version = probe_runtime(runtime)
        if version:
            versions[runtime] = version
    if versions:
        result["runtimes"] = versions
    if flags:
        result["flags"] = flags
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--runtime", action="append", choices=RUNTIME_COMMANDS, default=[]
    )
    parser.add_argument("--flag", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    try:
        data = collect_fingerprint(args.runtime, parse_flags(args.flag))
    except InvalidTimeZone as error:
        parser.exit(2, f"{error}\n")
    except ValueError as error:
        parser.error(str(error))
    output = (
        json.dumps(data, indent=2)
        if args.pretty
        else json.dumps(data, separators=(",", ":"))
    )
    if len(output) + 1 > 4096:
        parser.error("fingerprint exceeds 4096 UTF-8 bytes")
    print(output)


if __name__ == "__main__":
    main()
