# Corroborate architecture

![Architecture diagram showing the coding agents and local skill, the Atlassian MCP endpoint,
Jira and Rovo surfaces, and the Forge app with its engine, storage, and privacy report](img/architecture.svg)

The coding agent runs the approved reproduction test on the developer's machine. The
`corroborate-witness` skill collects the fingerprint and redacts selected evidence locally.
The agent submits the reviewed statement over the Atlassian MCP endpoint after OAuth, and the
endpoint carries the app's verdict back to the client. The Jira panel and Corroborate Clerk
give people a way to inspect the case in Jira. [Skill workflow](../SKILL.md)

Inside Forge, the app checks Jira permissions and validates submissions. Its deterministic
engine searches for a single environment condition, then a pair, that separates reproduced
from not reproduced outcomes. Language-model reasoning runs in the client or in Rovo Chat.
The Forge app declares no external egress and was reported eligible for **Runs on Atlassian**.

## Manifest modules

| Module | Key or role |
| --- | --- |
| `jira:issuePanel` | `corroborate-panel` shows the case, environment matrix, verdict, and timeline. |
| `jira:adminPage` | `corroborate-admin` loads demo data and shows the MCP setup steps. |
| `jira:projectPage` | `corroborate-project` provides **Cases needing witnesses**. |
| `rovo:mcp` | `corroborate-mcp` exposes the seven actions below through Atlassian MCP. |
| `rovo:agent` | `corroborate-clerk` is the chat agent. It uses shared actions to read cases and verdicts, open cases, and request retests. |
| `rovo:skill` | `corroborate-triage` guides the Clerk through case and verdict lookups. |
| `action` | Declares the seven tool inputs and maps each action to a Forge function. |
| `function` | Runs the MCP and Rovo action handlers, Jira UI resolvers, and the privacy report. |
| `jira:entityProperty` | `corroborate-issue-property` indexes the Jira issue property for JQL. |
| `scheduledTrigger` | `corroborate-privacy-report` runs the privacy report weekly. |

The manifest also declares `app.rovo` metadata and the Forge custom entities `case` and
`statement`.

| MCP action | Purpose |
| --- | --- |
| `corroborate-list-cases` | Find recent visible Corroborate cases in a Jira project. |
| `corroborate-get-case` | Read a visible case's brief, statements, and analysis. |
| `corroborate-open-case` | Open a reproduction case on an issue the caller can edit. |
| `corroborate-submit-statement` | Record an initial reproduction outcome, fingerprint, and optional evidence. |
| `corroborate-get-verdict` | Read the initial verdict and current retest progress. |
| `corroborate-request-retest` | Start a new retest cycle after a fix on an issue the caller can edit. |
| `corroborate-submit-retest` | Record a retest outcome, fingerprint, and optional evidence. |

## Permissions

| Scope | Why Corroborate needs it |
| --- | --- |
| `read:jira-work` | Read Jira projects and issues for the case surfaces and demo setup. |
| `read:permission:jira` | Check whether the caller can browse or edit an issue. |
| `write:jira-work` | Create the demo issue and write the case summary to its Jira issue property. |
| `storage:app` | Persist cases, statements, and supporting records in Forge app storage. |
| `report:personal-data` | Submit the weekly account ID report to Atlassian's personal data reporting API. |

## Stored data

- **Case**. Jira issue ID and key, project key, status, timestamps, reproduction brief, required
  test flag names, retest cycle and note, and the case opener's Atlassian account ID.
- **Statement**. Round and retest cycle, timestamp, outcome, fingerprint, redacted evidence,
  author account ID, and whether the author could edit the issue at the time of a retest.
  The fingerprint covers OS and version, CPU architecture, runtime versions, time zone,
  UTC offset, locale, and approved case flag values.
- **Jira issue property**. The `corroborate` property carries a summary for people who can see
  the issue. The JQL aliases are `corroborateStatus`, `corroborateReproduced`,
  `corroborateNotReproduced`, `corroborateFactor`, and `corroborateUpdated`. Forge storage is
  the source of truth for the case. The property contains status, counts, factor, and update
  metadata and excludes account IDs and evidence.
- **Privacy reporting**. The app reports stored account IDs to Atlassian weekly and replaces
  closed accounts with one-way pseudonyms, preserving the match between a witness's statements
  and retests.

See the [privacy policy](../PRIVACY.md) for visibility, free-text handling, and removal.

## Limits

| Input or operation | Limit |
| --- | --- |
| Reproduction brief and retest note | 2,000 characters for the brief and 500 for the note. |
| Required flag names | Up to 10 per case. |
| Fingerprint | Up to 4,096 UTF-8 bytes of JSON. |
| Evidence | Up to 32,768 UTF-8 bytes on input and 4,096 bytes after server redaction. |
| Statements | Up to 200 per case and 10 per author in a round and retest cycle. |
| Initial comparison | At least two reproduced and two not reproduced statements. Inconclusive outcomes stay in the matrix. |
| Retest closure | A passing retest counts for a matching environment in the current cycle when submitted by an original witness for that environment or an issue editor. |

For the client-side test limit and payload format, see the [skill instructions](../SKILL.md)
and [statement schema](../references/statement.schema.json).
