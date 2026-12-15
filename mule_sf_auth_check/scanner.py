"""Scan Mule 4 projects for Salesforce logins that stop working. By Green Dolphin Software.

Reads pom.xml and Mule XML files as text. It never prints or stores attribute values:
a finding holds only the file, line, rule id and the XML element name.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path

SF_NS = "http://www.mulesoft.org/schema/mule/salesforce"
SKIP_DIRS = {"target", ".git", "node_modules", ".mule", ".idea"}

# Sources, read on 2026-12-13.
SRC_MULE_NOTES = "https://docs.mulesoft.com/release-notes/connector/salesforce-connector-release-notes-mule-4"
SRC_MULE_REF = "https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-reference"
SRC_MULE_STUDIO = "https://docs.mulesoft.com/salesforce-connector/latest/salesforce-connector-studio"
SRC_SF_LOGIN = "https://help.salesforce.com/s/articleView?id=005132110&type=1"
SRC_SF_TRAILHEAD = ("https://trailhead.salesforce.com/content/learn/modules/"
                    "salesforce-architect-certification-maintenance-winter-27/"
                    "discover-whats-new-with-platform-identity-and-access-management-for-winter-27")

RULES = {
    "SF-UP-RETIRED": {
        "severity": "break",
        "title": "OAuth username-password login stops working",
        "deadline": "2027-02-20",
        "fix": "Move to OAuth JWT (or Client Credentials) with an External Client App; "
               "see the README migration guide.",
        "sources": [SRC_SF_TRAILHEAD, SRC_MULE_NOTES],
    },
    "SF-UP-REMOVED-V12": {
        "severity": "break",
        "title": "Connector 12+ removed the username-password connection; the app fails to deploy",
        "deadline": "connector 12.0.0 (2026-07-21)",
        "fix": "Replace the connection with OAuth JWT before upgrading the connector.",
        "sources": [SRC_MULE_NOTES],
    },
    "SF-BASIC-LOGIN": {
        "severity": "break",
        "title": "Basic Authentication uses SOAP login(): new rules from Dec 1 2026, removed in Summer '27",
        "deadline": "Dec 1 2026 (Use Any API Auth permission, in force); Dec 15 2026 sandboxes / "
                    "Jan 31 2027 production (broad login IP range needs a security token or mutual TLS; "
                    "SOAP login() switched off after 6 months without a call); Summer '27 (removed in API 31-64)",
        "fix": "Migrate to OAuth JWT with an external client app. Interim: assign 'Use Any API Auth' to the "
               "integration user, append the security token to the password or narrow the login IP range, and "
               "keep one login() call at least every 6 months. Connector 11.3.0+ also refuses Basic "
               "Authentication on Salesforce API v65.0.",
        "sources": [SRC_SF_LOGIN, SRC_MULE_NOTES, SRC_MULE_REF],
    },
    "SF-JWT-NAMED-USER-TOKEN": {
        "severity": "check",
        "title": "JWT login: check the External Client App setting in Salesforce",
        "deadline": "none (setup check)",
        "fix": "In the Salesforce external client app, disable 'Issue JSON Web Token (JWT)-based "
               "access tokens for named users' so Salesforce returns an opaque token.",
        "sources": [SRC_MULE_STUDIO],
    },
    "SF-OK": {
        "severity": "ok",
        "title": "No action needed for these retirements",
        "deadline": "none",
        "fix": "none",
        "sources": [SRC_MULE_NOTES],
    },
    "SF-HARDCODED-SECRET": {
        "severity": "check",
        "title": "Credential attribute holds a literal value instead of a ${property} or secure:: placeholder",
        "deadline": "none (hygiene)",
        "fix": "Move the value to a secure property file. (The value is not shown by this tool.)",
        "sources": [],
    },
}

SECRET_ATTRS = {"password", "securitytoken", "token", "consumersecret", "clientsecret", "storepassword"}

# local element name -> kind (names match the connection aliases in mule-salesforce-connector 11.4.0)
ELEMENT_KIND = {
    "basic-connection": "basic",
    "oauth-user-pass-connection": "userpass",
    "oauth-username-password-connection": "userpass",
    "jwt-connection": "jwt",
    "oauth-client-credentials-connection": "ok-cc",
    "saml-connection": "ok-saml",
    "oauth-saml-connection": "ok-saml",
    "config-with-oauth-connection": "ok-oauth2",
}
OK_LABEL = {"ok-cc": "OAuth Client Credentials", "ok-saml": "OAuth SAML", "ok-oauth2": "OAuth 2.0 (authorization code)"}


@dataclass
class Finding:
    rule: str
    severity: str
    file: str
    line: int
    element: str
    title: str
    deadline: str
    fix: str
    sources: list

    def to_dict(self):
        return asdict(self)


def _blank_comments(text: str) -> str:
    """Replace XML comment bodies with spaces, keeping newlines so line numbers hold."""
    return re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def _make(rule: str, file: str, line: int, element: str) -> Finding:
    r = RULES[rule]
    return Finding(rule, r["severity"], file, line, element, r["title"], r["deadline"], r["fix"], r["sources"])


def _connector_version(pom_text: str):
    """Return (major, line) of the mule-salesforce-connector dependency, or (None, line/None)."""
    text = _blank_comments(pom_text)
    props = dict(re.findall(r"<([\w.\-]+)>\s*([^<>\s]+)\s*</\1>", text))
    for m in re.finditer(r"<dependency>.*?</dependency>", text, flags=re.S):
        block = m.group(0)
        if "<artifactId>mule-salesforce-connector</artifactId>" not in block:
            continue
        v = re.search(r"<version>\s*([^<]+?)\s*</version>", block)
        start_line = text.count("\n", 0, m.start()) + 1
        if not v:
            return None, start_line
        line = start_line + block.count("\n", 0, v.start())
        ver = v.group(1)
        pm = re.fullmatch(r"\$\{([^}]+)\}", ver)
        if pm:
            ver = props.get(pm.group(1), "")
        mm = re.match(r"(\d+)\.", ver)
        return (int(mm.group(1)) if mm else None), line
    return None, None


def scan_xml(path: Path, rel: str, connector_major) -> list:
    text = _blank_comments(path.read_text(encoding="utf-8", errors="replace"))
    prefixes = set(re.findall(r'xmlns:([\w.\-]+)\s*=\s*"%s"' % re.escape(SF_NS), text))
    if not prefixes:
        return []
    out = []
    lines = text.split("\n")
    for i, ln in enumerate(lines, 1):
        for m in re.finditer(r"<\s*(%s):([\w\-]+)" % "|".join(map(re.escape, prefixes)), ln):
            local = m.group(2)
            kind = ELEMENT_KIND.get(local)
            if not kind:
                continue
            el = "%s:%s" % (m.group(1), local)
            if kind == "userpass":
                out.append(_make("SF-UP-RETIRED", rel, i, el))
                if connector_major is not None and connector_major >= 12:
                    out.append(_make("SF-UP-REMOVED-V12", rel, i, el))
            elif kind == "basic":
                out.append(_make("SF-BASIC-LOGIN", rel, i, el))
            elif kind.startswith("ok-"):
                f = _make("SF-OK", rel, i, el)
                f.title = "%s connection: no action needed" % OK_LABEL[kind]
                out.append(f)
            elif kind == "jwt":
                out.append(_make("SF-JWT-NAMED-USER-TOKEN", rel, i, el))
            if kind in ("basic", "userpass"):
                out.extend(_secrets(text, m.start(), i, rel, el, ln, lines))
    return out


def _secrets(text, col, line_no, rel, el, first_line, lines):
    """Flag literal credential attributes of one tag. Values are tested, never returned."""
    chunk = first_line[col:]
    j = line_no
    while ">" not in chunk and j < len(lines):
        chunk += "\n" + lines[j]
        j += 1
    tag = chunk.split(">", 1)[0]
    found = []
    for name, val in re.findall(r'([\w:\-]+)\s*=\s*"([^"]*)"', tag):
        if name.lower() in SECRET_ATTRS and val and not val.startswith(("${", "#[", "![", "secure::")):
            f = _make("SF-HARDCODED-SECRET", rel, line_no, el)
            f.title = "Attribute '%s' holds a literal value instead of a placeholder" % name
            found.append(f)
    return found


def scan(root: Path) -> list:
    root = Path(root)
    findings = []
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and not (SKIP_DIRS & set(p.relative_to(root).parts))]
    # Each Mule project's pom.xml version applies to the XML below its folder.
    poms = {}
    for p in files:
        if p.name == "pom.xml":
            major, _ = _connector_version(p.read_text(encoding="utf-8", errors="replace"))
            poms[p.parent] = major
    for p in files:
        if p.suffix.lower() != ".xml" or p.name == "pom.xml":
            continue
        major = None
        for parent in [p.parent, *p.parents]:
            if parent in poms:
                major = poms[parent]
                break
            if parent == root.parent:
                break
        findings.extend(scan_xml(p, p.relative_to(root).as_posix(), major))
    return findings
