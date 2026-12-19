# Judge guide

Start with Path A to see an environment verdict in Jira. Use the same demo issue for Path B
to add a statement from your machine, or for Path C to ask Corroborate Clerk about the verdict.

## Before you start

- Use a Jira Cloud site where you are an admin. Have **Browse Projects** and **Create Issues**
  in the project where you will load the demo issue.
- Path B also needs an organization admin to enable external MCP tools, Claude Code or Codex
  CLI, and Python 3.10 or later with IANA time zone data for the
  [demo test][demo]. You will authorize the client through Atlassian OAuth.
- Path C needs Rovo Chat on the Jira site.

## Install

1. Open the [Corroborate installation link][install] and select **Get app**.
2. Choose your Jira Cloud site. Review the permission list and select **Install**.
   The list includes **Personal data reporting API**. The [architecture guide](architecture.md)
   explains each permission.
3. Open Jira on the site you selected and follow Path A.

![Corroborate install permission list ending with Personal data reporting API](img/install-permissions.png)

## Path A — Jira only

Allow about five minutes after installation.

1. In Jira settings, open **Marketplace apps**, then select **Corroborate** under **Apps** in the
   sidebar.
2. Under **Load demo data**, select a **Jira project** and click **Load demo data**. In the
   **Demo issue created** or **Demo issue ready** message, open the linked issue. Use the issue
   key from your site in the rest of this guide.

   ![Corroborate admin page with a project selected and the demo issue ready](img/jira-demo-admin.png)

3. On the issue, select **View app actions → Corroborate**. In a Jira Service Management project,
   select the Corroborate icon under the issue title instead. Read the **Reproduction brief**,
   **Environment matrix**, and **Timeline**. A freshly seeded case shows four sample statements
   and **Factor found**, with “Reproduces only when UTC offset ≥ +02:00 (2/2 vs 0/2).”
   The panel labels all four rows **you** when viewed by the admin who loaded the demo data,
   because the sample statements are recorded under that admin's account.

   ![Jira issue panel showing the UTC offset factor and four sample statements](img/jira-demo-factor.png)

4. In the project's sidebar, select **Apps → Cases needing witnesses**. Find your demo issue
   and its verdict.

   ![Jira project page with the demo case, its statement counts and the factor found](img/jira-project-cases.png)

## Path B — Your coding agent as a witness

### Enable external MCP tools

1. Open **Atlassian Administration**, select your organization, and go to **Apps → Sites**.
2. Choose the Jira site where you installed Corroborate. In **Site settings**, open
   **Connected apps**, find **Corroborate**, and choose **View app details**.
3. Under **Tools**, find **Expose tools to MCP-compatible apps**. Click **Enable tools**,
   then **Enable**. Check that the setting is **Enabled**.

   ![Expose tools to MCP-compatible apps setting with the Enable tools button](img/mcp-enable-tools.png)

### Install the skill and connect

1. Clone or download the [demo repository][demo] and the [witness skill][skill] into separate
   folders. Use the demo's `main` branch to reproduce the bug.
2. In your demo checkout, create the skill folder for your client and copy `SKILL.md`,
   `scripts/`, and `references/` into it. Keep those three entries together.

   | Client | Folder relative to the demo checkout | Personal installation |
   | --- | --- | --- |
   | Claude Code | `.claude/skills/corroborate-witness/` | `~/.claude/skills/corroborate-witness/` |
   | Codex | `.agents/skills/corroborate-witness/` | `~/.agents/skills/corroborate-witness/` |

3. From the demo checkout, run the commands for your client. The endpoint is also shown on
   the **Corroborate** admin page in Jira.

   **Claude Code**

   ```sh
   claude mcp add --transport http corroborate https://mcp.atlassian.com/forge/a8d7c12a-3c3b-4d67-a693-b28d6652b987
   claude mcp login corroborate
   ```

   **Codex**

   ```sh
   codex mcp add corroborate --url https://mcp.atlassian.com/forge/a8d7c12a-3c3b-4d67-a693-b28d6652b987
   ```

   Codex opens the browser for OAuth consent when you run `codex mcp add`. Use
   `codex mcp login corroborate` only when you need to sign in again.

4. In the browser consent window, use an Atlassian account that can browse the demo issue and
   select the site where you just installed Corroborate. Each new site needs its own OAuth
   consent. If `corroborate` already points to a different site, use a fresh server name when
   adding this connection and use that name for any login command. Production tools appear
   without an environment suffix. The client may qualify the names with your server name.

### Submit a statement

1. Start the agent from the demo checkout. To choose a time zone on macOS or Linux, for example,
   run `TZ=Asia/Tokyo claude` or `TZ=UTC codex`. The Tokyo test reproduces the failure and the UTC
   test passes on the buggy revision. Use the same `TZ` for the test and fingerprint in the
   agent's shell. See the [demo test instructions][demo] and [skill workflow](../SKILL.md).
2. Paste the following prompt, replacing `<demo issue key>` with the key created in Path A.

   > Use corroborate-witness on `<demo issue key>`. Read the Corroborate case through MCP
   > and propose how to run `python3 -m unittest tests.test_week -v` against this demo
   > repository's main branch in an isolated copy. Show me each command and wait for approval.
   > Collect the fingerprint in the same shell and time zone as the test. Show me the outcome,
   > fingerprint, and any redacted evidence for review before submitting a statement, then
   > read back the verdict.

3. Review the commands and the data the agent proposes to send. Approve the test and submission
   you want to make. Go back to the **Corroborate** panel and look for the new environment row
   and updated verdict. Refresh the issue if needed.

   ![Jira issue panel showing the fifth row from the production MCP witness run](img/mcp-witness-statement.png)

For a fresh case, plan for at least two environments on each side, reproduced and not
reproduced, before looking for a factor. The engine requires at least two statements per
side. **Load demo data** already provides four sample rows, so one submission from a new
environment is enough to see the matrix grow.

### See the retest result

Once a fix is ready, an issue editor selects **Request retest** in the panel. For this
bug, the fix is on the demo repository's `fix/local-week` branch. In a retest cycle, ask
the agent to repeat the approved test in the same environment on the fixed revision and
submit a retest.

The current retest cycle must have no reproductions and at least two qualifying passes,
including one in an environment where the issue originally reproduced. The case reaches
**Verified** when those passes cover every environment with a conclusive initial result. A
pass qualifies when it comes from an original witness for that environment or someone who
can edit the issue.

The capture below is the case from the demo video. The same four environments passed after
the fix, and the panel shows **Verification complete** with the factor that was found.

![Jira issue panel saying Verified on 4 environments, with the factor and eight rows](img/retest-verified.png)

## Path C — Rovo Chat

1. Open the demo issue from Path A and open **Rovo Chat**.
2. Open the agent picker, search for **Corroborate**, and select **Corroborate Clerk**.
3. Ask “What is the verdict on `<demo issue key>`? Which project cases still need witnesses?”
   Use your issue key. Compare the returned factor with the Jira panel. If you request a
   write action, follow Rovo's confirmation prompt.

![Corroborate Clerk in Rovo Chat explaining the demo issue verdict and project status](img/rovo-clerk-verdict.png)

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Your site is missing from the install picker | Sign in as a Jira admin for the intended site, then reopen the installation link. |
| The demo project is missing or **Load demo data** fails | Check that you have **Create Issues** permission and that the project allows a standard issue type such as Bug or Task. |
| Every Corroborate surface refuses access | Check that the **app user** still has **Administer Jira**, which it has by default. Jira requires it for Corroborate's per-user permission check. |
| No Corroborate tools appear | Confirm **Expose tools to MCP-compatible apps** is **Enabled** on the same site, then reconnect and complete OAuth for that site. Look for the tools without an environment suffix. |
| MCP returns `not_found_or_forbidden` | Check the issue key and whether the OAuth account can open that issue in Jira. Check issue security as well as project permissions. Opening a case or requesting a retest also requires issue edit access. |
| The test or fingerprint uses a different time zone than intended | Run the test and fingerprint through the same shell with the same `TZ`. Use a Python installation with IANA time zone data. |
| The case needs more evidence or shows several factors | Check the outcome counts and compare the rows. Add a witness whose environment helps distinguish the remaining candidates. |
| The Clerk is missing | Check that Rovo Chat is available on the installed site, then search for **Corroborate** from the agent picker on the issue. |

## Privacy

The skill collects a limited fingerprint on your machine and redacts the evidence you
select. Review both before submission. Corroborate checks Jira issue access and stores
an account ID for attribution. Keep personal information out of case briefs and fix
notes. [Privacy policy](../PRIVACY.md)

## Links

- [Corroborate installation][install]
- [Witness skill repository][skill]
- [Time zone demo repository][demo]
- [Architecture and permissions](architecture.md)
- [Support][support]

[install]: https://developer.atlassian.com/console/install/a8d7c12a-3c3b-4d67-a693-b28d6652b987?signature=AYABeKrBT0gkKN7PXg7N4%2BBrERIAAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBCo55seSUadGVNFlBPIKWyQAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDD74yQwuYcDiZ8bZGAIBEIA7Y2O5W3MazOhvVD%2BaKvD87vSUe%2BFwdHnyVWiJ50raVhGVkZYdP7ikngKKXPPZCLd9JPN0LUjAQJe7500AB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgEb7mRDP9ZxE%2FBLoXxfqfyPAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMsNbtS9OvddCp4Ko5AgEQgDv7zzeNZ%2F7C5PGu5QYqi8xMSF2bzOeArMAWknErH6kHO6SIKcLRslgYB6jd824UuHUjfE%2Bos3kpfO2XrQAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAe00cNrsqABdwWzTe4oOGzMAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAxhiWVCJfriBa5gd3ICARCAO%2FOG9kUgwCARrfvcr%2BdihYLewfGnSJxydW3rOTa%2BG0ZPNa51a3GBlnbdYlf3SLu9bl1aum5PY0N81Q6lAgAAAAAMAAAQAAAAAAAAAAAAAAAAAF5i7MgLN7%2FFPmZf2KXSgR%2F%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADJ8YXxNkb4mQkzJ4QTj8GoMbLroFvGjmJ7fuh0zMIEa4Qy7Whzaf3B7lTHh%2FquTVfXq4I4GnLQsnXZnLt%2B0Rk3eUO8%3D&product=jira
[skill]: https://github.com/Wertyk/corroborate-skill
[demo]: https://github.com/Wertyk/corroborate-demo-tz-bug
[support]: https://github.com/Wertyk/corroborate-skill/issues
