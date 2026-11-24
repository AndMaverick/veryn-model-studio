"""Renderer 8: renderer7 plus one capability fix. A hero that asks for an image on a variant that cannot draw one (poster, band, banner) is drawn as a scene hero, so the model's art decision is honored instead of silently dropped."""
import copy
import email_renderer7 as R7
from email_renderer7 import *  # noqa
import email_renderer6 as R6
_prev = R6.NEW["hero"]
UPGRADE = ("poster", "band", "banner")
def s_hero8(c, s):
    if s.get("image") and s.get("variant") in UPGRADE:
        s = copy.deepcopy(s); s["variant"] = "scene"; s.setdefault("image", {}); s["image"].setdefault("shape", "plain")
        if s["image"].get("shape") in (None, ""): s["image"]["shape"] = "plain"
    return _prev(c, s)
R6.NEW["hero"] = s_hero8
try:
    import email_renderer5 as R5; R5.RENDER["hero"] = s_hero8
except Exception: pass
render8 = R6.render6
