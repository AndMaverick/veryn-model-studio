"""v11: v10 layout (fixed instructions first, brief last) with required details given as tags R1.. that the model writes as {R1}."""
import prompting10 as P10, prompting9 as P9

PROMPT_VERSION = "v11_tags"
OLD_RULE = '- Every item under "Required details" must appear in the email exactly as written.'
NEW_RULE = '- Every item under "Required details" must appear in the email. Write its tag in braces, for example {R1}: the tag is replaced by the exact text, so never retype a required detail.'


def retag(u, b):
    req = b.get("must_include", [])
    old = "Required details (must appear exactly as written):\n" + "\n".join(f"- {x}" for x in req)
    new = "Required details (each has a tag; write the tag where the detail belongs):\n" + "\n".join(f"- R{i + 1} = {x}" for i, x in enumerate(req))
    assert old in u and OLD_RULE in u
    return u.replace(old, new).replace(OLD_RULE, NEW_RULE)


def build_prompt(b, condition, example=False):
    return retag(P10.build_prompt(b, condition, example), b)
