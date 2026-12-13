# Literature search log (Stage 5)

Source for the report's Review Methodology section (X.2.2). Every entry is a
search or page read that was actually performed. Dates: 2026-12-13.
Tools: general web search engine + direct page reads (arXiv, MDPI, NeurIPS
proceedings, OWASP GenAI site, dblp).

## Verification status

| # | Reference | Verified fields | Source used | Status |
|---|---|---|---|---|
| 1 | Chennabasappa et al., LlamaFirewall, arXiv:2505.03574, May 2025 | title, first author (+18), date, cs.CR | arxiv.org/abs/2505.03574 | OK |
| 2 | C. Huang, X. Huang, N. P. Tran, A. Milani Fard, "Model Context Protocol Threat Modeling and Analysis of Vulnerabilities to Prompt Injection with Tool Poisoning," J. Cybersecur. Priv., 6(3), 84, 5 May 2026, doi:10.3390/jcp6030084 | all | mdpi.com/2624-800X/6/3/84 (header read) | OK |
| 3 | R. Li, Z. Wang, Y. Yao, X.-Y. Li, "MCP-ITP," arXiv:2601.07395, 12 Jan 2026 | title, authors, date | arxiv.org/abs/2601.07395 | OK |
| 4 | C. Huang, X. Huang, A. Milani Fard, "Are AI-assisted Development Tools Immune to Prompt Injection?", arXiv:2603.21642, 23 Mar 2026 | title, authors, date | arxiv.org/abs/2603.21642 | OK |
| 5 | Y. Chen, K. Zhang, Y. Du, T. Li, M. Tenenholtz, K. Polley, J. Ma, D. Yarats, N. Li, "BrowseSafe++," arXiv:2610.17457, 12 Oct 2026 | all | arxiv.org/abs/2610.17457 | OK (vendor blog not used: contained spam text) |
| 6 | M. A. Rahman, H. Shahriar, F. Wu, A. Cuzzocrea, "Applying Pre-trained Multilingual BERT ...," AIBThings 2024, pp. 1-7; arXiv:2409.13331 | title, authors, venue | arXiv + UWF repository | OK |
| 7 | K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, M. Fritz, "Not what you've signed up for ...," AISec '23, pp. 79-90, doi:10.1145/3605764.3623985; arXiv:2302.12173 | all (author order as Crossref + arXiv; dblp lists Abdelnabi first) | Crossref, arXiv, dblp | OK |
| 8 | E. Debenedetti, J. Zhang, M. Balunovic, L. Beurer-Kellner, M. Fischer, F. Tramèr, "AgentDojo," NeurIPS 2024 D&B | all | proceedings.neurips.cc | OK |
| 9 | OWASP Top 10 for LLM Applications 2026 | IDs LLM01-LLM10:2026 | genai.owasp.org/top-10-for-llm-applications-2026/ (no date on page; secondary sources: 4 Aug 2026) | OK; cite web page + access date |
| 10 | Q. Zhan, Z. Liang, Z. Ying, D. Kang, "InjecAgent," Findings of ACL 2024, pp. 10471-10506 | all | aclanthology.org/2024.findings-acl.624 | OK |
| 11 | Y. Liu, Y. Jia, R. Geng, J. Jia, N. Z. Gong, "Formalizing and Benchmarking Prompt Injection Attacks and Defenses," USENIX Security 2024, pp. 1831-1847 | all | usenix.org | OK |
| 12 | S. Chen, J. Piet, C. Sitawarin, D. Wagner, "StruQ," USENIX Security 2025, pp. 2383-2400 | all | usenix.org | OK |
| 13 | K. Hines, G. Lopez, M. Hall, F. Zarfati, Y. Zunger, E. Kiciman, "Spotlighting," arXiv:2403.14720, Mar 2024 (also CEUR-WS Vol-3920) | all | arXiv | OK |
| 14 | L. Derczynski, E. Galinkin, J. Martin, S. Majumdar, N. Inie, "garak," arXiv:2406.11036, Jun 2024 | all | arXiv | OK |
| 15 | OWASP GenAI Security Project, "OWASP Top 10 for Agentic Applications," 9 Dec 2025 (ASI01 Agent Goal Hijack) | title, date, ID | genai.owasp.org launch post + ASI01 page | OK |
| 16 | OWASP, "OWASP MCP Top 10" (MCP03:2025 Tool Poisoning), project status beta/v0.1, CC BY-NC-SA 4.0 | title, ID | owasp.org/www-project-mcp-top-10/ | OK; cite as living document + access date |
| 17 | Cloud Security Alliance AI Safety Initiative, "MCP Tool Poisoning and Rug Pull Attacks," white paper, 6 May 2026 | title, author, date | labs.cloudsecurityalliance.org | OK |
| 18 | A. Vassilev, A. Oprea, A. Fordyce, H. Anderson, X. Davies, M. Hamin, NIST AI 100-2e2025, Mar 2025, doi:10.6028/NIST.AI.100-2e2025 | all | csrc.nist.gov | OK (no newer edition found on 2026-12-13) |
| 19 | National Institute of Standards and Technology, "AI Risk Management Framework (AI RMF 1.0)," NIST AI 100-1, 26 Jan 2023, doi:10.6028/NIST.AI.100-1 | all | nist.gov / nvlpubs | OK |
| 20 | MITRE, "ATLAS: Adversarial Threat Landscape for AI Systems," technique AML.T0051 LLM Prompt Injection (.000 direct, .001 indirect) | ID, name, sub-techniques | atlas.mitre.org / d3fend.mitre.org | OK; cite ID only (tactic placement differs between secondary sources) |
| 21 | Z. Wang, Y. Gao, Y. Wang, S. Liu, H. Sun, H. Cheng, G. Shi, H. Du, X. Li, "MCPTox," arXiv:2508.14925, Aug 2025 (also AAAI 2026) | title, authors, date | arXiv + ojs.aaai.org | OK; cite arXiv (AAAI volume/pages not verified) |
| 22 | F. Perez, I. Ribeiro, "Ignore Previous Prompt: Attack Techniques for Language Models," NeurIPS ML Safety Workshop 2022; arXiv:2211.09527 | all | arXiv | OK |
| 23 | C. Shi et al. (14 authors), "Lessons from Defending Gemini Against Indirect Prompt Injections," arXiv:2505.14534, May 2025 | all | arXiv | OK |
| 24 | T. G. Dietterich, "Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms," Neural Comput., 10(7), 1895-1923, 1998, doi:10.1162/089976698300017197 | all | OSU PDF + mlanthology | OK |
| 25 | O. Aytaş, T. Şen, B. Diri, G. Biricik, M. A. Bayram, "Benchmarking Prompt Injection Attacks on LLMs: Turkish Vulnerability Assessment and English Comparative Analysis," Appl. Sci., 16(13), 6740, 6 Jul 2026, doi:10.3390/app16136740 | all | mdpi.com/2076-3417/16/13/6740 | OK (model-side safety of 55 LLMs on 790 Turkish harmful prompts; not a detector) |
| 26 | C. Uysal, B. Birinci, S. O. Mutluergil, O. Çetin, "An Empirical Evaluation of Prompt Injection Vulnerabilities in LLMs Across Multilingual and Obfuscated Attack Scenarios," arXiv:2606.29602, Jun 2026; accepted AI-SS @ EDCC 2026 (EDCC-C) | all | arxiv.org/abs/2606.29602 | OK |
| 27 | Z.-X. Yong, C. Menghini, S. H. Bach, "Low-Resource Languages Jailbreak GPT-4," arXiv:2310.02446, Oct 2023 (NeurIPS 2023 SoLaR workshop) | all | arXiv | OK |
| 28 | Meta, "Llama Prompt Guard 2 86M," model card, Hugging Face (mDeBERTa-base; evaluated EN/FR/DE/HI/IT/PT/ES/TH; Turkish not listed; Llama 4 Community License; gated) | all | huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M | OK |
| 29 | garak-multilingual, PyPI package (Turkish + multilingual injection probes for garak; maps to LLM01 / AML.T0051) | name, purpose | pypi.org/project/garak-multilingual/ | OK; cite as software + access date (author not shown in result) |
| 30 | F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," JMLR, 12(85), 2825-2830, 2011 | all | jmlr.org | OK |
| 31 | A. Shostack, Threat Modeling: Designing for Security, Wiley, 2014, ISBN 978-1-118-80999-0 | all | publisher/library records | OK |
| 32 | deepset, "prompt-injections" dataset, Hugging Face | URL, licence | data/external/SOURCES.md (Stage 3 fetch) | OK |
| 33 | beratcmn (Hugging Face user), "turkish-prompt-injections" dataset, Hugging Face | URL, licence | data/external/SOURCES.md (Stage 3 fetch) | OK; cite by HF user name only (real name not verified) |

OWASP mapping note: LLM08:2026 "Hidden Context Exposure" (genai.owasp.org/llm2026/llm082026-hidden-context-exposure/) covers extraction of hidden system instructions. OWASP does NOT state it replaces LLM07:2025; we map our leak category to it by definition only.

## Queries run (web search)

1. LlamaFirewall open source guardrail system secure AI agents arXiv 2505.03574 Chennabasappa
2. Huang "Model Context Protocol Threat Modeling" prompt injection tool poisoning Journal of Cybersecurity and Privacy 2026
3. MCP-ITP automated framework implicit tool poisoning MCP arXiv 2601.07395
4. "Are AI-assisted Development Tools Immune to Prompt Injection" arXiv 2603.21642
5. BrowseSafe++ benchmarking prompt injection detection web contexts languages browser views arXiv
6. OWASP Top 10 for LLM Applications 2026 list prompt injection excessive agency
7. "Applying Pre-trained Multilingual BERT in Embeddings for Improved Malicious Prompt Injection Attacks Detection" arXiv 2409.13331
8. Greshake "Not what you've signed up for" indirect prompt injection AISec 2023 DOI
9. Debenedetti AgentDojo ... NeurIPS 2024 Datasets Benchmarks
10. Zhan InjecAgent benchmarking indirect prompt injections tool-integrated LLM agents Findings ACL 2024
11. Liu "Formalizing and Benchmarking Prompt Injection Attacks and Defenses" USENIX Security 2024
12. Chen StruQ defending against prompt injection with structured queries USENIX Security 2025
13. Hines "Defending Against Indirect Prompt Injection Attacks With Spotlighting" arXiv 2024
14. Derczynski garak framework security probing large language models arXiv 2406.11036
15. OWASP Top 10 for Agentic Applications December 2025 ASI01 agent goal hijack
16. OWASP MCP Top 10 MCP03 tool poisoning project page
17. Cloud Security Alliance "MCP Tool Poisoning" "Rug Pull" white paper 2026
18. NIST AI 100-2 E2025 Adversarial Machine Learning taxonomy terminology attacks mitigations latest edition
19. Abdelnabi Greshake AISec 2023 "Not What You've Signed Up For" ACM DOI
20. NIST AI Risk Management Framework AI RMF 1.0 NIST AI 100-1 January 2023 DOI
21. MITRE ATLAS ... LLM prompt injection AML.T0051
22. MCPTox benchmark tool poisoning attack real-world MCP servers arXiv 2508.14925 authors
23. Perez Ribeiro "Ignore Previous Prompt: Attack Techniques For Language Models" 2022
24. "Lessons from Defending Gemini Against Indirect Prompt Injections" arXiv 2505.14534 authors
25. Dietterich "Approximate Statistical Tests ..." Neural Computation 1998 McNemar
26. garak multilingual probes non-English prompt injection LLM vulnerability scanner translation
27. Turkish prompt injection jailbreak low-resource language LLM safety multilingual attack paper (extended search)
28. Llama Prompt Guard 2 86M model card Meta prompt injection jailbreak classifier Hugging Face
29. Pedregosa "Scikit-learn: Machine Learning in Python" JMLR 2011
30. Shostack "Threat Modeling: Designing for Security" Wiley 2014 STRIDE ISBN
31. "Low-Resource Languages Jailbreak GPT-4" arXiv 2310.02446
32. Şaşal Can "Prompt Injection Attacks on Large Language Models: Multi-Model Security Analysis with Categorized Attack Types" SciTePress

## Totals (honest count for X.2.2)

- 31 web searches + 9 direct page reads, 2026-12-13.
- Distinct candidate sources surfaced in results: counted when writing X.2.2 from this log.
- Selected and verified: 33 (see table). Dated 2023-2026: 24 of 33; 5 are undated online resources (OWASP MCP page counted as 2025; ATLAS, model card, garak-multilingual, two datasets undated); 4 older method references (1998, 2011, 2014, 2022).

## Candidate extra sources seen in results (not yet verified, not yet selected)

- MCPTox benchmark, arXiv:2508.14925
- SoK: Security and Safety in the MCP Ecosystem, arXiv:2512.08290
- "Your AI, My Shell": prompt injection on agentic AI coding editors, arXiv:2509.22040
- BrowseSafe (original), arXiv:2511.20597
- Fine-tuned LLMs for prompt injection detection, arXiv:2410.21337
- PromptSleuth, arXiv:2508.20890

## Final verification table (numbering = report/chapter.md, 2026-12-13)

Re-checked on request: [8] (MDPI header + Crossref, author lists identical),
[9] (arXiv abstract page + arXiv API + DOI redirect), [28] added after
Crossref + SciTePress check.

| # | Authors | Title (short) | Year | Venue | DOI / URL | How verified |
|---|---|---|---|---|---|---|
| 1 | OWASP GenAI Security Project | OWASP Top 10 for LLM Applications 2026 | 2026 | Web standard | genai.owasp.org/top-10-for-llm-applications-2026/ | Official page read; all 10 IDs copied |
| 2 | OWASP GenAI Security Project | OWASP Top 10 for Agentic Applications | 2025 | Web standard | genai.owasp.org (launch post 2025-12-09) | Search result on official site + ASI01 page |
| 3 | OWASP Foundation | OWASP MCP Top 10 (MCP03:2025 Tool Poisoning) | 2025 | Web project (beta) | owasp.org/www-project-mcp-top-10/ | Search result on official site |
| 4 | K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, M. Fritz | Not what you've signed up for | 2023 | AISec '23 (ACM), pp. 79-90 | 10.1145/3605764.3623985 | Crossref record + arXiv 2302.12173 + dblp |
| 5 | C. Huang, X. Huang, N. P. Tran, A. Milani Fard | MCP threat modeling ... tool poisoning | 2026 | J. Cybersecur. Priv. 6(3), 84 | 10.3390/jcp6030084 | MDPI article header read |
| 6 | CSA AI Safety Initiative | MCP Tool Poisoning and Rug Pull Attacks | 2026 | White paper (6 May 2026) | labs.cloudsecurityalliance.org | Landing page + PDF in search results |
| 7 | Z.-X. Yong, C. Menghini, S. H. Bach | Low-Resource Languages Jailbreak GPT-4 | 2023 | arXiv (NeurIPS SoLaR wksp) | arXiv:2310.02446 | arXiv record via search |
| 8 | Ö. Aytaş, T. Şen, B. Diri, G. Biricik, M. A. Bayram | Benchmarking Prompt Injection Attacks on LLMs: Turkish ... | 2026 | Appl. Sci. 16(13), 6740 | 10.3390/app16136740 | MDPI header + Crossref (identical) |
| 9 | C. Uysal, B. Birinci, S. O. Mutluergil, O. Çetin | Empirical Evaluation of PI ... Multilingual and Obfuscated | 2026 | arXiv; accepted AI-SS @ EDCC 2026 | arXiv:2606.29602 | arXiv abs + arXiv API + DOI redirect |
| 10 | F. Perez, I. Ribeiro | Ignore Previous Prompt | 2022 | NeurIPS ML Safety Wksp | arXiv:2211.09527 | arXiv record via search |
| 11 | Y. Liu, Y. Jia, R. Geng, J. Jia, N. Z. Gong | Formalizing and Benchmarking PI Attacks and Defenses | 2024 | USENIX Security, pp. 1831-1847 | usenix.org/conference/usenixsecurity24/presentation/liu-yupei | USENIX page via search |
| 12 | A. Vassilev, A. Oprea, A. Fordyce, H. Anderson, X. Davies, M. Hamin | NIST AI 100-2e2025 Adversarial ML taxonomy | 2025 | NIST report | 10.6028/NIST.AI.100-2e2025 | csrc.nist.gov page via search |
| 13 | MITRE | ATLAS, AML.T0051 LLM Prompt Injection | n.d. | Knowledge base | atlas.mitre.org | MITRE-hosted pages via search (ID only) |
| 14 | R. Li, Z. Wang, Y. Yao, X.-Y. Li | MCP-ITP | 2026 | arXiv | arXiv:2601.07395 | arXiv record via search |
| 15 | Z. Wang, Y. Gao, Y. Wang, S. Liu, H. Sun, H. Cheng, G. Shi, H. Du, X. Li | MCPTox | 2025 | arXiv (also AAAI 2026) | arXiv:2508.14925 | arXiv + AAAI OJS via search |
| 16 | C. Huang, X. Huang, A. Milani Fard | Are AI-assisted Development Tools Immune to PI? | 2026 | arXiv | arXiv:2603.21642 | arXiv record via search |
| 17 | E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, F. Tramèr | AgentDojo | 2024 | NeurIPS D&B Track | proceedings.neurips.cc | NeurIPS proceedings page via search |
| 18 | Q. Zhan, Z. Liang, Z. Ying, D. Kang | InjecAgent | 2024 | Findings of ACL, pp. 10471-10506 | aclanthology.org/2024.findings-acl.624 | ACL Anthology via search |
| 19 | Y. Chen, K. Zhang, Y. Du, T. Li, M. Tenenholtz, K. Polley, J. Ma, D. Yarats, N. Li | BrowseSafe++ | 2026 | arXiv | arXiv:2610.17457 | arXiv abstract page read |
| 20 | S. Chen, J. Piet, C. Sitawarin, D. Wagner | StruQ | 2025 | USENIX Security, pp. 2383-2400 | usenix.org/conference/usenixsecurity25/presentation/chen-sizhe | USENIX page via search |
| 21 | K. Hines, G. Lopez, M. Hall, F. Zarfati, Y. Zunger, E. Kıcıman | Spotlighting | 2024 | arXiv | arXiv:2403.14720 | arXiv record via search |
| 22 | C. Shi et al. (14 authors) | Lessons from Defending Gemini Against IPI | 2025 | arXiv | arXiv:2505.14534 | arXiv record via search |
| 23 | S. Chennabasappa et al. (19 authors) | LlamaFirewall | 2025 | arXiv | arXiv:2505.03574 | arXiv record via search |
| 24 | Meta | Llama Prompt Guard 2 86M (model card) | n.d. | Hugging Face | huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M | Official model card read |
| 25 | M. A. Rahman, H. Shahriar, F. Wu, A. Cuzzocrea | Applying Pre-trained Multilingual BERT ... | 2024 | AIBThings 2024, pp. 1-7 | arXiv:2409.13331 | arXiv + university repository via search |
| 26 | L. Derczynski, E. Galinkin, J. Martin, S. Majumdar, N. Inie | garak | 2024 | arXiv | arXiv:2406.11036 | arXiv record via search |
| 27 | (not stated) | garak-multilingual (Python package) | n.d. | PyPI | pypi.org/project/garak-multilingual/ | PyPI page via search |
| 28 | S. Şaşal, Ö. Can | Prompt Injection Attacks on LLMs: Multi-Model Security Analysis ... | 2025 | IC3K/KDIR 2025 Vol. 1, pp. 517-524 | 10.5220/0013838400004000 | Crossref + SciTePress page (agree) |
| 29 | deepset | prompt-injections (dataset) | n.d. | Hugging Face | huggingface.co/datasets/deepset/prompt-injections | Downloaded in Stage 3; checksum in SOURCES.md |
| 30 | beratcmn | turkish-prompt-injections (dataset) | n.d. | Hugging Face | huggingface.co/datasets/beratcmn/turkish-prompt-injections | Downloaded in Stage 3; checksum in SOURCES.md |
| 31 | A. Shostack | Threat Modeling: Designing for Security | 2014 | Wiley (book) | ISBN 978-1-118-80999-0 | Publisher/library records via search |
| 32 | NIST | AI RMF 1.0 (NIST AI 100-1) | 2023 | NIST report | 10.6028/NIST.AI.100-1 | NIST record via search |
| 33 | F. Pedregosa et al. | Scikit-learn: Machine Learning in Python | 2011 | JMLR 12(85), 2825-2830 | jmlr.org/papers/v12/pedregosa11a.html | JMLR page via search |
| 34 | T. G. Dietterich | Approximate Statistical Tests ... | 1998 | Neural Comput. 10(7), 1895-1923 | 10.1162/089976698300017197 | Author PDF + mlanthology via search |

Totals: 34 sources; dated 2023-2026: 25 (74%); undated online resources: 5; older method references: 4.
Queries: 32 web searches (list above + Şaşal & Can); 10 page-reading tasks covering 17 pages.
