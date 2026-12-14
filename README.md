# mule-salesforce-auth-check

A free command-line checker that lists every Salesforce login in your Mule 4 apps that will stop working, with file, line, deadline and fix.

By Green Dolphin Software.

The deadlines explained in plain words: [MuleSoft and Salesforce login deadlines](https://greendolphin.ai/blog/mulesoft-salesforce-login-deadlines).

## Run it

Needs Python 3.9+, nothing to install.

```
python -m mule_sf_auth_check <folder-with-your-mule-projects>
python -m mule_sf_auth_check <folder> --json
```

Exit code 1 if anything will break, 0 otherwise. The tool reads `pom.xml` and Mule XML as text. It never prints, stores or sends credential values: a finding holds only file, line, rule and element name.

## What it finds

| Rule | Deadline | Fix |
|---|---|---|
| `SF-UP-RETIRED` OAuth username-password connection | 2027-02-20 | OAuth JWT |
| `SF-UP-REMOVED-V12` same connection with connector 12+ in the pom | connector 12.0.0: app fails to deploy | OAuth JWT before upgrading |
| `SF-BASIC-LOGIN` Basic Authentication (SOAP `login()`) | Summer '27 | OAuth JWT |
| `SF-JWT-NAMED-USER-TOKEN` JWT connection (check, not a break) | setup check | see below |
| `SF-HARDCODED-SECRET` literal credential attribute | hygiene | secure property file |
| OAuth Client Credentials, OAuth SAML, OAuth 2.0 (authorization code) connections | none | no action needed (listed in the summary) |

Limits: it matches the element names `basic-connection`, `oauth-user-pass-connection`, `jwt-connection`, `oauth-client-credentials-connection`, `saml-connection` (or `oauth-saml-connection`) and `config-with-oauth-connection` inside the Salesforce connector namespace. These match the connection names in connector 11.4.0. It cannot see the Salesforce side (which Connected App or External Client App you use) and does not read properties files.

## Sample output

From two invented sample projects (a username-password app on connector 12, and an app using the three no-action connection types):

```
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

2 finding(s), 2 will break, 3 connection(s) need no action. Credential values are never read into this report.
```

## Migration guide: username-password / Basic to JWT

What changes, with sources (read December 13, 2026):

- **Username-password OAuth flow:** "stops working on February 20, 2027, and is already blocked in orgs created from Summer '26" ([Salesforce Trailhead, Winter '27 identity](https://trailhead.salesforce.com/content/learn/modules/salesforce-architect-certification-maintenance-winter-27/discover-whats-new-with-platform-identity-and-access-management-for-winter-27)).
- **Connector 12.0.0 (2026-07-21)** removes OAuth Username Password; apps using it fail to deploy. Same release notes: Salesforce retires `login()` in API 31.0-64.0 in Summer '27, so move Basic Authentication to OAuth JWT ([MuleSoft release notes](https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4)). MuleSoft gives the season, not an exact day; check your own org's release date.
- **Connector 11.3.0 (2025-10-03)** no longer supports Basic Authentication on Salesforce API v65.0 (same notes).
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

`python -m unittest discover -s tests`. Test samples are invented; no real credentials.

License: MIT, Copyright (c) 2026 Green Dolphin Software.

---
**Built by [Green Dolphin Software](https://greendolphin.ai)** - we build integrations and plugins for Salesforce, MuleSoft and the tools around them.
Need a custom plugin or an integration built? [Tell us about your project](https://greendolphin.ai/intake?utm_source=mulesoft&utm_medium=plugin&utm_campaign=mule-salesforce-auth-check)
