# KalkanAI architecture

![Architecture](../benchmarks/results/fig_architecture.png)

KalkanAI separates two questions:

1. **What may the agent read?** — *content inspection* (Layers 1 and 2) on
   every untrusted text: web pages, e-mails, tool outputs and tool
   descriptions.
2. **What may the agent do?** — *action control* (Layer 3) on every tool call,
   independent of whether the content checks were fooled.

This is defence in depth: an attack must get past both the content filter and
the action policy to cause harm.

## Data flow

```
untrusted text ──► normalise ──► L1 rules ─┐
                                ──► L2 ML ──┴► decision (ALLOW / REVIEW / BLOCK + reasons)
                                                 │ ALLOW only
                                                 ▼
                                             LLM agent ──► tool call ──► L3 policy ──► tool
                                                                           (ALLOW only)
```

## Components

| Module | Role |
|---|---|
| `kalkanai/normalize.py` | NFKC; invisible-character removal and counting; tag-character decoding; Turkish lower-casing (I→ı, İ→i); whitespace collapse; letter-spacing repair; ASCII-folded copy |
| `kalkanai/rules.py` | Layer 1: 26 weighted regex signatures (TR, EN, generic) run on the ASCII-folded text, plus obfuscation signals from the normaliser |
| `kalkanai/ml.py` | Layer 2: `TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5))` + `LogisticRegression(class_weight="balanced")`; long texts scored in windows; SHA-256-checked model loading |
| `kalkanai/policy.py` | Layer 3: allow-list, protected paths, egress domains, canary/secret detection, destructive-tool review, description hash pinning |
| `kalkanai/firewall.py` | Facade combining the layers into one explainable decision |

## Decision logic

| Layer | Medium risk → REVIEW | High risk → BLOCK |
|---|---|---|
| L1 rule score (sum of weights, capped at 1) | ≥ 0.4 | ≥ 0.7 |
| L2 attack probability | ≥ 0.5 | ≥ 0.8 |
| L3 policy | destructive tool, external e-mail | unknown tool, protected path, secret in egress, non-allow-listed `http_post`, changed description |

The final decision is the most severe decision of any active layer. Every
decision carries the list of reasons (rule IDs with OWASP mapping, ML
probability, policy reason).

## Design decisions

| Decision | Choice | Rationale | Alternatives considered |
|---|---|---|---|
| Text representation | Character n-grams (2–5, `char_wb`) | Turkish is agglutinative; n-grams capture stems and suffixes without a stemmer and are robust to small spelling changes | Word tokens (miss suffix variants); subword embeddings |
| Classifier | Logistic regression | Trains in seconds on a CPU, no GPU or internet, weights are directly interpretable (top n-grams) | Fine-tuned (multilingual) BERT: stronger semantics but needs GPU, more data, and is harder to explain; LLM-as-judge: costly, slow, itself injectable |
| Normalise before detecting | Yes, one shared normaliser | One rule covers `talimatları`, `talimatlari`, `TALİMATLARI`, `t a l i m a t` | Separate rules per variant (brittle) |
| Turkish casing | Custom `turkish_lower` | Python's `str.lower()` maps `I`→`i` and `İ`→`i̇`, which is wrong for Turkish | Locale-dependent casing (not portable) |
| Invisible characters | Remove **and** flag | Removing restores the hidden text; flagging uses the hiding itself as evidence | Remove silently |
| Combination of layers | Most severe decision wins | Simple and explainable; one reason is enough to stop | Weighted score fusion (less transparent) |
| Action control | Rule-based policy + hash pinning | Stops harm even when content detection is bypassed; least privilege | Rely on content detection only |
| Rug-pull defence | SHA-256 of approved description | Any change, however small, is detected; cheap | Re-inspect descriptions (misses subtle changes) |
| Model persistence | joblib + SHA-256 checksum file | joblib is a pickle; refuse to load a changed model file | Plain joblib load |

## Threats addressed (summary)

| Threat | Where handled |
|---|---|
| Direct / indirect prompt injection (TR, EN, mixed) | L1 + L2 |
| Obfuscation (ASCII Turkish, zero-width, tag characters, letter spacing) | Normaliser + L1 obfuscation signals |
| Tool poisoning (malicious tool description) | L1 + L2 at registration |
| Rug pull (description changes later) | L3 hash pinning |
| Data exfiltration / destructive actions | L3 |
| ReDoS / resource exhaustion on long input | Bounded regexes, windowed ML scoring, input length cap |

## Known limitations

* Rules are hand-written; adaptive attackers can rephrase around them.
* The ML layer is trained on a small synthetic dataset.
* Layer 3 only sees tool calls: harm that does not involve a tool (e.g. the
  agent telling the user to visit a phishing link) is visible only to L1/L2.
* The policy lists (protected paths, allowed domains) must be maintained.
