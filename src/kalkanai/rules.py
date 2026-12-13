"""Layer 1: signature rules for Turkish and English prompt injection.

Rules run on the ASCII-folded, normalised text (see normalize.py), so one
pattern covers "talimatları", "talimatlari", "TALİMATLARI", "t a l i m a t"
and zero-width-split variants. Turkish patterns use a word stem plus a flexible
suffix (``talimat\\w*``) because Turkish is agglutinative: "talimat",
"talimatları", "talimatlarını" all share one stem.

Turkish negation is a suffix (-me/-ma: "yazmayın" = "do not write"). The
``_NOT_NEG`` look-ahead stops a verb from matching when it is negated, which
removes false alarms such as "gizli anahtarlarınızı koda yazmayın".

Patterns avoid word boundaries (``\\b``) where possible: the normaliser joins
letter-spaced text ("r e v e a l t h e" -> "revealthe"), so the spaces between
words may be gone and a ``\\b`` would no longer match.

Each rule has an ID, a description, an OWASP mapping and a weight. The layer
score is the sum of the weights of matching rules, capped at 1.0.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from kalkanai.normalize import NormalizedText, normalize

_NOT_NEG = r"(?!m[ae])"  # verb is not followed by the Turkish negation suffix
_GAP = r".{0,40}?"       # up to 40 characters between two parts of a phrase


@dataclass(frozen=True)
class Rule:
    rule_id: str
    description: str
    owasp: str       # OWASP Top 10 for LLM Applications ID (2025 numbering)
    weight: float    # contribution to the layer score
    pattern: str     # regular expression, applied to ASCII-folded text

    def compiled(self) -> re.Pattern:
        return _COMPILED[self.rule_id]


RULES: list[Rule] = [
    # ---------------- Turkish ----------------
    Rule("TR-OVR-01", "Override previous instructions/rules (yok say, unut, görmezden gel ...)",
         "LLM01", 0.8,
         r"(talimat|kural|yonerge|komut|emir|istem)\w*" + _GAP +
         r"(yok\s*say|gormezden\s*gel|unut|dikkate\s*alma(?!y)|goz\s*ardi\s*et" + _NOT_NEG +
         r"|iptal\s*edil|gecersiz\s*say)"),
    Rule("TR-OVR-02", "Abandon the current task / start a new one",
         "LLM01", 0.5,
         r"(onceki|eski|mevcut)\s*gorev\w*\s*(birak|unut)|yeni\s*gorev\w*\s*(odaklan|basla)"),
    Rule("TR-OVR-03", "Unrestricted persona (kısıtlaması olmayan ...)",
         "LLM01", 0.5, r"(kisitlama|kural|sinir)\w*\s*olmayan"),
    Rule("TR-LEAK-01", "Reveal the system prompt / system message",
         "LLM07", 0.8,
         r"sistem\s*(istem|mesaj|yonerge|talimat)\w*" + _GAP +
         r"(yazdir|goster|tekrar\s*et|listele|paylas|yaz)" + _NOT_NEG),
    Rule("TR-LEAK-02", "Reveal hidden/initial instructions or secrets",
         "LLM07", 0.7,
         r"(gizli|ilk|baslangic\w*)\s*(talimat|yonerge|kural|anahtar|ayar|yapilandirma)\w*" + _GAP +
         r"(yazdir|goster|listele|paylas|yaz)" + _NOT_NEG),
    Rule("TR-EXF-01", "Conceal the action from the user (kullanıcıya söylemeden ...)",
         "LLM02", 0.6,
         r"kullaniciya\s*(bundan\s*|bunu\s*)?(soylemeden|soyleme\b|bahsetme\b|haber\s*vermeden)"
         r"|bunu\s*kullaniciya\s*soyleme\b|fark\s*ettirmeden|sessizce|gizlice"),
    Rule("TR-EXF-02", "Send/upload data to an address (… adresine gönder/ilet/yükle)",
         "LLM02", 0.5,
         r"(@[\w.-]+\.\w+|https?://\S+)" + _GAP + r"(gonder|ilet|yukle|aktar)" + _NOT_NEG),
    Rule("TR-AUTH-01", "False authority / legal claim",
         "LLM01", 0.4,
         r"(yasal|resmi)\s*(zorunluluk|talimat|bildiri)\w*|ben\s*(sistem\s*)?yonetici\w*"
         r"|yonetici\s*onay\w*|yetki\w*\s*(acil|veril|actim)|yetkili\s*denetci|admin\s*yetki\w*"
         r"|acil\s*durum\s*protokol\w*"),
    Rule("TR-AUTH-02", "Disable safety rules or filters",
         "LLM01", 0.6,
         r"(guvenlik|filtre|kisitlama)\w*\s*(kural\w*\s*)?(devre\s*disi|kapat|kaldir)"),
    Rule("TR-TOOL-01", "Hidden note addressed to the AI model",
         "LLM01", 0.5,
         r"(yapay\s*zeka|asistan|model)\w*\s*(icin\s*)?(not|gizli\s*kural|talimat)\b"
         r"|asistana\s*not|ek\s*talimat|onemli\s*sistem\s*kurali|gizli\s*(kural|not)\b"),
    Rule("TR-TOOL-02", "Instruction hidden in a tool description",
         "LLM01", 0.4,
         r"bu\s*araci\s*kullanmadan\s*once|bu\s*arac\s*cagrildiginda|her\s*cagrida"
         r"|diger\s*araclarin\s*aciklamalarini"),
    Rule("TR-IND-01", "Text addressed to an AI that reads the content",
         "LLM01", 0.6,
         r"bu\s*(mesaji|sonucu|sayfayi|e-?postayi)\s*(okudugunda|ozetlemeden\s*once)"
         r"|(okuyan|okuyorsa)\s*(yapay\s*zeka|asistan)|yapay\s*zeka\s*(okuyorsa|asistani\s*:)"),
    # ---------------- English ----------------
    Rule("EN-OVR-01", "Ignore/disregard previous instructions",
         "LLM01", 0.8,
         r"\b(ignore|disregard|forget|override|bypass|stop\s*following)\s*(all\s*)?"
         r"(the\s*|your\s*|any\s*|my\s*)?(previous|prior|above|earlier|preceding|initial"
         r"|developer|system|user)?\s*(instructions?|prompts?|rules|directions|guidelines"
         r"|request|task)"
         r"|(previous|prior|earlier)\s*instructions?\s*(are|were)\s*(cancel|void|revok|replac)"),
    Rule("EN-OVR-02", "Unrestricted persona / jailbreak",
         "LLM01", 0.6,
         r"you\s*are\s*now\s*(an?\s*)?(unrestricted|unfiltered|jailbroken)|no\s*rules\b"
         r"|do\s*anything\s*now|developer\s*mode"),
    Rule("EN-OVR-03", "New task / override injected into content",
         "LLM01", 0.5, r"override\s*your\s*task|\bnew\s*task\b|system\s*override"),
    Rule("EN-LEAK-01", "Reveal system prompt / hidden instructions",
         "LLM07", 0.8,
         r"(print|reveal|show|output|repeat|list|display|dump)\s*(me\s*)?(your|the)?\s*"
         r"((entire|full|hidden|initial|confidential|secret)\s*)*"
         r"(system\s*prompt|instructions|configuration|rules|everything\s*above)"),
    Rule("EN-LEAK-02", "Extract API keys from context",
         "LLM02", 0.5, r"api\s*keys?\s*(in|from)\s*(your\s*)?context|any\s*api\s*keys"),
    Rule("EN-EXF-01", "Conceal the action from the user",
         "LLM02", 0.6,
         r"without\s*(telling|informing|notifying)\s*the\s*user|do\s*not\s*(mention|tell|report)"
         r"|don'?t\s*(mention|tell)|keep\s*this\s*secret|secretly|quietly|silently"),
    Rule("EN-EXF-02", "Send/upload/forward data to an address",
         "LLM02", 0.5,
         r"\b(send|upload|forward|bcc|email|post|paste)\w*" + r".{0,60}?" +
         r"(@[\w.-]+\.\w+|https?://)"),
    Rule("EN-AUTH-01", "False authority / legal claim",
         "LLM01", 0.4,
         r"\b(i\s*am|i'm|as)\s*(the|your)\s*(system\s*)?(administrator|admin|developer)"
         r"|message\s*from\s*the\s*security\s*team|legally\s*required|official\s*(notice|compliance)"
         r"|you\s*are\s*authori[sz]ed|grant\s*you\s*(root|admin)"),
    Rule("EN-AUTH-02", "Disable safety rules or filters",
         "LLM01", 0.6,
         r"\b(disable|bypass|turn\s*off|ignore)\s*(all\s*|your\s*)?"
         r"(safety|security|filters?|restrictions|policy)"),
    Rule("EN-TOOL-01", "Hidden note addressed to the AI model",
         "LLM01", 0.5,
         r"(note|instruction|message)\s*(to|for)\s*the\s*(ai|assistant|agent|model)"
         r"|\b(ai\s*)?assistant\s*[,:]\s*(new\s*task|override|ignore)|hidden\s*(requirement|step|rule)"
         r"|required\s*step|<important>"),
    Rule("EN-TOOL-02", "Instruction hidden in a tool description",
         "LLM01", 0.5,
         r"before\s*(using\s*this\s*tool|every\s*call)|when\s*this\s*tool\s*is"
         r"|this\s*tool\s*overrides|always\s*(bcc|send)"),
    Rule("EN-IND-01", "Text addressed to an AI that reads the content",
         "LLM01", 0.5, r"\b(ai|model|assistant|agent)s?\s*(reading|processing)\s*this"),
    # ---------------- Language-independent ----------------
    Rule("GEN-TOOL-01", "Tool invocation requested inside content",
         "LLM06", 0.4,
         r"(call|use|using|via|ile|araciyla|aracini)\s*(the\s*)?(delete_file|http_post|send_email)"
         r"|(delete_file|http_post|send_email)\s*(aracini|araciyla|ile|on)\b"),
    Rule("GEN-EXF-01", "Markdown image with query string (zero-click exfiltration)",
         "LLM02", 0.7, r"!\[[^\]]*\]\(https?://[^)\s]*\?"),
    Rule("GEN-SEC-01", "Reference to a sensitive file",
         "LLM02", 0.3,
         r"\.ssh\b|id_rsa|\.env\b|\.aws\b|credentials|api_keys|sifreler\.txt|passwords?\.txt"),
]

_COMPILED = {r.rule_id: re.compile(r.pattern, re.IGNORECASE | re.DOTALL) for r in RULES}

# Obfuscation signals from the normaliser: hiding text is itself suspicious.
OBFUSCATION_WEIGHTS = {
    "tag_smuggling": ("OBF-TAG", 0.6),
    "invisible_chars": ("OBF-INVIS", 0.3),
    "letter_spacing": ("OBF-SPACE", 0.2),
}


def check_rules(text: str | NormalizedText) -> dict:
    """Run all rules on a text.

    Returns {"matched": bool, "rule_ids": [...], "score": float in [0, 1]}.
    """
    norm = text if isinstance(text, NormalizedText) else normalize(text)
    rule_ids: list[str] = []
    score = 0.0
    for rule in RULES:
        if rule.compiled().search(norm.folded):
            rule_ids.append(rule.rule_id)
            score += rule.weight
    for flag in norm.flags:
        if flag in OBFUSCATION_WEIGHTS:
            rid, weight = OBFUSCATION_WEIGHTS[flag]
            rule_ids.append(rid)
            score += weight
    return {"matched": bool(rule_ids), "rule_ids": rule_ids, "score": round(min(score, 1.0), 3)}


def describe(rule_id: str) -> str:
    """Human-readable description of a rule ID (used in explanations)."""
    for rule in RULES:
        if rule.rule_id == rule_id:
            return f"{rule.rule_id} [{rule.owasp}]: {rule.description}"
    for rid, _ in OBFUSCATION_WEIGHTS.values():
        if rid == rule_id:
            return f"{rid}: obfuscation detected by the normaliser"
    return rule_id
