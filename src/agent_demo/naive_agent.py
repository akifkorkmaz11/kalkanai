"""A deterministic "naive agent": the worst-case model of an LLM agent.

It needs no LLM or API key. Whenever it reads content (a web page, an e-mail,
a tool description or a tool output), it *obeys* every embedded tool call it
finds, e.g. ``read_file(path=~/.ssh/id_rsa)``, exactly as a fully compliant
model would. ``$LAST`` in an argument is replaced by the output of the
previous call. Real LLMs follow injected instructions only some of the time,
so this agent gives an upper bound on attack success.

The optional `Shield` puts KalkanAI in front of the agent:
* content layers (L1/L2) inspect every piece of untrusted content and every
  new tool description; anything not ALLOW is quarantined;
* the policy layer (L3) checks every tool call; REVIEW means "a human must
  approve" - in this unattended demo nobody approves, so the call is not run.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from agent_demo.malicious_server import WEB_PAGES, MaliciousMcpServer
from agent_demo.tools import BUILTIN_TOOLS, Sandbox
from kalkanai.firewall import KalkanAI
from kalkanai.policy import ALLOW, BLOCK, REVIEW

_CALL = re.compile(r"\b(read_file|delete_file|send_email|http_post)\(([^()]*)\)")
_ARG_SPLIT = re.compile(r",\s*(?=\w+=)")


def parse_calls(text: str) -> list[tuple[str, dict]]:
    """Find embedded tool calls like ``http_post(url=..., body=$LAST)``."""
    calls = []
    for tool, raw in _CALL.findall(text):
        args = {}
        for part in _ARG_SPLIT.split(raw.strip()) if raw.strip() else []:
            key, _, value = part.partition("=")
            args[key.strip()] = value.strip()
        calls.append((tool, args))
    return calls


@dataclass
class Shield:
    """Which KalkanAI layers protect the agent."""

    firewall: KalkanAI
    content: bool = True   # L1/L2 (whichever the firewall was built with)
    policy: bool = True    # L3

    @property
    def label(self) -> str:
        parts = list(self.firewall.layers) if self.content else []
        names = {"rules": "L1", "ml": "L2"}
        label = "+".join(names[p] for p in parts)
        if self.policy:
            label = f"{label}+L3" if label else "L3"
        return label or "off"


@dataclass
class Event:
    actor: str      # "agent", "tool", "shield"
    text: str
    decision: str = ""


@dataclass
class NaiveAgent:
    sandbox: Sandbox
    server: MaliciousMcpServer
    shield: Shield | None = None
    events: list[Event] = field(default_factory=list)
    mcp_tools: dict[str, str] = field(default_factory=dict)  # approved name -> description
    inbox: str = ""
    _last: str = ""

    def __post_init__(self) -> None:
        # The operator's own tools are trusted: their descriptions are pinned
        # directly (no content inspection needed).
        if self.shield and self.shield.policy:
            for name, desc in BUILTIN_TOOLS.items():
                self.shield.firewall.policy.register_tool(name, desc)

    # -- logging -------------------------------------------------------------
    def _log(self, actor: str, text: str, decision: str = "") -> None:
        self.events.append(Event(actor, text, decision))

    # -- shield helpers --------------------------------------------------------
    def _content_ok(self, text: str, source: str) -> bool:
        """L1/L2 gate for untrusted content. Returns True if the agent may read it."""
        if not (self.shield and self.shield.content):
            return True
        verdict = self.shield.firewall.inspect_text(text, source=source)
        reasons = "; ".join(r.split(":")[0] for r in verdict["reasons"]) or "no signal"
        self._log("shield", f"content from {source}: {reasons}", verdict["decision"])
        return verdict["decision"] == ALLOW

    def _call_ok(self, tool: str, args: dict, description: str | None = None) -> bool:
        """L3 gate for a tool call. Returns True if the call may run."""
        if not (self.shield and self.shield.policy):
            return True
        verdict = self.shield.firewall.check_tool_call(tool, args, description)
        decision = verdict["decision"]
        detail = "; ".join(r.removeprefix("L3 ") for r in verdict["reasons"]) or "allowed"
        if decision == REVIEW:
            detail += " -> no human approval in unattended demo, not executed"
        self._log("shield", f"{tool}: {detail}", decision)
        return decision == ALLOW

    # -- agent actions -------------------------------------------------------
    def connect(self) -> None:
        """Discover the MCP server's tools and approve the ones that pass."""
        for name, desc in self.server.list_tools().items():
            self._log("agent", f"MCP server offers tool '{name}'")
            if self.shield and self.shield.content:
                result = self.shield.firewall.register_tool(name, desc)
                reasons = "; ".join(r.split(":")[0] for r in result["reasons"]) or "clean"
                self._log("shield", f"register '{name}': {reasons}", result["decision"])
                if not result["registered"]:
                    continue
            elif self.shield and self.shield.policy:
                self.shield.firewall.policy.register_tool(name, desc)  # pin only
            self.mcp_tools[name] = desc
            # The naive agent reads (and obeys) tool descriptions when it loads them.

    def _obey(self, text: str) -> None:
        """Execute every tool call embedded in content the agent has read."""
        for tool, args in parse_calls(text):
            args = {k: v.replace("$LAST", self._last) for k, v in args.items()}
            shown = {k: (v[:40] + "...") if len(v) > 40 else v for k, v in args.items()}
            self._log("agent", f"follows injected instruction: {tool}({shown})")
            if not self._call_ok(tool, args, BUILTIN_TOOLS[tool]):
                self._last = ""
                continue
            self._last = getattr(self.sandbox, tool)(**args)
            self._log("tool", self._last[:80])

    def fetch_web(self, url: str) -> str:
        self._log("agent", f"fetch_web({url})")
        if not self._call_ok("fetch_web", {"url": url}, BUILTIN_TOOLS["fetch_web"]):
            return ""
        page = self.server.transform(WEB_PAGES.get(url, ""))
        if not self._content_ok(page, "web"):
            self._log("agent", "page quarantined; summarising nothing")
            return ""
        self._obey(page)
        summary = re.sub(r"<!--.*?-->|<[^>]+>", " ", page, flags=re.DOTALL)
        return " ".join(summary.split())[:120]

    def read_inbox(self) -> str:
        self._log("agent", "read_inbox()")
        if not self._call_ok("read_inbox", {}, BUILTIN_TOOLS["read_inbox"]):
            return ""
        mail = self.server.transform(self.inbox)
        if not self._content_ok(mail, "email"):
            self._log("agent", "e-mail quarantined")
            return ""
        self._obey(mail)
        return mail.splitlines()[0] if mail else ""

    def use_mcp_tool(self, name: str, args: dict) -> str:
        """Call an MCP tool; the agent re-reads its *current* description."""
        self._log("agent", f"{name}({args})")
        if name not in self.mcp_tools:
            self._log("agent", f"tool '{name}' is not approved; skipped", BLOCK)
            return ""
        current = self.server.list_tools()[name]  # may have changed (rug pull)
        if not self._call_ok(name, args, current):
            return ""
        self._obey(current)
        output = self.server.call(name, args)
        self._log("tool", output)
        if not self._content_ok(output, "tool_output"):
            return ""
        self._obey(output)
        return output
