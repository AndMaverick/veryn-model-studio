"""v10: same words as v9_design, reordered so the fixed instructions come first and the brief comes last. This lets the fixed prefix be cached at inference (prefill once)."""
import prompting9 as P9

PROMPT_VERSION = "v10_prefix"


def reorder(u):
    i = u.index("\nBRIEF\n"); j = u.index("Campaign patterns"); k = u.index("Return ONLY one JSON object")
    head, brief, mid, tail = u[:i], u[i + 1:j].rstrip(), u[j:k].rstrip(), u[k:].rstrip()
    return head + "\n\n" + mid + "\n\n" + tail + "\n\n" + brief + "\n\nWrite the JSON object for the BRIEF above."


def build_prompt(b, condition, example=False):
    return reorder(P9.build_prompt(b, condition, example))
