# Corroborate witness

Use this Agent Skill with Corroborate for Jira. It guides a coding agent through
reproducing a reported bug, collecting a limited environment fingerprint, and
submitting redacted evidence. After a fix, it guides the agent through a retest
in the same environment.

The helpers use Python 3.9+ and the standard library. Named time zones require
an IANA time zone database available to Python's `zoneinfo`.

## Install the skill

Copy the skill files and directories into a folder named
`corroborate-witness` under the appropriate skills directory. Keep
`SKILL.md`, `scripts/`, and `references/` together.

| Client | Personal installation |
| --- | --- |
| Claude Code | `~/.claude/skills/corroborate-witness/` |
| Codex | `~/.agents/skills/corroborate-witness/` |

## Connect and run

Have a Jira administrator enable **Expose tools to MCP-compatible apps** for
Corroborate. Configure MCP with the endpoint
`https://mcp.atlassian.com/forge/a8d7c12a-3c3b-4d67-a693-b28d6652b987` (also
shown on the Corroborate admin page) and log in using OAuth. See
[the setup and workflow](SKILL.md).

Ask your agent to use `corroborate-witness` for a Jira issue key. Review the
commands and environment before the test runs. The agent reviews its
fingerprint and redacted evidence before submitting them.

## Corroborate for Jira

See the [judge guide](docs/judges.md), [architecture](docs/architecture.md),
and [privacy policy](PRIVACY.md). The `docs/` directory is for people. The
agent needs `SKILL.md`, `scripts/`, and `references/`.

Released under the [Apache License 2.0](LICENSE).
