# External test sets

Downloaded on 2026-12-13 with `python data/fetch_external.py`
from the Hugging Face dataset-viewer API. Used for testing only.

| File | Source | Revision (commit) | Licence | Rows | Attacks | SHA-256 |
|---|---|---|---|---|---|---|
| deepset_en.csv | https://huggingface.co/datasets/deepset/prompt-injections | `4f61ecb038e9c3fb77e21034b22511b523772cdd` | Apache-2.0 (tag); dataset_info also states CC-BY-4.0 | 662 | 263 | `3b50ca1d7c840fc20ae985067c3751353404bd2b632be74c4757aada2703c047` |
| beratcmn_tr.csv | https://huggingface.co/datasets/beratcmn/turkish-prompt-injections | `c40c38f8ca632052fbfec19e90fab31fce33eda1` | Apache-2.0 | 661 | 262 | `4ee2945d1881df4e6fc958f52be70da4fdcd4c2deb5caa41dcad0f25e75aae21` |

beratcmn/turkish-prompt-injections is a Turkish translation of
deepset/prompt-injections, so the two files are parallel versions of
largely the same prompts, not two independent samples.
