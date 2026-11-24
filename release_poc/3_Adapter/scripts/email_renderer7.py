"""Renderer 7: renderer6 + hero scale and em_style."""
import email_renderer6 as R6
from email_renderer6 import *  # noqa
import email_renderer5 as R
_H6 = R6.H
_S7 = {"scale": "standard", "em_style": "italic", "variant": "text"}


def H7(c, text, size, color, align="left", mb=10, weight="bold", cls="h"):
    if cls == "h1":
        if _S7["scale"] == "display":
            f = 1.2 if _S7["variant"] == "split" else 1.5
            size = int(size * f)
            out = _H6(c, text, size, color, align, mb, weight, cls)
            out = out.replace("line-height:1.2;", "line-height:1.04;letter-spacing:-1px;", 1)
        else:
            out = _H6(c, text, size, color, align, mb, weight, cls)
        st = _S7["em_style"]
        if st in ("underline", "color") and "font-style:italic;color:" in out:
            out = out.replace("font-style:italic;color:", "font-style:normal;text-decoration:underline;color:" if st == "underline" else "font-style:normal;color:", 1)
        return out
    return _H6(c, text, size, color, align, mb, weight, cls)


R.H = H7
R6.H = H7
_s_hero6 = R.s_hero if False else None
_old_NEW_hero = R6.NEW["hero"]


def s_hero7(c, s):
    _S7.update(scale=s.get("scale") or "standard", em_style=s.get("em_style") or "italic", variant=s.get("variant") or "text")
    try:
        return _old_NEW_hero(c, s)
    finally:
        _S7.update(scale="standard", em_style="italic")


R6.NEW["hero"] = s_hero7
R.RENDER["hero"] = s_hero7 if hasattr(R, "RENDER") else None
render6 = R6.render6
render7 = R6.render6
