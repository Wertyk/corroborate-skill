# Privacy policy

This policy covers Corroborate, the Atlassian Forge app for Jira, and the `corroborate-witness`
skill in this repository. Corroborate is built by an independent developer. Report questions or
problems through [GitHub issues](https://github.com/Wertyk/corroborate-skill/issues).

## What the Jira app stores

Corroborate stores data only in Atlassian's Forge hosted storage for your Jira site.
Each installation has its own storage. The app sends no data outside Atlassian: it calls only
the Jira site's own API and declares no external domains.

For each reproduction case it stores:

- the Jira issue ID and key, the project key, and the case status and timestamps;
- the reproduction brief, with credentials redacted before storage;
- the names of any required test flags;
- the retest note, with credentials redacted;
- the Atlassian account ID of the person who opened the case.

For each witness statement it stores:

- the outcome: reproduced, not reproduced or inconclusive;
- the environment fingerprint: OS and OS version, CPU architecture, runtime versions, time zone,
  UTC offset, locale and the values of flags the case asked for. Host names, user names and
  credential-like flag values are rejected or dropped;
- the evidence text, redacted for credentials, e-mail addresses, home-directory paths and
  identity labels, and limited to 4 KB;
- the Atlassian account ID of the author, and whether the author could edit the issue at the
  time of a retest.

Corroborate also writes a summary to a Jira issue property: status, statement counts and the
factor found. Jira users who can see the issue can read that property. It contains no account
IDs and no evidence text.

Corroborate does not read or store Atlassian profile data: no names, e-mail addresses or
avatars. The brief and the retest note are free text, so they keep whatever their author writes,
such as a contact address; only credentials are removed from them. Evidence text also has
e-mail addresses removed. The app shows account-related data only as "you" next to the viewer's
own statements.

## Who can see the data

Case data is shown only to people who can browse the Jira issue: in the issue panel, the
project page, the Rovo agent and the MCP tools. Account IDs are never returned. App logs
contain the tool or panel method, the outcome and the duration. They do not contain issue keys,
account IDs or text.

## Closed accounts and removal

Corroborate declares the `report:personal-data` scope to submit a weekly report of stored account
IDs through Atlassian's personal data reporting API. For accounts that Atlassian reports as closed,
it replaces the stored account ID with a pseudonym computed one way from it. The pseudonym keeps
that person's statements grouped, so a retest they gave still counts toward closing the case.
The app never shows account IDs or pseudonyms, and the statements no longer name an account.

Uninstalling Corroborate from a site removes its access to that site, and Forge deletes the
app's storage for that installation under Atlassian's platform policies. A site admin can
also delete the Jira issues that hold demo or test data.

## The witness skill

The skill runs on your own computer inside your coding agent. Its scripts use only the Python
standard library and make no network requests. The agent sends Corroborate only what you
approve:

- the environment fingerprint from `fingerprint.py`;
- test output that you selected and passed through `redact.py`.

## Changes

Changes to this policy are published in this file.
