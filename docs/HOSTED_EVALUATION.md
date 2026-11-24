# Hosted evaluation: investigation note (nothing provisioned)

Goal: let a reviewer such as James run evaluations without a local Apple silicon Mac.

What the code already supports with no new cost: the same engine runs behind a local API, and an OpenAI compatible endpoint can be configured as an external model so that the identical prompt, validators and retry loop are applied to a hosted model. That covers comparing hosted models. It does not host the specialized model itself.

Options for hosting the specialized model (none was set up or paid for):
1. **A Mac that stays on** (a Mac mini or the existing laptop) running Studio, reached over a private network such as a VPN or tunnel with its own authentication. Cheapest, same code and same numbers, but it must never be exposed without authentication.
2. **A rented Apple silicon machine** (hourly or monthly Mac cloud instances). Same code, recurring cost.
3. **Convert the adapter for a GPU stack** (for example merge the LoRA into the base model and serve it with a GPU inference server). This is a conversion project, produces a different runtime than the one that generated the research numbers, and would need its own reproduction of the 44 brief benchmark. Recurring cost.

Recommendation: option 1 for a first reviewer, with the benchmark rerun on that machine. None of this is built; decide after seeing how Veryn wants to use it. No accounts were created and no spend was incurred.
