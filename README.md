# Green Dolphin Login Check

<img src="assets/icon.svg" alt="" width="96">

A free command-line checker that lists every Salesforce login in your Mule 4 apps that will stop working, with file, line, deadline and fix.

Compatible with MuleSoft.

by Green Dolphin Software

Page: [greendolphin.ai/plugins/mule-login-check](https://greendolphin.ai/plugins/mule-login-check)

This tool is independent of MuleSoft and Salesforce and is not endorsed by either. MuleSoft is a trademark of Salesforce, Inc.

Version 1.0.2.

The deadlines explained in plain words: [MuleSoft and Salesforce login deadlines](https://greendolphin.ai/blog/mulesoft-salesforce-login-deadlines).

## What it does

- **What:** scans a folder of Mule 4 projects for Salesforce connector connections that stop working (username-password OAuth, Basic Authentication) and for setup checks (JWT, literal credentials).
- **Who it is for:** teams that run Mule 4 apps with the Salesforce connector and need to know what to migrate before the Salesforce and MuleSoft deadlines.
- **What it needs:** Python 3.9+ and a folder holding your Mule projects. No network, no Salesforce or Anypoint login, no credentials.
- **What it does NOT do:** it does not change your files, does not see the Salesforce side (which Connected App or External Client App you use), does not read properties files, and does not check connectors other than the Salesforce connector.

## Install

Get the files, then run them with Python. There is nothing to install with pip.

- Clone: `git clone https://github.com/green-dolphin-software/mule-salesforce-auth-check`
- Or open the [repository](https://github.com/green-dolphin-software/mule-salesforce-auth-check) and choose Code, then Download ZIP, or download the source of [release v1.0.2](https://github.com/green-dolphin-software/mule-salesforce-auth-check/releases/tag/v1.0.2) and unzip it.
- Python 3.9 or newer.

## Run it

Needs Python 3.9+ and the folder you got in the Install step.

```
python -m mule_sf_auth_check <folder-with-your-mule-projects>
python -m mule_sf_auth_check <folder> --json
```

Run it from the repository folder (the one that contains `mule_sf_auth_check`), or with the package on `PYTHONPATH`.

## Setup

There is no connection, account, token or permission to set up. The tool only reads files on disk.

| Option | Type | Required | Meaning |
|---|---|---|---|
| `folder` | path | yes | Folder holding one or more Mule 4 projects. Searched recursively. |
| `--json` | flag | no (default: text) | Print findings as a JSON list instead of text. |

What it reads: `pom.xml` (to find the `mule-salesforce-connector` version, including a `${property}` version) and every other `.xml` file that declares the Salesforce connector namespace (`http://www.mulesoft.org/schema/mule/salesforce`). It skips the folders `target`, `.git`, `node_modules`, `.mule` and `.idea`. XML comments are ignored. A project's `pom.xml` applies to the XML files below its folder.

## Options and output

### Text output (default)

Each finding prints as `[BREAK]` or `[CHECK]` with rule, file:line, element, title, deadline, fix and source links. Connections that need no action are listed under "No action needed", then one summary line. Credential values are never printed.

### `--json`

Prints a JSON list; one object per finding, including those that need no action (severity `ok`). Shortened example (one finding, source list cut):

```json
[
  {
    "rule": "SF-UP-RETIRED",
    "severity": "break",
    "file": "userpass-v12/src/main/mule/sf.xml",
    "line": 4,
    "element": "salesforce:oauth-user-pass-connection",
    "title": "OAuth username-password login stops working",
    "deadline": "2027-02-20",
    "fix": "Move to OAuth JWT (or Client Credentials) with an External Client App; see the README migration guide.",
    "sources": ["https://trailhead.salesforce.com/..."]
  }
]
```

`severity` is `break` (will stop working), `check` (setup check or hygiene) or `ok` (no action needed). `file` is relative to the folder you passed.

### Exit codes

- `0`: no `break` finding.
- `1`: at least one `break` finding (useful in CI).
- `2`: the folder does not exist or is not a folder.

## What it finds

| Rule | Deadline | Fix |
|---|---|---|
| `SF-UP-RETIRED` OAuth username-password connection | 2027-02-20 | OAuth JWT |
| `SF-UP-REMOVED-V12` same connection with connector 12+ in the pom | connector 12.0.0: app fails to deploy | OAuth JWT before upgrading |
| `SF-BASIC-LOGIN` Basic Authentication (SOAP `login()`) | Dec 1 2026 (Use Any API Auth, in force); Dec 15 2026 sandboxes / Jan 31 2027 production (broad IP range needs security token or mTLS; unused login() switched off after 6 months); Summer '27 removed | OAuth JWT with an external client app |
| `SF-JWT-NAMED-USER-TOKEN` JWT connection (check, not a break) | setup check | see below |
| `SF-HARDCODED-SECRET` literal credential attribute | hygiene | secure property file |
| OAuth Client Credentials, OAuth SAML, OAuth 2.0 (authorization code) connections | none | no action needed (listed in the summary) |

Limits: it matches the element names `basic-connection`, `oauth-user-pass-connection` (also `oauth-username-password-connection`), `jwt-connection`, `oauth-client-credentials-connection`, `saml-connection` (or `oauth-saml-connection`) and `config-with-oauth-connection` inside the Salesforce connector namespace. These match the connection names in connector 11.4.0. `SF-UP-REMOVED-V12` needs a `pom.xml` with `mule-salesforce-connector` version 12 or higher. The literal-credential check covers the `basic` and `username-password` connections and the attributes `password`, `securityToken`, `token`, `consumerSecret`, `clientSecret` and `storePassword`; a value starting with `${`, `#[`, `![` or `secure::` counts as a placeholder.

## Example

Command and its real output, run on the four small sample projects in `tests/samples` (a username-password app on connector 12, a Basic Authentication app with a literal password, an app with a JWT connection, and an app using the three no-action connection types). The samples are made up for testing and hold no real credentials:

```
python -m mule_sf_auth_check tests/samples
```

```
[BREAK] SF-BASIC-LOGIN  legacy-basic/src/main/mule/sf.xml:5  <salesforce:basic-connection>
    Basic Authentication uses SOAP login(): new rules from Dec 1 2026, removed in Summer '27
    deadline: Dec 1 2026 (Use Any API Auth permission, in force); Dec 15 2026 sandboxes / Jan 31 2027 production (broad login IP range needs a security token or mutual TLS; SOAP login() switched off after 6 months without a call); Summer '27 (removed in API 31-64)
    fix: Migrate to OAuth JWT with an external client app. Interim: assign 'Use Any API Auth' to the integration user, append the security token to the password or narrow the login IP range, and keep one login() call at least every 6 months. Connector 11.3.0+ also refuses Basic Authentication on Salesforce API v65.0.
    source: https://help.salesforce.com/s/articleView?id=005132110&type=1
    source: https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4
    source: https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-reference
[CHECK] SF-HARDCODED-SECRET  legacy-basic/src/main/mule/sf.xml:5  <salesforce:basic-connection>
    Attribute 'password' holds a literal value instead of a placeholder
    deadline: none (hygiene)
    fix: Move the value to a secure property file. (The value is not shown by this tool.)
[CHECK] SF-JWT-NAMED-USER-TOKEN  ok-jwt/src/main/mule/sf.xml:4  <salesforce:jwt-connection>
    JWT login: check the External Client App setting in Salesforce
    deadline: none (setup check)
    fix: In the Salesforce external client app, disable 'Issue JSON Web Token (JWT)-based access tokens for named users' so Salesforce returns an opaque token.
    source: https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-studio
[BREAK] SF-UP-RETIRED  userpass-v12/src/main/mule/sf.xml:4  <salesforce:oauth-user-pass-connection>
    OAuth username-password login stops working
    deadline: 2027-02-20
    fix: Move to OAuth JWT (or Client Credentials) with an External Client App; see the README migration guide.
    source: https://trailhead.salesforce.com/content/learn/modules/salesforce-architect-certification-maintenance-winter-27/discover-whats-new-with-platform-identity-and-access-management-for-winter-27
    source: https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4
[BREAK] SF-UP-REMOVED-V12  userpass-v12/src/main/mule/sf.xml:4  <salesforce:oauth-user-pass-connection>
    Connector 12+ removed the username-password connection; the app fails to deploy
    deadline: connector 12.0.0 (2026-07-21)
    fix: Replace the connection with OAuth JWT before upgrading the connector.
    source: https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4
No action needed:
  ok-other/src/main/mule/sf.xml:4  <salesforce:oauth-client-credentials-connection>  OAuth Client Credentials connection
  ok-other/src/main/mule/sf.xml:7  <salesforce:saml-connection>  OAuth SAML connection
  ok-other/src/main/mule/sf.xml:10  <salesforce:config-with-oauth-connection>  OAuth 2.0 (authorization code) connection

5 finding(s), 3 will break, 3 connection(s) need no action. Credential values are never read into this report.
```

The exit code of this run is 1.

## Errors and fixes

| Symptom | Cause | What to do |
|---|---|---|
| Exit code 2, `not a folder: <path>` | The folder argument does not exist or is a file | Pass the folder that holds your Mule projects |
| Exit code 1 | At least one `break` finding | Fix the listed connections (see the migration guide below) and run again |
| No findings for a project you expect to have some | The XML does not declare the Salesforce namespace, the connection element is not one of the names listed above, the config is in a skipped folder, or the settings live in a properties file | Check the element names and folders; the tool cannot see properties files |
| `python: No module named mule_sf_auth_check` | Run from the wrong folder | Run from the repository folder, or add it to `PYTHONPATH` |

## Limits and privacy

- No time limit, page size, retry, rate limit or size limit is set in the code. It reads files line by line as text, so very large trees take longer.
- Reads `pom.xml` and Mule XML as text only. Nothing is sent over the network, nothing is stored, and there is no telemetry.
- A finding holds only the file, line, rule and element name. Credential values are tested but never returned, printed or stored.
- The deadlines and links in findings come from the sources listed in each finding (read December 13, 2026); check them if you read this later.

## Migration guide: username-password / Basic to JWT

What changes, with sources (read December 13, 2026):

- **Username-password OAuth flow:** "stops working on February 20, 2027, and is already blocked in orgs created from Summer '26" ([Salesforce Trailhead, Winter '27 identity](https://trailhead.salesforce.com/content/learn/modules/salesforce-architect-certification-maintenance-winter-27/discover-whats-new-with-platform-identity-and-access-management-for-winter-27)).
- **Connector 12.0.0 (2026-07-21)** removes OAuth Username Password; apps using it fail to deploy. Same release notes: Salesforce retires `login()` in API 31.0-64.0 in Summer '27 ([MuleSoft release notes](https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4)).
- **SOAP `login()` (Basic Authentication), dates from Salesforce Help article 005132110, updated November 20, 2026** ([article](https://help.salesforce.com/s/articleView?id=005132110&type=1)): from Dec 1, 2026 `login()` works only for users with the 'Use Any API Auth' permission; from Dec 15, 2026 (sandboxes) / Jan 31, 2027 (production) a login IP range larger than /8 IPv4 or /29 IPv6 needs a security token or mutual TLS, and `login()` is switched off in orgs with no call in the last 6 months; in Summer '27 `login()` is removed in API 31.0-64.0 (already unavailable in 65.0+). Salesforce's preferred fix is an external client app with OAuth.
- **Connector 11.3.0 (2025-10-03)** no longer supports Basic Authentication on Salesforce API v65.0 ([MuleSoft release notes](https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4)).
- **New Connected Apps** are disabled by default in every org; re-enabling needs Salesforce Support (same Trailhead page). The connector docs say to "create an external client app or a connected app" and enable your OAuth flow ([config topics](https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-config-topics)).

Steps:

1. Run the checker on your projects; fix `break` findings first.
2. In Salesforce Setup create an external client app (or reuse a connected app) and enable OAuth JWT. Follow the connector's [config topics](https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-config-topics) for the certificate and the connector fields.
3. For an external client app, turn **off** "Issue JSON Web Token (JWT)-based access tokens for named users" so Salesforce returns an opaque access token ([connector Studio docs](https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-studio)).
4. Replace the connection (shape from the MuleSoft docs):

```xml
<salesforce:sfdc-config name="Salesforce_Config">
  <salesforce:jwt-connection
      consumerKey="${salesforce.consumerKey}"
      keyStore="${salesforce.keystore}"
      storePassword="${salesforce.keystore.password}"
      certificateAlias="${salesforce.certificate.alias}"
      principal="${salesforce.username}"
      tokenEndpoint="https://login.salesforce.com/services/oauth2/token"/>
</salesforce:sfdc-config>
```

5. Re-run the checker, test in a sandbox, then deploy.

## Development

`python -m unittest discover -s tests`. Test samples are invented; no real credentials. `tests/official_dates.json` lists the deadlines from Salesforce Help; a test fails if the shipped rules miss one, and `python release_check.py` must pass before every release.

## Versions and changes

- **1.0.2** Use this version. Display name is now "Green Dolphin Login Check" (the tool's help text says so). The findings, the command `mule-sf-auth-check` and the dates are the same as 1.0.1.
- **1.0.1** v1.0.0 was cut from older code: it names only Summer 2027 for the Basic Authentication finding and misses the Dec 1 2026, Dec 15 2026 and Jan 31 2027 dates and the "No action needed" list.

See the [commit history](https://github.com/green-dolphin-software/mule-salesforce-auth-check/commits/main). Current release: [v1.0.2](https://github.com/green-dolphin-software/mule-salesforce-auth-check/releases/tag/v1.0.2).

## Support

https://greendolphin.ai/contact

License: MIT, Copyright (c) 2026 Green Dolphin Software.

Want us to do the check for you at a fixed price? [See the Mule Salesforce login check service](https://greendolphin.ai/services/mulesoft-salesforce-login-check?utm_source=mulesoft&utm_medium=plugin&utm_campaign=mule-salesforce-auth-check)

---
**Built by [Green Dolphin Software](https://greendolphin.ai)** - we build integrations and plugins for Salesforce, MuleSoft and the tools around them.
Need a custom plugin or an integration built? [Tell us about your project](https://greendolphin.ai/intake?utm_source=mulesoft&utm_medium=plugin&utm_campaign=mule-salesforce-auth-check)
