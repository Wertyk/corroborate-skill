"""Redact a witness's test evidence with the Corroborate server rules."""

import argparse
import re
import sys
from pathlib import Path

RAW_LIMIT = 32 * 1024
EVIDENCE_LIMIT = 4096
TRUNCATION_MARKER = "\n[truncated]"
CREDENTIAL_MARKER = "[REDACTED:CREDENTIAL]"

# Keep the contextual rules and their order aligned with src/shared/redact.ts.
PRIVATE_KEY = re.compile(
    r"-----BEGIN ([A-Z0-9 ]{0,32}PRIVATE KEY)-----[\s\S]*?(?:-----END \1-----|\Z)"
)
CREDENTIAL_NAME = (
    r"(?=[A-Za-z0-9])(?:[A-Za-z0-9]|[_.-](?=[A-Za-z0-9]))*(?<![A-Za-z0-9])"
    r"(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]key|secret_key|"
    r"client_secret|private_key|auth_token|credentials)"
)
ASSIGNMENT = rf"""(?:--)?{CREDENTIAL_NAME}["']?[ \t]*[=:][ \t]*"""
CLI_ARGUMENT = r"--(?:password|token|api-key|secret)[ \t]+(?![ \t=]|--)"
CREDENTIAL_VALUE = (
    r"""\[REDACTED:[A-Z_]+\]|"(?:\\[^\r\n]|[^"\\\r\n])*(?:"|\\?(?=[\r\n\u2028\u2029]|\Z))|"""
    r"""'(?:\\[^\r\n]|[^'\\\r\n])*(?:'|\\?(?=[\r\n\u2028\u2029]|\Z))|"""
    r"""(?:Bearer[ \t]+)?(?![\[{][ \t]*["'{\[])[^\s,;}\]]+"""
)
CREDENTIAL = re.compile(
    rf"((?<![A-Za-z0-9_.-])(?:{ASSIGNMENT}|{CLI_ARGUMENT}))({CREDENTIAL_VALUE})",
    re.IGNORECASE,
)
YAML_CREDENTIAL = re.compile(
    rf"""([ \t]*(?:-[ \t]+)?)(["']?{CREDENTIAL_NAME}["']?[ \t]*:[ \t]*)"""
    r"[|>](?:[+-][0-9]?|[0-9][+-]?)?(?:[ \t]+#.*)?[ \t]*",
    re.IGNORECASE,
)
IDENTITY = re.compile(
    r"((?<![A-Za-z0-9_./-])(?:host(?:[ \t_]*name)?|computer[ \t_]*name|machine[ \t_]*name|"
    rf"""nodename|user(?:[ \t_]*name)?|login|logname|whoami)["']?[ \t]*[=:][ \t]*)({CREDENTIAL_VALUE})""",
    re.IGNORECASE,
)
REDACTED_VALUE = re.compile(r"\[REDACTED:[A-Z_]+\]")
BASIC_AUTHORIZATION = re.compile(
    r"""(\bAuthorization["']?[ \t]*:[ \t]*["']?Basic[ \t]+)[A-Za-z0-9+/]+={0,2}""",
    re.ASCII | re.IGNORECASE,
)
URL_CREDENTIALS = re.compile(
    r"""(?<![A-Za-z0-9+.-])([A-Za-z][A-Za-z0-9+.-]*://)[^:@/?#\s"'<>]+:[^@/?#\s"'<>]*(@|\Z)"""
)
WINDOWS_HOME = re.compile(
    r"""([a-z]:[\\/]Users[\\/])(?!\[USER\])[^/\\\r\n\t"'<>:;,()[\]{}]+""",
    re.IGNORECASE,
)
UNIX_HOME = re.compile(
    r"""(/(?:Users|home)/)(?!\[USER\])(?:[^/\\\r\n\t"'<>:;,()[\]{}]+(?=[/\\'"])|"""
    r"""[^/\\\s"'<>:;,()[\]{}]+)"""
)
EMAIL = re.compile(
    r"""(?<![A-Za-z0-9.!#$%&'*+/=?^_{|}~\x60-])"""
    r"""[A-Za-z0-9.!#$%&'*+/=?^_{|}~\x60-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"""
)
PROVIDER_TOKENS = (
    (
        re.compile(r"\bBearer[ \t]+[A-Za-z0-9._~+/\-=]+", re.ASCII | re.IGNORECASE),
        "BEARER",
    ),
    (re.compile(r"\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]+", re.ASCII), "GITHUB"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])", re.ASCII), "AWS"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]+", re.ASCII), "SLACK"),
    (re.compile(r"\bsk-ant-[A-Za-z0-9_-]+", re.ASCII), "ANTHROPIC"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]+", re.ASCII), "OPENAI"),
    (re.compile(r"\bAIza[A-Za-z0-9_-]+", re.ASCII), "GOOGLE"),
    (re.compile(r"\bATATT[A-Za-z0-9_+/=-]+", re.ASCII), "ATLASSIAN"),
    (re.compile(r"\bnpm_[A-Za-z0-9]+", re.ASCII), "NPM"),
    (re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]+", re.ASCII), "STRIPE"),
    (
        re.compile(
            r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]*\.eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+"
        ),
        "JWT",
    ),
)


def utf8_prefix(text: str, limit: int) -> str:
    return text[:limit].encode("utf-8")[:limit].decode("utf-8", errors="ignore")


def redact_yaml_credentials(evidence, replacement):
    # Keep line endings, including CRLF, and compare indentation to the key column.
    lines = re.split(r"(\r\n|[\r\n])", evidence)
    if lines[-1] == "":
        lines.pop()
    output = []
    index = 0
    while index < len(lines):
        line = lines[index]
        block = YAML_CREDENTIAL.fullmatch(line)
        if block:
            prefix, key = block.groups()
            while index + 2 < len(lines):
                next_line = lines[index + 2]
                content = next_line.lstrip(" \t")
                if content and len(next_line) - len(content) <= len(prefix):
                    break
                index += 2
            line = replacement(prefix + key + CREDENTIAL_MARKER)
        output.extend((line, lines[index + 1] if index + 1 < len(lines) else ""))
        index += 2
    return "".join(output)


def redact_evidence(
    text: str, *, credentials_only: bool = False
) -> tuple[str, int, bool]:
    evidence = utf8_prefix(text, RAW_LIMIT)
    raw_truncated = evidence != text
    redactions = 0

    def replacement(value):
        nonlocal redactions
        redactions += 1
        return value

    def redact_value(match, marker):
        label, value = match.groups()
        return (
            match[0] if REDACTED_VALUE.fullmatch(value) else replacement(label + marker)
        )

    def redact_url(match):
        scheme, terminator = match.groups()
        if not terminator and not raw_truncated:
            return match[0]
        return replacement(scheme + "[REDACTED]" + terminator)

    evidence = redact_yaml_credentials(evidence, replacement)
    evidence = PRIVATE_KEY.sub(
        lambda _: replacement("[REDACTED:PRIVATE_KEY]"), evidence
    )
    evidence = BASIC_AUTHORIZATION.sub(
        lambda m: replacement(m[1] + "[REDACTED:BASIC]"), evidence
    )
    evidence = CREDENTIAL.sub(lambda m: redact_value(m, CREDENTIAL_MARKER), evidence)
    if not credentials_only:
        evidence = IDENTITY.sub(
            lambda m: redact_value(m, "[REDACTED:IDENTITY]"), evidence
        )
    evidence = URL_CREDENTIALS.sub(redact_url, evidence)
    if not credentials_only:
        for pattern in (WINDOWS_HOME, UNIX_HOME):
            evidence = pattern.sub(lambda m: replacement(m[1] + "[USER]"), evidence)
    for pattern, kind in PROVIDER_TOKENS:
        marker = f"[REDACTED:{kind}]"
        evidence = pattern.sub(lambda _, marker=marker: replacement(marker), evidence)
    if not credentials_only:
        evidence = EMAIL.sub(lambda _: replacement("[EMAIL]"), evidence)

    truncated = raw_truncated or len(evidence.encode("utf-8")) > EVIDENCE_LIMIT
    if truncated:
        evidence = (
            utf8_prefix(evidence, EVIDENCE_LIMIT - len(TRUNCATION_MARKER))
            + TRUNCATION_MARKER
        )
    return evidence, redactions, truncated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "file", nargs="?", type=Path, help="read from this file; defaults to stdin"
    )
    args = parser.parse_args()
    try:
        if args.file is None:
            raw = sys.stdin.buffer.read(RAW_LIMIT + 1)
        else:
            with args.file.open("rb") as file:
                raw = file.read(RAW_LIMIT + 1)
    except OSError:
        parser.exit(1, "Could not read the evidence.\n")
    evidence, redactions, _ = redact_evidence(raw.decode("utf-8", errors="replace"))
    sys.stdout.buffer.write(evidence.encode("utf-8"))
    print(f"Redactions: {redactions}", file=sys.stderr)


if __name__ == "__main__":
    main()
