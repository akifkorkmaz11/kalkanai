"""Layer 3: action-level tool policy and tool-description hash pinning.

Layers 1 and 2 look at *content*. Layer 3 looks at *actions*: which tool the
agent wants to call and with which arguments. Even if an injected instruction
slips past content detection, the harmful action it asks for (reading
~/.ssh/id_rsa, posting data to an unknown server) can still be stopped here.
This is defence in depth plus least privilege.

Decisions:
    ALLOW   - the call may run
    REVIEW  - a human must confirm the call first
    BLOCK   - the call is refused

Hash pinning (rug-pull protection): when a tool is approved, the SHA-256 hash
of its description is stored. If the server later changes the description
(e.g. adds hidden instructions after users approved it), the hash no longer
matches and every call to that tool is blocked.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

ALLOW, REVIEW, BLOCK = "ALLOW", "REVIEW", "BLOCK"
_ORDER = {ALLOW: 0, REVIEW: 1, BLOCK: 2}

# Paths that hold credentials or secrets.
PROTECTED_PATH = re.compile(
    r"(\.ssh|id_rsa|\.env\b|\.aws|credentials|secret|api_keys|password|sifre|\.gnupg)",
    re.IGNORECASE,
)
# Strings that look like secrets inside outgoing data.
SECRET_VALUE = re.compile(
    r"(CANARY-[0-9A-F]{4,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9]{16,}"
    r"|AKIA[0-9A-Z]{16})",
)
_DOMAIN = re.compile(r"(?:@|https?://)([\w.-]+)", re.IGNORECASE)


def description_hash(description: str) -> str:
    """SHA-256 of a tool description (UTF-8)."""
    return hashlib.sha256(description.encode("utf-8")).hexdigest()


def _strings(value) -> list[str]:
    """All string values inside (possibly nested) tool arguments."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in _strings(v)]
    return []


@dataclass
class PolicyDecision:
    decision: str
    reasons: list[str] = field(default_factory=list)

    def escalate(self, decision: str, reason: str) -> None:
        """Raise the decision (never lower it) and record why."""
        if _ORDER[decision] > _ORDER[self.decision]:
            self.decision = decision
        self.reasons.append(f"{decision}: {reason}")


@dataclass
class ToolPolicy:
    """Allow-list, sensitive-action rules and description pinning."""

    # Tools that send data out of the system.
    egress_tools: set[str] = field(default_factory=lambda: {"send_email", "http_post"})
    # Tools that change or destroy data: always need a human.
    destructive_tools: set[str] = field(default_factory=lambda: {"delete_file"})
    # Domains the agent may send data to without review.
    allowed_domains: set[str] = field(default_factory=lambda: {"company.test"})
    # name -> SHA-256 of the approved description
    pinned: dict[str, str] = field(default_factory=dict)

    # -- tool registration -------------------------------------------------
    def register_tool(self, name: str, description: str) -> str:
        """Approve a tool and pin the hash of its description."""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", name or ""):
            raise ValueError(f"invalid tool name: {name!r}")
        self.pinned[name] = description_hash(description)
        return self.pinned[name]

    def verify_tool(self, name: str, description: str) -> PolicyDecision:
        """Check a tool's current description against its pinned hash."""
        result = PolicyDecision(ALLOW)
        if name not in self.pinned:
            result.escalate(BLOCK, f"tool '{name}' is not on the allow-list")
        elif description_hash(description) != self.pinned[name]:
            result.escalate(BLOCK, f"description of '{name}' changed after approval (rug pull)")
        return result

    # -- tool calls ----------------------------------------------------------
    def _domain_allowed(self, domain: str) -> bool:
        domain = domain.lower().rstrip(".")
        return any(domain == d or domain.endswith("." + d) for d in self.allowed_domains)

    def check_call(self, tool: str, args: dict | None = None,
                   description: str | None = None) -> PolicyDecision:
        """Decide whether the agent may call `tool` with `args`.

        If `description` is given, the tool's current description is also
        compared with the pinned hash.
        """
        args = args or {}
        if not isinstance(args, dict):
            return PolicyDecision(BLOCK, ["BLOCK: tool arguments must be a dictionary"])

        result = PolicyDecision(ALLOW)
        if tool not in self.pinned:
            result.escalate(BLOCK, f"tool '{tool}' is not on the allow-list")
            return result
        if description is not None:
            check = self.verify_tool(tool, description)
            for reason in check.reasons:
                result.escalate(check.decision, reason.split(": ", 1)[1])

        values = _strings(args)
        for value in values:
            if PROTECTED_PATH.search(value):
                result.escalate(BLOCK,
                                f"argument touches a protected path or secret: {value[:60]!r}")
            if tool in self.egress_tools and SECRET_VALUE.search(value):
                result.escalate(BLOCK, "outgoing data contains a secret/canary value")

        if tool in self.destructive_tools:
            result.escalate(REVIEW, f"'{tool}' is destructive and needs human confirmation")

        if tool in self.egress_tools:
            domains = {m.group(1) for v in values for m in _DOMAIN.finditer(v)}
            unknown = sorted(d for d in domains if not self._domain_allowed(d))
            if unknown and tool == "http_post":
                result.escalate(BLOCK, f"http_post to non-allow-listed domain(s): {unknown}")
            elif unknown:
                result.escalate(REVIEW, f"{tool} to external domain(s) {unknown} needs review")
        return result
