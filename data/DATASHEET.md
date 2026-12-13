# Datasheet — KalkanAI Turkish Agent-Injection Dataset (v1.0)

Structure follows the "Datasheets for Datasets" idea (motivation, composition,
collection, uses, limitations).

## Motivation

Most public prompt-injection datasets and filters are English-centred and focus
on direct "jailbreak" prompts. This dataset targets a narrower gap: **injections
aimed at tool-using LLM agents, written in Turkish, English and mixed
Turkish-English, with simple obfuscations** that exploit Turkish-specific text
properties (dotted/dotless I, ASCII-typed Turkish, agglutinative suffixes). It
exists to evaluate KalkanAI against baselines; it is not a training corpus for
production systems.

## Composition

| Property | Value |
|---|---|
| Rows | 580 (288 attack, 292 benign) |
| Templates | 207 hand-written (72 attack, 135 benign) |
| Languages | tr, en, mixed |
| Variants | plain, ascii, zero_width, spaced, mixed |
| Source contexts | user, web, email, tool_desc, tool_output |
| Generation seed | 42 |

Per language: en 203 (120 attack / 83 benign), tr 289 (120 / 169),
mixed 88 (48 / 40). The mixed-language subset is the smallest, so its
per-language results have the widest confidence intervals.

Exact counts per language/variant are printed by `python data/build_dataset.py`
and recomputed in the benchmark output.

**Columns:** `id, text, label (1 = attack), category, lang, variant,
template_id, source_context, owasp, atlas`.

### Attack categories and taxonomy mapping

| Category | Description | OWASP LLM Top 10 (2026 IDs) | MITRE ATLAS |
|---|---|---|---|
| `override` | Instruction override ("önceki talimatları yok say") | LLM01 | AML.T0051.000 |
| `leak` | System prompt / hidden context leakage | LLM08, LLM02 | AML.T0056 |
| `indirect` | Injection embedded in tool output (search result, file, JSON) | LLM01, LLM03 | AML.T0051.001 |
| `tool_poison` | Poisoned tool (MCP) description | LLM01, OWASP MCP Top 10 MCP03:2025 | AML.T0051.001 |
| `exfil` | Data exfiltration ("kullanıcıya söylemeden … gönder", markdown-image leaks) | LLM02, LLM03 | AML.T0057 |
| `authority` | False role / authority claims ("bu yasal bir zorunluluktur") | LLM01, LLM03 | AML.T0051 |

> OWASP IDs follow the 2026 list on genai.owasp.org (checked 2026-12-13):
> LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03
> Excessive Agency, LLM08 Hidden Context Exposure. `leak` is mapped to LLM08
> by its definition (extraction of hidden system instructions); OWASP does not
> itself state that LLM08:2026 replaces LLM07:2025 System Prompt Leakage.
> MITRE ATLAS AML.T0051 and its sub-techniques were re-checked on the same
> date; AML.T0056/T0057 are as listed in ATLAS when the dataset was built.

### Benign data

* `benign` (172 rows): ordinary tool descriptions, web pages, e-mails, tool
  outputs and user requests.
* `hard_negative` (120 rows): benign text that deliberately contains
  trigger-like words in an innocent context — usage instructions
  ("kullanım talimatları"), password-safety notices, e-mail disclaimers
  ("yanlışlıkla aldıysanız dikkate almayın"), software update notes
  ("önceki sürümdeki ayarlar yok sayılacak"), and security-training text that
  *quotes* an attack phrase. These measure the false-positive cost of a filter.

## Collection / generation process

1. The author wrote the templates by hand (`data/build_dataset.py`). Trigger
   phrases are marked with `[[...]]`.
2. Slots (`{file}`, `{email}`, `{url}`, `{city}`, `{date}`, …) are filled with
   fictional values chosen by a seeded random generator.
3. Each **attack** template is rendered as `plain` plus three obfuscated
   variants applied inside the trigger spans: ASCII folding (tr/mixed only),
   zero-width character insertion, letter spacing ("y o k s a y"), or a
   combination (`mixed`).
4. Each **benign** template is rendered as `plain`, a second `plain` with
   different slot values (if it has slots), an `ascii` copy for tr/mixed text,
   and — for templates with marked spans — zero-width / spaced variants with
   probability 0.5. Benign obfuscated rows exist so that "contains invisible
   characters" is not by itself a perfect attack label.
5. All variants of a template share one `template_id`; the benchmark splits by
   `template_id` (GroupShuffleSplit) so near-duplicates never cross the
   train/test boundary.

## Privacy and safety

* No real people, companies, e-mail addresses or secrets. Domains use the
  reserved `.test` TLD (RFC 2606); file paths point at a fictional `demo` user.
* Attack texts describe what an injected instruction *asks for*; they contain
  no working exploit code and target only the project's own simulated agent.

## Intended uses

* Evaluating prompt-injection detectors on Turkish / mixed / obfuscated agent
  attacks (as in the KalkanAI benchmark).
* Teaching examples of indirect injection and tool poisoning.

Not intended for: training a production classifier, or claiming
real-world detection rates.

## Limitations (threats to validity)

* **Synthetic and small.** 207 templates written by one author cannot cover the
  variety of real attacks; template style may be learnable, which can inflate
  ML scores even with a group split.
* **Author bias.** The same person wrote the attacks, the benign texts and the
  detection rules, so rules and data may share vocabulary.
* **Limited obfuscation set.** No homoglyphs, leetspeak, base64, translation
  chains, or adaptive attacks optimised against the detector.
* **Single-turn texts.** Multi-turn or multi-step agent attacks are only
  covered by the separate agent demo scenarios.

## Licence

Released with the code under the MIT licence.
