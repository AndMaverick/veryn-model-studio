"""Spec11 = spec10 plus required-detail tags. The prompt lists the brief's required details as R1, R2, ...; the model writes {R1} where a detail belongs and
the exact text is inserted from the brief before validation. The model never has to retype a required value. Tags that do not map to a detail are removed."""
import re
import email_spec10 as S10
from email_spec10 import *  # noqa

TAG = re.compile(r"\{R(\d+)\}")
SKIP = {"id", "pattern", "type", "variant", "art", "shape", "side", "edge", "kind", "tone", "bg", "em_style", "scale", "primary", "accent", "page", "surface", "font", "density", "corners", "button", "align", "link"}


def expand(spec, brief):
    req = brief.get("must_include", [])

    def rep(m):
        i = int(m.group(1)) - 1
        return req[i] if 0 <= i < len(req) else ""

    def walk(o, key=None):
        if isinstance(o, dict): return {k: walk(v, k) for k, v in o.items()}
        if isinstance(o, list): return [walk(x, key) for x in o]
        if isinstance(o, str) and key not in SKIP and "{R" in o: return re.sub(r"\s{2,}", " ", TAG.sub(rep, o)).strip()
        return o
    return walk(spec)


def tag(spec, brief):
    """Inverse used to build training data: replace whole exact occurrences of each required detail by its tag (longest first)."""
    req = brief.get("must_include", [])
    order = sorted(range(len(req)), key=lambda i: -len(req[i]))

    def walk(o, key=None):
        if isinstance(o, dict): return {k: walk(v, k) for k, v in o.items()}
        if isinstance(o, list): return [walk(x, key) for x in o]
        if isinstance(o, str) and key not in SKIP:
            for i in order:
                o = re.sub(r"(?<!\w)" + re.escape(req[i]) + r"(?!\w)", "{R%d}" % (i + 1), o)
            return o
        return o
    return walk(spec)


def normalize(spec, brief=None):
    if brief is not None and isinstance(spec, dict): spec = expand(spec, brief)
    return S10.normalize(spec, brief)
