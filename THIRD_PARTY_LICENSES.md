# Third party software and model licenses

Studio's own code is covered by the notice in [LICENSE](LICENSE). Everything below is third party, installed or downloaded on the user's own computer at first launch and not stored in this repository. Each keeps its own license. Licenses were read from each package's published metadata on PyPI (version pinned in `requirements.txt`); the full license texts ship inside each installed package.

## Base model

| Component | License | Notes |
|---|---|---|
| Ministral 3 3B Instruct 2512 (Mistral AI) | Apache License 2.0 | Stated on Mistral's own model card for `mistralai/Ministral-3-3B-Instruct-2512-BF16`. Studio uses the 4-bit MLX conversion `mlx-community/Ministral-3-3B-Instruct-2512-4bit` at pinned revision `a962dcb09eee4169c890e544c9eb938f1113fdee`. The conversion's own model card was not independently re-read for this file; confirm it before redistributing the model weights. Apache 2.0 requires keeping the license and notices if the weights are redistributed. Studio downloads them from Hugging Face on the user's machine and does not redistribute them. |
| LoRA adapter `V20_r16_s8_l16_lr1e5_it600_prefix_v20` | See [LICENSE](LICENSE) | Derived from the base model by training. Ownership and terms are governed by the written agreement between the parties, not by this repository. |

## Python packages (pinned in requirements.txt)

| Package | Version | License (as published on PyPI) |
|---|---|---|
| annotated-doc | 0.0.7 | MIT |
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| click | 8.5.1 | BSD-3-Clause |
| filelock | 4.2.12 | MIT |
| fsspec | 2026.9.0 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| hf-xet | 1.8.0 | Apache-2.0 |
| httpcore2 | 2.16.2 | BSD-3-Clause |
| httpx2 | 2.16.2 | BSD-3-Clause |
| huggingface-hub | 2.4.0 | Apache-2.0 |
| idna | 3.20 | BSD-3-Clause |
| jinja2 | 3.1.6 | BSD License |
| markdown-it-py | 4.3.0 | MIT License |
| markupsafe | 3.0.4 | BSD-3-Clause |
| mdurl | 0.1.2 | MIT License |
| mlx | 0.32.4 | MIT |
| mlx-lm | 0.32.2 | MIT |
| mlx-metal | 0.32.4 | MIT |
| numpy | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause |
| pillow | 13.0.0 | MIT-CMU |
| protobuf | 7.36.2 | 3-Clause BSD License |
| pydantic | 2.14.4 | MIT |
| pydantic-core | 2.50.5 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| pyyaml | 6.0.3 | MIT |
| regex | 2026.11.19 | Apache-2.0 AND CNRI-Python |
| rich | 15.0.0 | MIT |
| safetensors | 0.8.0 | Apache Software License |
| sentencepiece | 0.2.3 | Apache-2.0 |
| shellingham | 1.5.4 | ISC License |
| tokenizers | 0.23.3 | Apache Software License |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |
| transformers | 5.23.0 | Apache 2.0 License |
| truststore | 0.10.5 | MIT |
| typer | 0.29.2 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 |
| typing-inspection | 0.4.5 | MIT |

## Attribution

Apple, Apple silicon, macOS, Safari and Finder are trademarks of Apple Inc. Hugging Face is a trademark of Hugging Face, Inc. Mistral and Ministral are trademarks of Mistral AI. Salesforce and Dreamforce are trademarks of Salesforce, Inc.; the Dreamforce comparison in `docs/dreamforce/` uses public event facts supplied in a campaign brief for evaluation only, and no Salesforce material is part of the software.

Studio itself makes no network calls except the first launch downloads (uv, Python packages, base model). Optional external model connections are off by default.
