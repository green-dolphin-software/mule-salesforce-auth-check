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
| `SF-BASIC-LOGIN` Basic Authentication (SOAP `login()`) | Dec 1 2026 (Use Any API Auth, in force); Dec 15 2026 sandboxes / Jan 31 2027 production (broad IP range needs security token or mTLS; unused login() switched off after 6 months); Summer '27 removed | OAuth JWT with an external client app |
| `SF-JWT-NAMED-USER-TOKEN` JWT connection (check, not a break) | setup check | see below |
| `SF-HARDCODED-SECRET` literal credential attribute | hygiene | secure property file |
| OAuth Client Credentials, OAuth SAML, OAuth 2.0 (authorization code) connections | none | no action needed (listed in the summary) |

Limits: it matches the element names `basic-connection`, `oauth-user-pass-connection`, `jwt-connection`, `oauth-client-credentials-connection`, `saml-connection` (or `oauth-saml-connection`) and `config-with-oauth-connection` inside the Salesforce connector namespace. These match the connection names in connector 11.4.0. It cannot see the Salesforce side (which Connected App or External Client App you use) and does not read properties files.

## Sample output

From three invented sample projects (a username-password app on connector 12, a Basic Authentication app, and an app using the three no-action connection types):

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

4 finding(s), 3 will break, 3 connection(s) need no action. Credential values are never read into this report.
```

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

`python -m unittest discover -s tests`. Test samples are invented; no real credentials.

License: MIT, Copyright (c) 2026 Green Dolphin Software.

Want us to do the check for you at a fixed price? [See the Mule Salesforce login check service](https://greendolphin.ai/services/mulesoft-salesforce-login-check?utm_source=mulesoft&utm_medium=plugin&utm_campaign=mule-salesforce-auth-check)

---
**Built by [Green Dolphin Software](https://greendolphin.ai)** - we build integrations and plugins for Salesforce, MuleSoft and the tools around them.
Need a custom plugin or an integration built? [Tell us about your project](https://greendolphin.ai/intake?utm_source=mulesoft&utm_medium=plugin&utm_campaign=mule-salesforce-auth-check)
