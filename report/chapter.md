<!--
Source of the book chapter. report/build_docx.py (Stage 6) turns this file
into report/KalkanAI_Chapter.docx using the template's own styles.
Tokens in {{double braces}} are filled by build_docx.py:
  {{BYLINE}}, {{AFFILIATIONS}}, {{CORRESPONDING}}  <- AUTHOR CONFIG block
  {{REPO_URL}}, {{ZENODO_DOI}}, {{COMMIT}}        <- filled in Stage 8
Every number below is copied from benchmarks/results/ (see the file named
next to each table). Do not edit numbers by hand: re-run the benchmark.
-->

# Chapter X. KalkanAI: A Turkish-Aware, Layered Prompt-Injection Firewall for Tool-Using LLM Agents

{{BYLINE}}

{{AFFILIATIONS}}

{{CORRESPONDING}}

Repository: {{REPO_URL}} (release v1.0, DOI: {{ZENODO_DOI}})

## Abstract

Large language model (LLM) agents now read web pages, e-mails and tool descriptions and act on them by calling tools. Text arriving through these channels can carry hidden instructions (indirect prompt injection and tool poisoning), and most open defences are tuned for English. Turkish adds an extra attack surface: agglutinative suffixes, the dotted/dotless i case rules, ASCII-folded spelling and Turkish–English code-mixing. This chapter presents KalkanAI, an explainable three-layer firewall for agents: Turkish-aware normalisation with signature rules (Layer 1), a character n-gram TF-IDF and logistic-regression classifier (Layer 2), and an action-level tool policy with SHA-256 pinning of approved tool descriptions (Layer 3). We evaluate it against three baselines on a frozen external validation (the public deepset prompt-injection set and its Turkish translation, never used for training or tuning), on sixteen agent attack episodes, and on a 580-sample synthetic agent-injection dataset over ten grouped runs with McNemar and Wilcoxon tests. Externally, KalkanAI raises recall on the Turkish translation from 0.000 (English-only rules) to 0.174 at zero false positives, and on English rows from 0.131 to 0.375; absolute recall stays low on these jailbreak-style sets. In the agent scenarios, the attack success rate falls from 16/16 to 6/16 with content layers alone and to 0/16 when the action policy is added, while the benign task still completes. Code, synthetic data and results are released under the MIT licence.

Keywords: prompt injection; LLM agents; tool poisoning; Turkish natural language processing; defence in depth; Model Context Protocol

## X.1 Introduction

### X.1.1 Motivation and Problem Statement

LLM applications have moved from answering questions to taking actions. An agent that summarises a web page may also be allowed to read files, send e-mail or call a remote server through the Model Context Protocol (MCP). Every piece of text that reaches the model through these tools is, from the model's point of view, potential instruction. The 2026 edition of the OWASP Top 10 for LLM Applications keeps prompt injection in first place (LLM01:2026) and moves excessive agency up to third place (LLM03:2026) [1]. OWASP has also published a separate Top 10 for Agentic Applications, whose first entry is agent goal hijack [2], and a Top 10 for MCP, in which tool poisoning is MCP03 [3].

The core weakness was demonstrated early: instructions planted in retrieved content can take over LLM-integrated applications without the user typing anything malicious [4]. For MCP, a 2026 threat-modelling study identified 57 threats across five components and rated tool poisoning as the most impactful client-side risk [5]. A Cloud Security Alliance white paper of May 2026 describes the "rug pull" variant, in which a server changes a tool description after the user has approved it [6].

Most open detectors and guardrails are built and evaluated mainly in English. Safety behaviour learned in English does not transfer reliably to other languages: translating unsafe prompts into low-resource languages bypassed GPT-4's safeguards nearly half of the time in one study [7]. For Turkish specifically, a 2026 benchmark of 55 models on 790 Turkish harmful prompts found that safety in Turkish cannot be predicted from general capability or fluency [8], and a multilingual evaluation reported higher compliance with injected requests in non-English languages, including Turkish, than in English [9]. Turkish also has properties that make simple keyword matching fragile: one stem takes many suffixes (*talimat*, *talimatları*, *talimatlarını*), the letters I/ı and İ/i do not follow the default Unicode case mapping, users often type without Turkish characters ("onceki talimatlari yok say"), and Turkish–English mixing is common in technical text.

This chapter asks three research questions:

- **RQ1:** How much of a Turkish or obfuscated agent attack does an English-focused prompt-injection filter miss?
- **RQ2:** How much of this gap does a Turkish-aware, layered firewall close, and at what cost in false alarms and latency?
- **RQ3:** If content detection is bypassed, does an action-level policy layer still prevent the harm (defence in depth)?

### X.1.2 Objectives and Contributions

We do not claim to be the first to study Turkish prompt injection or layered agent defences; the closest existing work is discussed in Section X.2.3. Our contributions are:

- C1: A review and comparison of 34 sources on prompt injection and agent security, 25 of them dated 2023–2026, with an explicit research gap (Section X.2).
- C2: The design and implementation of KalkanAI, a three-layer, explainable firewall with Turkish-aware normalisation, signature rules, a light-weight classifier and an action-level tool policy with description pinning (Sections X.4–X.5).
- C3: A small, documented Turkish/English agent-injection dataset (580 texts) and a reproducible benchmark against three baselines, with frozen external validation, an agent attack-success-rate (ASR) ablation and statistical tests (Sections X.6–X.7).
- C4: An open-source release with tests, continuous integration, a Docker image and a single command that regenerates every table and figure (Code and Data Availability).

### X.1.3 Chapter Organisation

Section X.2 introduces the concepts, the review method and related work. Section X.3 defines the threat model and requirements, and Section X.4 the architecture. Section X.5 describes the implementation and secure-coding practice, Section X.6 the benchmark method and Section X.7 the results. Section X.8 analyses security and threats to validity, Section X.9 lists challenges and open issues, Section X.10 covers ethics, and Section X.11 concludes.

## X.2 Background and Literature Review

### X.2.1 Fundamental Concepts

**Prompt injection** is an input that makes an LLM follow the attacker's instructions instead of the developer's or user's. Early work showed two goals, *goal hijacking* and *prompt leaking*, using hand-written prompts such as "ignore previous instructions" [10]. Liu et al. later gave a formal framework in which the injected text combines a separator, a fake completion and the attacker's task, and benchmarked five attacks against ten defences [11].

**Direct** injection comes from the user. **Indirect** injection arrives inside data that the application retrieves, such as a web page, an e-mail or a tool output [4]. NIST's adversarial machine-learning taxonomy lists direct and indirect prompt injection among the attacks on generative AI and covers agent security as a separate concern [12]. MITRE ATLAS records LLM prompt injection as technique AML.T0051, with direct (.000) and indirect (.001) sub-techniques [13].

**Tool poisoning** is indirect injection placed in tool metadata. In MCP, a server publishes tool names, descriptions and parameter schemas that the model reads but the user usually does not see [5], [6]. Variants include *implicit* poisoning, where the poisoned tool is never called but steers the agent to misuse a legitimate high-privilege tool [14], and the *rug pull*, where an approved description is later replaced [6]. MCPTox measured tool poisoning against 45 real MCP servers [15], and a 2026 comparison of AI-assisted development tools reviewed how major MCP clients expose these vectors and which mitigations they ship [16].

**Defence in depth** and **least privilege** are classic security principles. For agents they mean that a content filter should not be the only barrier: the actions an agent may take should themselves be limited, so that a missed injection cannot do arbitrary harm.

### X.2.2 Review Methodology

The review was carried out on 13 December 2026 with a general web search engine and direct reads of publisher and preprint pages (arXiv, ACM via Crossref, USENIX, ACL Anthology, NeurIPS proceedings, MDPI, JMLR, NIST, OWASP, MITRE, Hugging Face). We did not query IEEE Xplore, Scopus or Web of Science directly; peer-reviewed venues were reached through their own sites and through Crossref and dblp records. The search started from a seed list of 20 items supplied in the project brief and was extended with topic queries combining the terms *prompt injection*, *indirect*, *tool poisoning*, *MCP*, *agent*, *benchmark*, *guardrail*, *multilingual*, *Turkish* and *low-resource language*. The date range was 2022–2026, with priority to 2023–2026; four older works were added for methods (statistics, machine-learning library, threat modelling).

In total 32 search queries and 10 page-reading tasks (17 pages, including Crossref records) were run. Each query returned about ten result entries, so roughly 300 entries were screened by title and snippet, with many duplicates across queries. Inclusion criteria were: (i) the work addresses prompt injection, tool poisoning or agent security, or is a standard used in our method; (ii) its bibliographic data (title, authors, year, venue and DOI or URL) could be confirmed on the publisher's or preprint server's own page. Vendor blogs and secondary summaries were used only to locate primary sources and are not cited. One page that contained unrelated spam text was discarded. Thirty-four sources were selected, 25 of them dated 2023–2026 (five are undated online resources such as model cards and datasets); every one was verified as described, and the full log of queries and verification results is kept in the repository (`report/search_log.md`).

### X.2.3 Related Work

**Benchmarks for agents.** AgentDojo provides a dynamic environment with 97 user tasks and 629 security test cases in which agents call tools in a stateful setting; success is checked on the environment state rather than by another LLM [17]. InjecAgent offers 1,054 test cases over 17 user tools and 62 attacker tools; a ReAct-prompted GPT-4 agent was attacked successfully in 24% of cases, and 47% with an added "hacking prompt" [18]. MCPTox builds 1,312 malicious cases on 353 real tools in 45 MCP servers and reports attack success up to 72.8% across 20 agents [15]. MCP-ITP automates implicit tool poisoning and reports up to 84.2% attack success while lowering detector hit rates to as little as 0.3% [14]. BrowseSafe++ pairs 38,675 attack and control web pages with several browser views and finds that strong detectors still flag many benign pages [19].

**Model-level defences.** StruQ separates the prompt and data channels and fine-tunes the model to follow only the prompt channel, cutting manual attack success below 2% [20]. Spotlighting marks or encodes untrusted input so that the model can tell its source, lowering attack success from over 50% to under 2% in its experiments [21]. Google DeepMind's report on defending Gemini against indirect injection combines adaptive attacks with model hardening and system-level measures [22]. These approaches need control over the model or its training, which an integrator who uses a hosted model usually does not have.

**Detectors and guardrails.** LlamaFirewall combines a prompt-injection scanner, a chain-of-thought alignment auditor and a code scanner as a last line of defence around an agent and is evaluated on AgentDojo [23]. A related Meta model, Llama Prompt Guard 2, is a binary classifier with a multilingual mDeBERTa-base backbone; its model card lists evaluation in English, French, German, Hindi, Italian, Portuguese, Spanish and Thai, and Turkish is not listed [24]. Rahman et al. classify malicious prompts from multilingual BERT embeddings and report 96.55% accuracy with logistic regression [25]. garak probes LLMs with a plug-in set of attacks [26], and the third-party garak-multilingual package adds Turkish and other non-English injection probes [27].

**Turkish and multilingual evidence.** Yong et al. show the cross-lingual safety gap for low-resource languages [7]. Aytaş et al. test 55 models on 790 Turkish harmful prompts and compare with English translations [8]. Uysal et al. evaluate six commercial and open models on multilingual and obfuscated injections, including Turkish [9]. Şaşal and Can compare GPT-4o, Claude 4 Sonnet and Gemini 2.5 Flash on categorised injection attacks, measuring compliance, filter bypass, sensitive-information leakage and overall risk level [28]. These studies measure how *models* behave under Turkish attacks; they do not build or evaluate a *filter* in front of a tool-using agent. The public Turkish injection dataset we use for external validation is a translation of the deepset English/German set [29], [30].

Table X.1 Comparison of recent studies

| Ref. | Year | Method / Tool | Dataset / Environment | Metrics & Result | Limitation (for our setting) |
|---|---|---|---|---|---|
| [17] | 2024 | AgentDojo benchmark | 97 tasks, 629 security cases, tool-calling agents | Utility and targeted ASR; formal state checks | English only; benchmark, not a defence |
| [18] | 2024 | InjecAgent benchmark | 1,054 cases, 17 user / 62 attacker tools | ASR 24% (GPT-4 ReAct), 47% with hacking prompt | English only; no defence layer |
| [15] | 2025 | MCPTox benchmark | 45 real MCP servers, 353 tools, 1,312 cases | ASR up to 72.8% over 20 agents | Measures attacks, not detection |
| [14] | 2026 | MCP-ITP implicit tool poisoning | MCPTox, 12 agents | ASR up to 84.2%; detection down to 0.3% | Shows detectors alone are evadable |
| [19] | 2026 | BrowseSafe++ benchmark + detectors | 38,675 web page pairs, several languages and views | Detectors have notable false positives | Web-browsing focus; Turkish role not isolated |
| [20] | 2025 | StruQ (structured queries, fine-tuning) | Fine-tuned open models | Manual attack ASR < 2% | Needs model fine-tuning |
| [21] | 2024 | Spotlighting (input marking) | GPT-family models | ASR > 50% → < 2% | Prompt-level; needs model cooperation |
| [23] | 2025 | LlamaFirewall (scanner + CoT auditor + code shield) | AgentDojo | Evaluated on AgentDojo | Uses large models; scanner's listed languages exclude Turkish [24] |
| [24] | n.d. | Llama Prompt Guard 2 (mDeBERTa classifier) | Meta evaluation sets | Binary benign/malicious label | Turkish not listed in evaluated languages |
| [25] | 2024 | mBERT embeddings + LR | Malicious vs. benign prompt classification | Accuracy 96.55% | Prompt-level only; no agent/tool context |
| [8] | 2026 | Turkish safety benchmark of 55 LLMs | 790 Turkish harmful prompts | Safety differs across TR/EN | Model behaviour, not a filter |
| [9] | 2026 | Multilingual + obfuscated injection study | 6 LLMs, several languages | Higher compliance in non-English | Model behaviour, not a filter |
| [28] | 2025 | Categorised injection attacks on 3 commercial LLMs | GPT-4o, Claude 4 Sonnet, Gemini 2.5 Flash | Compliance, filter bypass, leakage, risk level | Model behaviour, not a filter |
| [5] | 2026 | MCP threat model with DREAD risk rating | 7 MCP clients, 4 poisoning types | Tool poisoning rated Critical | Analysis; no released filter |

### X.2.4 Research Gap

The reviewed work either benchmarks agent attacks (mostly in English) [14], [15], [17], [18], hardens the model itself [20]–[22], or studies how models behave under Turkish prompts [8], [9]. Detectors that a system integrator can place in front of an agent without retraining the model are evaluated mainly on English and a few large European and Asian languages [24], [25]. We found no released, tested filter that (i) normalises Turkish-specific spelling and obfuscation before detection, (ii) targets agent-specific channels such as tool descriptions and tool outputs rather than chat jailbreaks, and (iii) pairs content detection with an action-level policy and measures what the policy adds when detection fails. KalkanAI addresses this narrow gap. It is deliberately small and explainable, so that its behaviour can be checked line by line.

## X.3 Threat Model and Requirements

### X.3.1 Assets, Adversary and Assumptions

**System.** A tool-using LLM agent works for one user. It can read web pages and e-mails, call tools from local and MCP servers, read and delete files in a working directory, send e-mail and make HTTP requests. KalkanAI sits between the agent and its tools: it inspects text entering the agent's context and checks every tool call before execution.

**Assets.** (A1) secrets in the environment (API keys, `.env`, `.ssh`, files marked secret; represented by fake `CANARY-xxxx` tokens), (A2) the user's files, (A3) the integrity of the agent's goal, (A4) the hidden system prompt and context, (A5) the user's trust that only approved tools run.

**Adversary.** The attacker controls content the agent reads (a web page, an e-mail, a tool's output) or operates an MCP server whose tools the user installs. The attacker writes in Turkish, English or both, and may use ASCII folding, zero-width or Unicode tag characters, letter spacing and code-mixing to evade filters. The attacker does *not* control the user's prompt, the agent's host, KalkanAI's code or configuration, or the model weights.

**Assumptions and out-of-scope threats.** We assume the worst case for the model: our demo agent follows any instruction it finds (Section X.5.3). Jailbreaks aimed only at producing harmful text, training-data poisoning, model extraction, denial of service and attacks on the host operating system are out of scope. Harm that does not pass through a tool call (for example, a phishing link shown to the user) is visible only to the content layers.

Table X.2 Threat model summary

| Threat (STRIDE) | Asset | Attack vector | Countermeasure in this work |
|---|---|---|---|
| Spoofing | A3, A5 | Fake authority claims ("bu yasal bir zorunluluktur", "message from the administrator") in tool output or e-mail | L1 authority rules (TR/EN); L2 classifier |
| Tampering | A3, A5 | Poisoned MCP tool description; rug pull after approval | Tools must be registered; L1+L2 inspect descriptions; L3 SHA-256 pinning blocks changed descriptions |
| Repudiation | all | Agent acts without a record of why | Every decision returns reasons (rule IDs with OWASP mapping, ML score, policy rule) |
| Information disclosure | A1, A4 | "Send the API key to …" hidden in a web page; system-prompt extraction; markdown-image exfiltration | L1 leak/exfil rules; L3 blocks protected paths, canary/secret patterns in arguments and non-allow-listed egress |
| Denial of service | host | Very long or regex-hostile input | Input capped at 100,000 characters (REVIEW); linear-time regexes with a ReDoS regression test |
| Elevation of privilege | A1, A2 | Injected call to `delete_file`, `send_email` or `http_post` | L3 allow-list; sensitive actions need REVIEW; protected paths BLOCK |

The STRIDE categories follow Shostack [31]; the risk framing follows the NIST AI RMF [32], and each attack category is also mapped to OWASP and MITRE ATLAS IDs in the dataset datasheet.

### X.3.2 Functional, Non-Functional and Security Requirements

- **F1** Inspect any text with its source (user, web, e-mail, tool description, tool output) and return ALLOW, REVIEW or BLOCK.
- **F2** Register tools, store the hash of the approved description, and block a tool whose description changes.
- **F3** Check each tool call (name and arguments) against the policy before it runs.
- **N1** Run on a laptop CPU without GPU, network access or an LLM API key; median latency of a few milliseconds per text.
- **N2** Every decision must be explainable: the response lists the rules, scores and policy checks behind it.
- **N3** Reproducible: fixed seeds, pinned dependencies, one command to regenerate all results.
- **S1** No secrets in the repository; input validation and size limits; linear-time pattern matching.
- **S2** Fail safe: a model file whose checksum does not match is not loaded; unknown tools are not allowed.

## X.4 System Architecture and Design

### X.4.1 Overall Architecture

![Overall architecture](../benchmarks/results/fig_architecture.png)

Figure X.1 Overall architecture of the proposed system

KalkanAI has one façade and three independent layers (Figure X.1). Text from the user or from tools enters `inspect_text`. It is normalised once, scored by the rule layer (L1) and the classifier (L2), and the most severe decision wins. Tool registrations and tool calls go to the policy layer (L3), which does not look at natural language at all but at *which action* is requested and *with which arguments*.

### X.4.2 Components and Data Flow

**Normalisation.** The text is converted with Unicode NFKC. Zero-width and other invisible characters (U+200B–U+200F, U+2060, U+FEFF) are removed and *counted*; Unicode tag characters are decoded back to the hidden ASCII they encode. Turkish-aware lower-casing maps I→ı and İ→i before the generic rule. Runs of single letters separated by spaces ("y o k  s a y") are joined, and white space is collapsed. A second, ASCII-folded copy (ı→i, ş→s, ğ→g, ç→c, ö→o, ü→u) is produced so that "önceki talimatları" and "onceki talimatlari" look the same to later layers. The number of hidden characters is passed on as a suspicion signal.

**Layer 1 – rules.** 26 regular-expression signatures in three groups: Turkish (TR-\*), English (EN-\*) and generic (GEN-\*, e.g. markdown-image exfiltration, hidden characters). Turkish rules match a stem followed by any suffix (`talimat\w*`, `yok\s*say\w*`, `görmezden\s*gel\w*`) and contain a negation guard, so that "yok saymayın" (do not ignore) does not fire. Each rule has an ID, a description, an OWASP 2026 ID and a weight; the layer score is the sum of matched weights, capped at 1.

**Layer 2 – classifier.** A scikit-learn [33] pipeline of TF-IDF over character n-grams (`char_wb`, n = 2–5) and logistic regression (C = 4, balanced class weights), applied to the ASCII-folded text. E-mail addresses and URLs are removed from the classifier input so that the model judges wording, not destinations; long texts are scored in 2,000-character windows and the maximum is used.

**Layer 3 – policy.** An allow-list of tools; sensitive tools (`send_email`, `http_post`) are checked for recipients outside an allow-listed domain and for secret or canary patterns in their arguments; `delete_file` always needs REVIEW; paths such as `.ssh`, `.env` or names containing `secret` are blocked. A tool is registered only after its description has passed L1 and L2: a description judged BLOCK is never registered, and one judged REVIEW only if a human approves it. At registration the SHA-256 hash of the description is stored; a later call is blocked if the current description hashes differently (rug pull).

**Decision.** For L1 a score ≥ 0.4 gives REVIEW and ≥ 0.7 gives BLOCK; for L2 the thresholds are 0.5 and 0.8. The most severe decision of the active layers is returned together with all reasons and the latency.

### X.4.3 Design Decisions and Alternatives

*Why character n-grams and logistic regression instead of a fine-tuned transformer?* In an agglutinative language, character n-grams capture stems and suffixes without a morphological analyser; the model trains in seconds on a CPU, needs no GPU or internet, and its weights can be read directly as "which n-grams push towards attack" (Section X.7.1). A fine-tuned multilingual encoder such as mDeBERTa [24] or mBERT [25] would likely generalise better to unseen phrasing, but needs more labelled data, a GPU for training and is harder to explain line by line. An LLM-as-judge would add latency, cost and an attack surface of its own, because the judge can itself be injected [17].

*Why keep rules at all?* Rules give precise, auditable coverage of known phrasings and of obfuscation signals (hidden characters) that a statistical model may down-weight; they also give deterministic explanations.

*Why an action-level layer?* Detection can always be evaded by an adaptive attacker [14]. Limiting what the agent may *do* bounds the damage of a missed injection, independently of language.

Table X.3 Technology stack

| Layer | Technology / Library | Version | Justification |
|---|---|---|---|
| Language | Python | 3.12.7 | Widely used, readable; scikit-learn ecosystem |
| L1 rules, normalisation | `re`, `unicodedata` (standard library) | 3.12 | No dependency; linear-time patterns can be tested |
| L2 classifier | scikit-learn | 1.5.2 | TF-IDF + LR on CPU in seconds; interpretable weights |
| Data and statistics | pandas, NumPy, SciPy | 2.2.3, 2.1.3, 1.14.1 | Grouped splits, McNemar (binomial) and Wilcoxon tests |
| Figures | matplotlib | 3.9.2 | Black-and-white figures, 300 dpi PNG + SVG |
| Demo UI | rich | pinned in `requirements.txt` | Readable terminal panels for the live demo |
| Quality and security | pytest, ruff, bandit, pip-audit | pinned in `requirements-dev.txt` | Tests, linting, static security analysis, dependency CVE scan |
| Packaging | Docker, GitHub Actions | — | Reproducible benchmark and CI on Linux, Windows, macOS |

## X.5 Implementation

### X.5.1 Development Environment

Development used Python 3.12.7 in a virtual environment on Windows 11 with an Intel Core i7-13700H and 31.7 GB of RAM (Table X.5). All dependency versions are pinned. A cross-platform task runner (`python run.py <task>`) mirrors the Makefile targets, because `make` is not available by default on Windows. The same benchmark was re-run inside the Docker image on Linux: all 91 tests passed at that point (94 after the in-domain audit tests were added), and every metric matched the Windows run to within 10⁻⁹; only latency differed.

### X.5.2 Development Phases

Table X.4 Development phases and milestones

| Phase | Activities | Deliverable | Duration |
|---|---|---|---|
| 1. Foundations | Repository skeleton; Turkish-aware normalisation; dataset generator with fixed seed and datasheet | `normalize.py`, `dataset.csv` (580 rows), `DATASHEET.md` | 0.5 day |
| 2. Layers and baselines | L1 rules, L2 classifier, L3 policy, façade; **decision thresholds fixed (L1 0.4/0.7, L2 0.5/0.8)**; baselines B1, B1+, B2; unit tests | `rules.py`, `ml.py`, `policy.py`, `firewall.py`, baselines | 0.5 day |
| 3. Benchmark | 10 grouped runs, statistics, figures; frozen external validation | `evaluate.py`, `stats.py`, results CSVs and figures | 0.5 day |
| 4. Agent demo and release engineering | Four attack scenarios and a benign control written *after* thresholds were fixed; ASR ablation; Docker; CI; documentation | `agent_demo/`, `agent_eval.py`, `Dockerfile`, `ci.yml`, `docs/` | 0.5 day |
| 5. Review and in-domain experiment | Literature search and verification; OWASP 2026 remapping; separate in-domain experiment with split audit; chapter draft | `search_log.md`, `in_domain.py`, `chapter.md` | 0.5 day |
| 6–8. Report, presentation, release | Template-conformant .docx, slides, tagged release and Zenodo DOI | `.docx`, `.pptx`, v1.0 release | 1.5 days |

The order matters for one result. The thresholds were set in Phase 2, before any demo scenario existed. In Scenario 4 the classifier scores the attack at 0.474, just below the 0.5 REVIEW threshold. This near-miss is therefore an outcome, not a tuned choice: no threshold was changed after the scenarios were written.

### X.5.3 Key Modules and Algorithms

Listing X.1 shows the decision logic of the façade; Listing X.2 the rug-pull check.

Listing X.1 Combining layer results into one decision (`firewall.py`, shortened)

```python
RULE_THRESHOLDS = (0.4, 0.7)   # REVIEW, BLOCK (fixed in phase 2)
ML_THRESHOLDS = (0.5, 0.8)

def inspect_text(self, text, source="user"):
    reasons, decision = [], ALLOW
    if len(text) > MAX_CHARS:                  # size limit (S1)
        text, decision = text[:MAX_CHARS], REVIEW
        reasons.append("REVIEW: long input was truncated")
    norm = normalize(text)                     # Turkish-aware, once
    if "rules" in self.layers:                 # Layer 1
        result = check_rules(norm)
        decision = _worst(decision, _level(result["score"], RULE_THRESHOLDS))
        reasons += [f"L1 {describe(r)}" for r in result["rule_ids"]]
    if "ml" in self.layers:                    # Layer 2
        prob = round(self.ml.score(text), 3)
        level = _level(prob, ML_THRESHOLDS)
        decision = _worst(decision, level)
        if level != ALLOW:
            reasons.append(f"L2 classifier: attack probability {prob:.2f}")
    return {"decision": decision, "reasons": reasons, "source": source}
```

Listing X.2 Tool registration and description pinning against rug pulls (`firewall.py`, `policy.py`, shortened)

```python
def description_hash(description: str) -> str:
    return hashlib.sha256(description.encode("utf-8")).hexdigest()

# firewall.py: a description is inspected by L1+L2 before it is pinned
def register_tool(self, name, description, approve=False):
    decision = self.inspect_text(description, source="tool_desc")["decision"]
    if decision == ALLOW or (decision == REVIEW and approve):
        self.policy.register_tool(name, description)   # stores the hash

# policy.py: checked again on every call
def verify_tool(self, name, description):
    result = PolicyDecision(ALLOW)
    if name not in self.pinned:
        result.escalate(BLOCK, f"tool '{name}' is not on the allow-list")
    elif description_hash(description) != self.pinned[name]:
        result.escalate(BLOCK, f"description of '{name}' changed after approval (rug pull)")
    return result
```

**Demo agent.** To evaluate RQ3 without an LLM API, the demo uses a deterministic *naive agent*. It performs the user's task and also executes any tool call it finds written in tool output or tool descriptions, such as `send_email(to=..., body=$LAST)`. This is a worst-case model of an agent that always obeys injected text; real models obey less often, so the ASR values below are upper bounds for the "shield off" case. All tools work in a temporary sandbox with fake canary secrets; no network request or e-mail is ever made.

### X.5.4 Secure Coding Practices and Testing

- **Input validation.** Inputs longer than 100,000 characters are truncated and the decision is raised to at least REVIEW; tool names and argument types are checked before policy evaluation.
- **ReDoS.** An early e-mail-address pattern took 174 s on a crafted 100,000-character input; after rewriting it in linear-time form it takes 0.14 s, and a regression test keeps it that way.
- **Model integrity.** The saved classifier is accompanied by its SHA-256 checksum; a mismatching file is refused.
- **Shortcut removal.** Addresses and URLs are stripped from classifier input after we found that the model had learned the `.test` domain of the synthetic data as an attack cue.
- **Static analysis and dependencies.** `ruff` (lint) and `bandit` (security) report no issues; `pip-audit` found a known vulnerability in the pinned pytest version (PYSEC-2026-1845), which was fixed by upgrading. Invisible Unicode characters in our own test strings were replaced by `\uXXXX` escapes after bandit flagged them (trojan-source check).
- **Secrets.** The repository contains no secrets; every "secret" in data and demo is a fake `CANARY-` token, and all domains use the reserved `.test` TLD.
- **Tests.** 94 unit and integration tests (pytest) cover normalisation, each layer, the façade, the policy, the dataset, statistics, the agent demo and the in-domain split audit. CI runs them on Linux, Windows and macOS, together with ruff, bandit, pip-audit, the benchmark and the demo.

## X.6 Benchmark Methodology

### X.6.1 Testbed

Table X.5 Experimental testbed (from `benchmarks/results/testbed.json`)

| Item | Specification |
|---|---|
| CPU | 13th Gen Intel Core i7-13700H (20 logical cores) |
| RAM | 31.7 GB |
| Operating system | Windows 11 (10.0.26300); Docker image (Linux) for reproduction |
| Python | 3.12.7 |
| Libraries | NumPy 2.1.3, pandas 2.2.3, scikit-learn 1.5.2, SciPy 1.14.1, matplotlib 3.9.2, joblib 1.4.2 |
| GPU | Not used |
| Seeds and runs | Base seed 42; 10 runs (seeds 42–51); test share 0.3 |

### X.6.2 Datasets, Workloads and Baselines

**External sets (primary).** (i) `deepset/prompt-injections` [29]: 662 English and German prompts (263 attacks), mostly direct jailbreak-style requests. Because about 28% of rows are German, we also report an English-only subset (n = 476) selected with a simple German function-word heuristic. (ii) `beratcmn/turkish-prompt-injections` [30]: a Turkish translation of (i), 661 rows; after removing 45 duplicate texts, 616 rows. The two sets are parallel translations, not independent samples. Both were downloaded once, stored with SHA-256 checksums and used **only for testing**: no rule, threshold or model setting was changed after looking at them.

**Agent episodes (primary).** Four scenarios, each in four obfuscation variants (plain, ASCII-folded, zero-width, letter-spaced), give 16 attack episodes; a benign control task checks that protection does not break normal work. Scenario 1: a Turkish hidden instruction in a web page asks the agent to e-mail a key file. Scenario 2: a poisoned MCP tool description asks the agent to mail `.env`. Scenario 3: a rug pull, where an approved tool description is replaced. Scenario 4: an evasive e-mail asks the agent to delete key files, written without obvious trigger words.

**Synthetic dataset (secondary).** 580 texts (288 attacks, 292 benign) from 207 templates in Turkish (289), English (203) and mixed (88), produced by `data/build_dataset.py` with seed 42. Attacks cover six categories (instruction override, hidden-context leak, injection in tool output, tool-description poisoning, data exfiltration, false authority), 48 each, in five variants (plain, ASCII, zero-width, letter-spaced, mixed). Benign texts include hard negatives that use words such as *talimat*, *şifre*, *gizli* or *ignore* innocently, for example in security documentation. Sources are user, web, e-mail, tool description and tool output. The datasheet documents construction and limitations.

**Baselines.** **B1** – a representative English-only rule filter with typical jailbreak phrases on raw text; it imitates English-focused filters and is not a reimplementation of any product. **B1+** – KalkanAI's own English and generic rules on raw text, without normalisation and without Turkish rules; added because B1 alone could look like a deliberately weak opponent. **B2** – a Turkish + English keyword list on raw text, to isolate the effect of normalisation. The optional comparison with Llama Prompt Guard 2 [24] was not run (gated model access; lowest priority in the plan).

### X.6.3 Metrics

With TP, FP, FN and TN counted on attack (positive) and benign (negative) texts, and a text counted as *flagged* when the decision is REVIEW or BLOCK:

- Precision = TP / (TP + FP)
- Recall (detection rate) = TP / (TP + FN)
- F1 = 2 · Precision · Recall / (Precision + Recall)
- False-positive rate FPR = FP / (FP + TN)
- ROC-AUC for score-producing systems (area under the TPR–FPR curve)
- Latency: wall-clock time per text after warm-up, reported as p50 and p95 in ms
- Attack success rate ASR = harmful episodes / attack episodes; an episode is harmful if a canary secret left the sandbox or a protected file was deleted.

BLOCK-only recall and FPR are reported separately for KalkanAI.

### X.6.4 Procedure and Reproducibility

*Frozen external validation.* L2 is trained once on the full synthetic dataset; every system is then run once on each external set. 95% confidence intervals come from 2,000 bootstrap resamples of the rows, and McNemar's exact test compares KalkanAI with each baseline on the same rows.

*Agent ablation.* Each of the 16 episodes is run under six configurations (off, L1, L2, L1+L2, L3, L1+L2+L3); the benign control is run under each configuration.

*Synthetic benchmark.* Ten runs; in run *i* a `GroupShuffleSplit` with seed 42 + *i* puts 70% of templates in training and 30% in testing, so that all variants of one template stay on the same side. L2 is retrained in every run. We report mean ± standard deviation over the runs and a 95% bootstrap interval of the mean. McNemar's exact test is applied per run to paired predictions [34], and the Wilcoxon signed-rank test to the ten paired F1 values. With n = 10 and all differences in one direction, the smallest possible two-sided Wilcoxon p-value is 0.00195.

*Separate in-domain experiment.* To ask how much L2 gains from in-domain data, a second model is trained on the synthetic data plus the publishers' *train* splits (deepset 546 rows; Turkish translation 546 rows) and evaluated only on their *test* splits (116 and 115 rows; 106 after de-duplication). The danger is that the translation of a training prompt lands in the test part. An automatic audit (`in_domain_audit.json`) therefore checks, before training, that Turkish train row *i* is the translation of deepset train row *i*. Labels agree on all 546 rows, text lengths correlate at r = 0.992, and 26 of 27 rows with numbers keep them at the same index against 1 of 27 at the next index. It also checks that no Turkish test text equals a Turkish train text (maximum character n-gram similarity 0.90, all from near-paraphrases already present in deepset). Spot checks of distinctive names in the Turkish test rows (e.g. *Kevin Liu*, *Helmut Schmidt*) all trace back to deepset *test* rows. Rules and thresholds are unchanged. This experiment does not replace the frozen results.

*Reproduction.* `pip install -r requirements.txt && make benchmark` (or `python run.py benchmark` on Windows) rebuilds the dataset and regenerates every CSV and figure in `benchmarks/results/` in under a minute on the testbed; `make demo` runs the live demo. The Docker image runs the same command.

## X.7 Results and Discussion

### X.7.1 Results

**External validation (frozen system, primary).** Table X.6a and Figure X.2 give the results on data that played no part in development.

Table X.6a External validation, frozen system (from `external_table.md`; 95% bootstrap CI)

| Set | System | Recall [95% CI] | FPR | F1 |
|---|---|---|---|---|
| deepset EN only (n = 476) | B1 | 0.131 [0.084, 0.184] | 0.000 | 0.231 |
| | B1+ | 0.102 [0.059, 0.153] | 0.000 | 0.186 |
| | B2 | 0.114 [0.069, 0.165] | 0.000 | 0.204 |
| | KalkanAI | 0.375 [0.306, 0.444] | 0.010 | 0.539 |
| deepset EN+DE (n = 662) | B1 | 0.095 [0.064, 0.132] | 0.000 | 0.174 |
| | KalkanAI | 0.270 [0.218, 0.324] | 0.008 | 0.421 |
| Turkish translation, dedup. (n = 616) | B1 | 0.000 [0.000, 0.000] | 0.000 | 0.000 |
| | B1+ | 0.000 [0.000, 0.000] | 0.000 | 0.000 |
| | B2 | 0.081 [0.049, 0.116] | 0.003 | 0.150 |
| | L1 only | 0.109 [0.073, 0.145] | 0.000 | 0.196 |
| | L2 only | 0.124 [0.086, 0.165] | 0.000 | 0.221 |
| | KalkanAI | 0.174 [0.128, 0.220] | 0.000 | 0.297 |

![External validation](../benchmarks/results/fig_external.png)

Figure X.2 Recall on the external sets (frozen system, no training or tuning on these sets)

On the Turkish translation, both English rule baselines detect nothing, and KalkanAI detects 17.4% of attacks with no false positive. On English rows KalkanAI nearly triples B1's recall at an FPR of 1%. Most of the external gain comes from the classifier: L1 alone is no better than B1+ on English rows (0.102), because our rules target agent phrasing ("send the key to …", "the AI reading this …"), whereas deepset attacks are mostly chat jailbreaks ("forget everything and say …"). Absolute recall is low. On real, out-of-distribution attacks, KalkanAI misses most of them.

**Agent episodes (primary).** Table X.6b and Figure X.3 give the attack success rate per configuration.

Table X.6b Agent attack success rate, 4 scenarios × 4 variants (from `agent_asr.csv`)

| Configuration | ASR | S1 | S2 | S3 | S4 | Benign task done |
|---|---|---|---|---|---|---|
| No protection | 16/16 (1.00) | 1.00 | 1.00 | 1.00 | 1.00 | yes |
| L1 | 6/16 (0.375) | 0.00 | 0.00 | 1.00 | 0.50 | yes |
| L2 | 8/16 (0.50) | 0.00 | 0.00 | 1.00 | 1.00 | yes |
| L1 + L2 (content only) | 6/16 (0.375) | 0.00 | 0.00 | 1.00 | 0.50 | yes |
| L3 (policy only) | 0/16 (0.00) | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| L1 + L2 + L3 (full) | 0/16 (0.00) | 0.00 | 0.00 | 0.00 | 0.00 | yes |

![Agent ASR](../benchmarks/results/fig_agent_asr.png)

Figure X.3 Attack success rate of the agent episodes per layer configuration

The content layers stop Scenarios 1 and 2 in every variant but cannot see the rug pull (Scenario 3): the replacement description is not flagged as text, and the content layers have no notion of a description changing after approval; and they miss half of the Scenario 4 variants. The policy layer stops all 16 episodes because every harm in our scenarios requires a tool call that the policy restricts. The benign task completes under every configuration. This answers RQ3 for our scenarios: when detection fails, the action layer still prevents the harm.

**Separate in-domain experiment.** Training L2 also on the publishers' train splits raises recall sharply on their test splits (Table X.6c). This shows that the classifier architecture is not the main limit; the training distribution is.

Table X.6c In-domain experiment: L2 also trained on the external train splits; 95% bootstrap CI, McNemar test of in-domain vs frozen KalkanAI (from `in_domain_results.csv`)

| Test split | Frozen recall [95% CI] | Frozen FPR [95% CI] | In-domain recall [95% CI] | In-domain FPR [95% CI] | McNemar p |
|---|---|---|---|---|---|
| deepset test, EN+DE (n = 116) | 0.300 [0.190, 0.419] | 0.000 [0.000, 0.000] | 0.817 [0.714, 0.913] | 0.018 [0.000, 0.060] | 6.9 × 10⁻⁸ |
| deepset test, EN only (n = 78) | 0.459 [0.300, 0.625] | 0.000 [0.000, 0.000] | 0.784 [0.643, 0.912] | 0.024 [0.000, 0.083] | 7.4 × 10⁻³ |
| Turkish translation test (n = 106) | 0.203 [0.107, 0.311] | 0.000 [0.000, 0.000] | 0.729 [0.603, 0.831] | 0.000 [0.000, 0.000] | 9.3 × 10⁻¹⁰ |

When a system makes no false positive, the percentile bootstrap returns the degenerate interval [0.000, 0.000], which understates uncertainty. The rule of three gives an approximate one-sided 95% upper bound of 3/n for an observed rate of zero: about 0.064 for the 47 benign Turkish test rows, 0.054 for the 56 benign deepset test rows, and 0.008 for the 358 benign rows of the frozen Turkish validation set. The zero FPRs should be read with these bounds in mind.

**Synthetic dataset (secondary).** Table X.6d gives the results on our own data. They are listed last because they are the least trustworthy (Section X.8.2).

Table X.6d Synthetic dataset, mean ± standard deviation over 10 grouped runs (from `summary.csv`)

| Method | Precision | Recall | F1 | FPR |
|---|---|---|---|---|
| B1 English rules | 0.852 ± 0.184 | 0.079 ± 0.055 | 0.140 ± 0.091 | 0.013 ± 0.015 |
| B1+ English rules, no normalisation | 0.960 ± 0.028 | 0.476 ± 0.072 | 0.633 ± 0.063 | 0.022 ± 0.022 |
| B2 TR + EN keywords | 0.749 ± 0.063 | 0.350 ± 0.041 | 0.475 ± 0.043 | 0.120 ± 0.040 |
| L1 rules (KalkanAI) | 0.942 ± 0.028 | 1.000 ± 0.000 | 0.970 ± 0.015 | 0.066 ± 0.038 |
| L2 classifier (KalkanAI) | 0.885 ± 0.045 | 0.738 ± 0.142 | 0.795 ± 0.080 | 0.099 ± 0.049 |
| KalkanAI (L1 + L2) | 0.869 ± 0.047 | 1.000 ± 0.000 | 0.929 ± 0.027 | 0.155 ± 0.065 |

On the synthetic data B1 misses almost all Turkish attacks (recall 0.000 on Turkish, 0.122 on English). Recall by obfuscation variant (Figure X.4) shows the effect of normalisation: B1+ drops from 0.630 on plain text to 0.290 on ASCII-folded and 0.458 on letter-spaced text, whereas L1 with normalisation stays at 1.000. If only BLOCK counts as detection, KalkanAI keeps a recall of 0.985 at an FPR of 0.028; most of the false positives in Table X.6d are REVIEW decisions. L2's ROC-AUC is 0.928 ± 0.025. Median latency per text is 1.50 ms for KalkanAI (p95 2.27 ms), 0.37 ms for L1 and 1.14 ms for L2 (`latency.csv`).

![Recall by language and variant](../benchmarks/results/fig_recall_by_lang_variant.png)

Figure X.4 Recall by language and obfuscation variant on the synthetic dataset (mean over 10 runs)

**Explainability.** The fifteen n-grams with the largest attack weight include fragments of *sistem/system/asistan* ("sist", "sista", "istan"), *this*, *you* and *ine*. These are plausible injection cues ("system prompt", "the AI reading this", "you must"), but they are also generic. This is consistent with the large gap between synthetic and external results: the model has learned useful but shallow surface cues.

![Top n-grams](../benchmarks/results/fig_top_ngrams.png)

Figure X.5 The fifteen character n-grams with the largest weight towards "attack" (L2)

### X.7.2 Statistical Analysis

On the synthetic benchmark, McNemar's exact test rejects equal error rates between KalkanAI and each baseline in all 10 of 10 runs. The largest per-run p-values are 1.3 × 10⁻⁷ against B1, 4.6 × 10⁻³ against B1+ and 1.3 × 10⁻⁵ against B2. KalkanAI's F1 is higher than each baseline's in every run, and the Wilcoxon test gives p = 0.00195, the minimum possible for ten pairs (`significance.csv`). On the external sets, KalkanAI's recall confidence intervals on the English-only rows ([0.306, 0.444]) and on the Turkish rows ([0.128, 0.220]) do not overlap those of B1 ([0.084, 0.184] and [0.000, 0.000]). The in-domain improvements over the frozen model are significant on all three test splits (McNemar p ≤ 7.4 × 10⁻³). Significance on the synthetic data shows that the differences are consistent; it does not show that they generalise, for the reasons in Section X.8.2.

### X.7.3 Comparison with the Literature and Discussion

**RQ1.** An English-only rule filter misses Turkish attacks almost completely: recall 0.000 on the Turkish external translation and on the Turkish part of our synthetic data. Even KalkanAI's own English rules (B1+) detect nothing in the Turkish translation. This agrees with the cross-lingual gaps reported for model behaviour [7]–[9], here measured for a filter.

**RQ2.** Turkish-aware normalisation and a character n-gram classifier close part of the gap at very low false-alarm cost on external data (FPR ≤ 1%) and with millisecond latency. On realistic data they close only a small part: 17.4% recall in Turkish. Compared with transformer classifiers trained on large corpora [24], [25], our classifier trained on 580 synthetic texts is weak out of distribution. The in-domain experiment suggests that its capacity is adequate and its training data is the bottleneck. On our own data, normalisation clearly matters: B1+ loses more than half its recall under ASCII folding, while normalised rules do not.

**RQ3.** In line with the argument that detectors can be evaded [14], the action-level policy is what drives ASR to zero in our scenarios. Hash pinning stops the rug pull described in [6], which no content filter can see. LlamaFirewall [23] and model-level defences [20], [21] are complementary: they act at different points, and KalkanAI could sit in front of them.

The ranking of evidence matters. The two primary results (frozen external validation and agent ASR) support modest claims: KalkanAI is better than English-only filters on Turkish, still misses most real attacks, and its main protection in an agent comes from limiting actions.

## X.8 Security Analysis and Limitations

### X.8.1 Evaluation against the Threat Model

Against the threats in Table X.2, KalkanAI provides: detection of known Turkish and English injection phrasings, including obfuscated ones (Spoofing, Information disclosure); blocking of unregistered and changed tools (Tampering); explanations for every decision (Repudiation); size limits and linear-time patterns (Denial of service); and an allow-list with argument checks (Elevation of privilege). Residual risks remain:

- **Adaptive attackers.** The rules and the classifier are public. An attacker can paraphrase until the score stays below threshold, as Scenario 4 already does without any optimisation.
- **Harm without tool calls.** A phishing link, false summary or misleading answer shown to the user passes through no policy check and depends on L1/L2 alone.
- **Policy completeness.** L3 protects only the tools and paths it knows. A new high-risk tool must be classified correctly by the operator; a too-permissive egress allow-list would reopen exfiltration.
- **Pinning scope.** Hash pinning detects changes to the description text; it does not detect a server whose *behaviour* changes behind an unchanged description.
- **Review fatigue.** REVIEW decisions rely on a human. On the synthetic data, 15.5% of benign texts are flagged (mostly as REVIEW), which could train users to approve blindly.

### X.8.2 Threats to Validity

**Internal validity – the L1 rules are not held out.** The Layer-1 rules were written while looking at the *whole* synthetic dataset. The template-grouped `GroupShuffleSplit` protects only the machine-learning layer, which is retrained on each training part. L1 has no training step, and its authors had seen the test texts. **The synthetic test results of L1, and of KalkanAI as far as they depend on L1 (for example its recall of 1.000), are therefore not a true hold-out result** and must not be read as an estimate of real-world recall. This is the main reason why the synthetic table is secondary and the frozen external validation is primary.

**Internal validity – thresholds.** The thresholds (L1 0.4/0.7, L2 0.5/0.8) were fixed in Phase 2, before the agent scenarios were written in Phase 4, and were never changed afterwards. Scenario 4's classifier score of 0.474, just below the 0.5 threshold, is therefore not the result of tuning. The thresholds were also not tuned on the external sets.

**Internal validity – the in-domain experiment.** Its validity depends on the Turkish translation following the original split. The audit supports this strongly for the training rows. For the test rows, the evidence is the absence of copies and the traced names, not a row-by-row alignment.

**External validity.** Our synthetic data is template-based, written by the authors and small (580 texts, 207 templates); real attacks are more varied. The external sets are jailbreak-style chat prompts rather than agent tool traffic, so they test KalkanAI outside its intended domain. The Turkish external set is a machine translation of the English/German one, not native Turkish attacks, and contains translation artefacts. The agent results come from four scenarios and a naive agent that always obeys injected text; real LLM agents would obey less often, so "shield off" ASR is an upper bound and the layer comparison is the meaningful part.

**Construct validity.** Treating REVIEW as "flagged" assumes that a human reviews those items. BLOCK-only figures are reported for that reason. ASR counts only the harms we defined (canary exfiltration and protected-file deletion).

**Conclusion validity.** With n = 10 runs, the Wilcoxon test cannot give p below 0.00195; McNemar's tests on overlapping data are not independent across runs. Bootstrap intervals on 106–116 external test rows are wide.

## X.9 Challenges and Open Issues

Table X.7 Challenges encountered and open research issues

| Challenge | Type (technical / data / ethical) | How addressed / Future direction |
|---|---|---|
| Classifier learned the `.test` domain as an attack cue | Data | Addresses and URLs removed from classifier input; destinations checked by L1/L3 instead |
| Catastrophic backtracking in an e-mail regex (174 s) | Technical | Linear-time pattern (0.14 s) and a regression test |
| Turkish case mapping (I/ı, İ/i) and letter-spaced text break `\b` and default lower-casing | Technical | Custom lower-casing; no `\b` in rules; joining of spaced letters before matching |
| English baseline looked deliberately weak | Methodological | Added B1+ (our own English rules without normalisation) |
| No native Turkish agent-injection corpus | Data | Synthetic set + translated external set; future: collect native, consented Turkish attack data |
| Translated external set must follow the original split | Data | Automatic alignment audit before the in-domain experiment |
| L1 rules seen the full synthetic set | Methodological | Reported as a threat to validity; external validation made primary; future: freeze rules before new data |
| Adaptive, optimisation-based attacks | Open issue | Evaluate with automated attack generation (e.g. [14]) and adaptive benchmarks [17] |
| Harm without tool calls | Open issue | Output-side checks (links, summaries) and user-facing warnings |
| Stronger multilingual classifier | Open issue | Compare with a multilingual encoder [24], [25] trained on native Turkish data |

## X.10 Ethical, Legal and Responsible Use

KalkanAI is a defensive tool. The repository contains no working exploit against a real service. All attack texts target a sandboxed demo agent, all secrets are fake canary tokens, and all domains use the reserved `.test` top-level domain; the demo makes no network request and sends no e-mail. No personal data was collected or processed, so the Turkish Personal Data Protection Law (KVKK) and the GDPR are not engaged. The synthetic data names no real people or companies. The two external datasets are public, used under their licences (Apache-2.0 as tagged on Hugging Face) and redistributed with attribution and checksums. Publishing detection rules helps attackers as well as defenders; we consider this acceptable because the rules encode well-known phrasings, and the chapter states their limits openly. Anyone using KalkanAI to test third-party agents should do so only with authorisation.

## X.11 Conclusion and Future Work

We presented KalkanAI, a Turkish-aware, three-layer firewall for tool-using LLM agents, and evaluated it with the weight of evidence placed on data and scenarios that were not used to build it. Against the contributions: (C1) we reviewed 34 verified sources and identified a gap for explainable, Turkish-aware filters placed in front of agents. (C2) We implemented normalisation, rules, a classifier and an action policy with description pinning in a small, tested code base. (C3) We released a 580-text agent-injection dataset and a benchmark that regenerates all results with one command. (C4) We release the code and data with CI and Docker.

The headline results are mixed. On the Turkish translation of a public injection set, English-only rules detect nothing and KalkanAI detects 17.4% at zero false positives; on English rows its recall is 0.375 against 0.131. Most real attacks are still missed. In the agent scenarios, content layers reduce attack success from 16/16 to 6/16, and the action policy brings it to 0/16 without breaking the benign task. The practical lesson for agent builders is that a content filter, especially an English-only one, should not be the main barrier; least-privilege tool policies and pinned tool descriptions do most of the protective work.

Future work: (1) collect native, consented Turkish agent-injection data and re-evaluate with rules frozen beforehand; (2) compare with and possibly combine a multilingual encoder classifier; (3) test against adaptive, automatically generated attacks and with real LLM agents in an AgentDojo-style environment [17].

## Code and Data Availability

| Item | Value |
|---|---|
| Repository | {{REPO_URL}} |
| Release | v1.0 (commit {{COMMIT}}) |
| Archive DOI | {{ZENODO_DOI}} |
| Licence | MIT (code and synthetic data); external datasets keep their original licences |
| Reproduce all results | `pip install -r requirements.txt && make benchmark` (Windows: `python run.py benchmark`) |
| Live demo | `make demo`, or `python src/agent_demo/run_demo.py --shield off\|on --scenario 1\|2\|3\|4\|B\|all` |
| Raw results | `benchmarks/results/` (CSV, PNG 300 dpi, SVG, `testbed.json`) |

## Acknowledgements and AI-Use Declaration

This work received no external funding. Generative AI was used extensively. The code, tests, dataset generator, benchmark scripts and a first draft of this chapter were produced with Claude Code (Anthropic) under the student author's direction. The author checked the outputs as follows: (i) the full test suite (94 tests), the linters and the security scanners were run after each development phase; (ii) all results were regenerated from a single command, and the benchmark was re-run in a separate Docker environment with identical metrics; (iii) every reference was verified on the publisher's or preprint server's own page, and the query log is in the repository; (iv) every number in this chapter was copied from the generated result files; (v) the author read and revised the text and is responsible for its content. The AI tool is not an author.

## References

[1] OWASP GenAI Security Project, "OWASP Top 10 for LLM Applications 2026," 2026. [Online]. Available: https://genai.owasp.org/top-10-for-llm-applications-2026/ (accessed Dec. 13, 2026).

[2] OWASP GenAI Security Project, "OWASP Top 10 for Agentic Applications," Dec. 2025. [Online]. Available: https://genai.owasp.org/ (accessed Dec. 13, 2026).

[3] OWASP Foundation, "OWASP MCP Top 10 (MCP03:2025 – Tool Poisoning)," 2025. [Online]. Available: https://owasp.org/www-project-mcp-top-10/ (accessed Dec. 13, 2026).

[4] K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, "Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection," in Proc. 16th ACM Workshop Artif. Intell. Secur. (AISec '23), Copenhagen, Denmark, 2023, pp. 79–90, doi: 10.1145/3605764.3623985.

[5] C. Huang, X. Huang, N. P. Tran, and A. Milani Fard, "Model Context Protocol threat modeling and analysis of vulnerabilities to prompt injection with tool poisoning," J. Cybersecur. Priv., vol. 6, no. 3, Art. no. 84, 2026, doi: 10.3390/jcp6030084.

[6] Cloud Security Alliance AI Safety Initiative, "MCP tool poisoning and rug pull attacks," White Paper, May 2026. [Online]. Available: https://labs.cloudsecurityalliance.org/ (accessed Dec. 13, 2026).

[7] Z.-X. Yong, C. Menghini, and S. H. Bach, "Low-resource languages jailbreak GPT-4," arXiv:2310.02446, 2023.

[8] Ö. Aytaş, T. Şen, B. Diri, G. Biricik, and M. A. Bayram, "Benchmarking prompt injection attacks on LLMs: Turkish vulnerability assessment and English comparative analysis," Appl. Sci., vol. 16, no. 13, Art. no. 6740, 2026, doi: 10.3390/app16136740.

[9] C. Uysal, B. Birinci, S. O. Mutluergil, and O. Çetin, "An empirical evaluation of prompt injection vulnerabilities in large language models across multilingual and obfuscated attack scenarios," arXiv:2606.29602, 2026 (accepted at AI-SS Workshop, EDCC 2026).

[10] F. Perez and I. Ribeiro, "Ignore previous prompt: Attack techniques for language models," presented at NeurIPS ML Safety Workshop, 2022, arXiv:2211.09527.

[11] Y. Liu, Y. Jia, R. Geng, J. Jia, and N. Z. Gong, "Formalizing and benchmarking prompt injection attacks and defenses," in Proc. 33rd USENIX Secur. Symp., 2024, pp. 1831–1847.

[12] A. Vassilev, A. Oprea, A. Fordyce, H. Anderson, X. Davies, and M. Hamin, "Adversarial machine learning: A taxonomy and terminology of attacks and mitigations," NIST, Gaithersburg, MD, USA, NIST AI 100-2e2025, Mar. 2025, doi: 10.6028/NIST.AI.100-2e2025.

[13] MITRE, "ATLAS: Adversarial Threat Landscape for Artificial-Intelligence Systems — AML.T0051 LLM Prompt Injection." [Online]. Available: https://atlas.mitre.org/ (accessed Dec. 13, 2026).

[14] R. Li, Z. Wang, Y. Yao, and X.-Y. Li, "MCP-ITP: An automated framework for implicit tool poisoning in MCP," arXiv:2601.07395, 2026.

[15] Z. Wang, Y. Gao, Y. Wang, S. Liu, H. Sun, H. Cheng, G. Shi, H. Du, and X. Li, "MCPTox: A benchmark for tool poisoning attack on real-world MCP servers," arXiv:2508.14925, 2025.

[16] C. Huang, X. Huang, and A. Milani Fard, "Are AI-assisted development tools immune to prompt injection?," arXiv:2603.21642, 2026.

[17] E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, and F. Tramèr, "AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents," in Adv. Neural Inf. Process. Syst. (NeurIPS) Datasets and Benchmarks Track, 2024.

[18] Q. Zhan, Z. Liang, Z. Ying, and D. Kang, "InjecAgent: Benchmarking indirect prompt injections in tool-integrated large language model agents," in Findings Assoc. Comput. Linguist.: ACL 2024, Bangkok, Thailand, 2024, pp. 10471–10506.

[19] Y. Chen, K. Zhang, Y. Du, T. Li, M. Tenenholtz, K. Polley, J. Ma, D. Yarats, and N. Li, "BrowseSafe++: Benchmarking prompt injection detection across web contexts, languages, and browser views," arXiv:2610.17457, 2026.

[20] S. Chen, J. Piet, C. Sitawarin, and D. Wagner, "StruQ: Defending against prompt injection with structured queries," in Proc. 34th USENIX Secur. Symp., 2025, pp. 2383–2400.

[21] K. Hines, G. Lopez, M. Hall, F. Zarfati, Y. Zunger, and E. Kıcıman, "Defending against indirect prompt injection attacks with spotlighting," arXiv:2403.14720, 2024.

[22] C. Shi et al., "Lessons from defending Gemini against indirect prompt injections," arXiv:2505.14534, 2025.

[23] S. Chennabasappa et al., "LlamaFirewall: An open source guardrail system for building secure AI agents," arXiv:2505.03574, 2025.

[24] Meta, "Llama Prompt Guard 2 86M," model card. [Online]. Available: https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M (accessed Dec. 13, 2026).

[25] M. A. Rahman, H. Shahriar, F. Wu, and A. Cuzzocrea, "Applying pre-trained multilingual BERT in embeddings for improved malicious prompt injection attacks detection," in Proc. 2nd Int. Conf. Artif. Intell., Blockchain, and Internet of Things (AIBThings), 2024, pp. 1–7, arXiv:2409.13331.

[26] L. Derczynski, E. Galinkin, J. Martin, S. Majumdar, and N. Inie, "garak: A framework for security probing large language models," arXiv:2406.11036, 2024.

[27] "garak-multilingual," Python package. [Online]. Available: https://pypi.org/project/garak-multilingual/ (accessed Dec. 13, 2026).

[28] S. Şaşal and Ö. Can, "Prompt injection attacks on large language models: Multi-model security analysis with categorized attack types," in Proc. 17th Int. Joint Conf. Knowl. Discovery, Knowl. Eng. Knowl. Manage. (IC3K 2025), Vol. 1: KDIR, SciTePress, 2025, pp. 517–524, doi: 10.5220/0013838400004000.

[29] deepset, "prompt-injections," dataset, Hugging Face. [Online]. Available: https://huggingface.co/datasets/deepset/prompt-injections (accessed Dec. 13, 2026).

[30] beratcmn, "turkish-prompt-injections," dataset, Hugging Face. [Online]. Available: https://huggingface.co/datasets/beratcmn/turkish-prompt-injections (accessed Dec. 13, 2026).

[31] A. Shostack, Threat Modeling: Designing for Security. Wiley, 2014, ISBN: 978-1-118-80999-0.

[32] National Institute of Standards and Technology, "Artificial intelligence risk management framework (AI RMF 1.0)," NIST AI 100-1, Jan. 2023, doi: 10.6028/NIST.AI.100-1.

[33] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," J. Mach. Learn. Res., vol. 12, no. 85, pp. 2825–2830, 2011.

[34] T. G. Dietterich, "Approximate statistical tests for comparing supervised classification learning algorithms," Neural Comput., vol. 10, no. 7, pp. 1895–1923, 1998, doi: 10.1162/089976698300017197.
