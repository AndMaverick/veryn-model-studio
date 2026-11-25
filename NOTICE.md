# Attribution and third party components

**Veryn Model Studio** (the code in `studio/`, `web/`, `launch/`, `scripts/`, `tests/`, `docs/`) was written by Andrew Quillen for AndMaverick LLC under the engagement with Veryn Corporation. Rights in it are governed by the written agreement between those parties; see [LICENSE](LICENSE).

**`release_poc/`** is the original delivered technical package (documents, datasets, evaluation suite, adapter and scripts), included unmodified as an immutable record. Its own `NOTICE.txt` and `README.txt` apply.

Third party components, used as published and not redistributed in this repository except where noted:

| Component | Use | Where it comes from |
|---|---|---|
| Ministral-3-3B-Instruct-2512, 4-bit MLX conversion | Base model | `mlx-community/Ministral-3-3B-Instruct-2512-4bit` on Hugging Face, pinned to revision `a962dcb09eee4169c890e544c9eb938f1113fdee`. Downloaded at first launch, never stored in this repository. The model's license terms are on its model card at that revision; check them before any redistribution. |
| MLX and mlx-lm | Local inference on Apple silicon | PyPI, versions pinned in `requirements.txt` |
| Other Python packages | See `requirements.txt` | PyPI |

The LoRA adapter in `release_poc/3_Adapter/adapters/` is part of the delivered work.

Full list of third party licenses: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
