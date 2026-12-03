"""Colour rules for the text in the GMCP panes (stdlib only, no GUI).

The game strips colour from everything it sends over GMCP, so the client colours the panes itself. A rule says how one
kind of line is coloured: a template written like the line, `[{channel}] {name}: '{text}'`, where each `{...}` matches
any text and everything else must be there as written, and one colour for each part of it (the literal pieces and the
fields). A colour is a number from 0 to 255: 0-15 are the terminal's sixteen colours (they follow the theme, as they do
in the game), 16-255 are fixed. None leaves a part in the pane's normal colour.

The ready-made rules are the game's own: the channel lines (`[OOC] Name: 'message'`) in the colours the game gives them
(src/act_comm.c global_channel, src/comm.c color(), src/const.h)."""
import re

PANES = ("Chat", "Phone", "Damage", "Here", "Scan", "Allies", "Sky")      # the Map is coloured cell by cell, not by line
ANY = "*"
MAX_RULES = 60
MAX_TEMPLATE = 160
MAX_PARTS = 16
MAX_FIELDS = 6
MAX_LINE = 600                                   # longer lines are left to the pane's own colours

_FIELD = re.compile(r"(\{[^{}]*\})")
_FIELD_NAME = re.compile(r"\{[A-Za-z0-9_]{1,20}\}")


def parse_template(template):
    """[('lit', text) or ('field', name)] for a template; raises ValueError with a sentence for the person."""
    template = str(template or "")
    if not template.strip():
        raise ValueError("Write the line as it looks, with {name} where the text changes.")
    if len(template) > MAX_TEMPLATE:
        raise ValueError("That template is too long (at most %d characters)." % MAX_TEMPLATE)
    parts = []
    for piece in _FIELD.split(template):
        if not piece:
            continue
        if piece.startswith("{") or piece.endswith("}") or "{" in piece or "}" in piece:
            if not _FIELD_NAME.fullmatch(piece):
                raise ValueError("'%s' is not a field: use a word in braces, like {name}." % piece[:20])
            if parts and parts[-1][0] == "field":
                raise ValueError("Two fields need some text between them.")
            parts.append(("field", piece[1:-1]))
        else:
            parts.append(("lit", piece))
    if len(parts) > MAX_PARTS:
        raise ValueError("A template can have at most %d parts." % MAX_PARTS)
    if sum(1 for k, _v in parts if k == "field") > MAX_FIELDS:
        raise ValueError("A template can have at most %d fields." % MAX_FIELDS)
    return parts


_compiled = {}


def _compile(template):
    """(compiled regex with one group per part, parts) or None when the template is no good."""
    hit = _compiled.get(template)
    if hit is not None or template in _compiled:
        return hit
    try:
        parts = parse_template(template)
        rx = re.compile("".join("(%s)" % (re.escape(v) if k == "lit" else ".*?") for k, v in parts), re.S)
        hit = (rx, parts)
    except (ValueError, re.error):
        hit = None
    if len(_compiled) > 200:
        _compiled.clear()
    _compiled[template] = hit
    return hit


def part_labels(template):
    """What each part shows in the editor: the text itself, or {name} for a field."""
    return [("{%s}" % v) if k == "field" else v for k, v in parse_template(template)]


def split_line(rule, text):
    """[(piece, colour or None)] covering `text` when the rule's template fits the whole line, else None."""
    c = _compile(rule.get("template", ""))
    if c is None or not isinstance(text, str) or len(text) > MAX_LINE:
        return None
    m = c[0].fullmatch(text.rstrip("\r\n"))
    if not m:
        return None
    cols = list(rule.get("colours") or [])
    return [(m.group(i + 1), cols[i] if i < len(cols) else None) for i in range(len(c[1])) if m.group(i + 1)]


def applies(rule, pane, channel):
    if not rule.get("on", True):
        return False
    if rule.get("pane", ANY) not in (ANY, pane):
        return False
    want = rule.get("channel", "")
    return not want or want == str(channel or "").lower()


def colour_line(rules, pane, channel, text):
    """The first rule that fits this line: [(piece, colour or None)], or None when no rule does."""
    for rule in rules or ():
        if applies(rule, pane, channel):
            out = split_line(rule, text)
            if out is not None:
                return out
    return None


# ---------------------------------------------------------------- checking what the settings file holds
def _colour(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 255 else None


def clean_rule(d):
    """One rule from the settings file, or None when it cannot be used."""
    if not isinstance(d, dict):
        return None
    tpl = d.get("template")
    try:
        parts = parse_template(tpl)
    except ValueError:
        return None
    name = " ".join("".join(c for c in str(d.get("name") or "") if c.isprintable()).split())[:40] or "Colour rule"
    pane = d.get("pane") if d.get("pane") in PANES + (ANY,) else ANY
    channel = re.sub(r"[^a-z0-9_]", "", str(d.get("channel") or "").lower())[:20]
    cols = d.get("colours") if isinstance(d.get("colours"), list) else []
    cols = [_colour(c) for c in cols[:len(parts)]]
    cols += [None] * (len(parts) - len(cols))
    return {"name": name, "on": d.get("on", True) is not False, "pane": pane, "channel": channel,
            "template": tpl, "colours": cols}


def clean_rules(raw):
    """The saved rules, cleaned. Nothing saved yet (None) gives the game's own rules; a list that is empty stays empty."""
    if raw is None:
        return default_rules()
    if not isinstance(raw, list):
        return default_rules()
    out = []
    for d in raw[:MAX_RULES * 2]:
        r = clean_rule(d)
        if r is not None:
            out.append(r)
        if len(out) >= MAX_RULES:
            break
    return out


def clean_roles(raw):
    """{role: colour} for the roles the person recoloured (a colour of 0-255 each); anything else is dropped."""
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(k, str) and _colour(v) is not None and len(out) < 40:
                out[k.lower()[:20]] = v
    return out


# ---------------------------------------------------------------- the game's own colours
BASE = 7                                         # the game's CLEAR: ESC[0;37m, plain white
# (channel, name shown in the brackets, colour of that name, colour of the message): from gchan_table in global_channel(),
# with the colour letters read through color(): y = C_YELLOW 3, c = C_CYAN 6, W = C_B_WHITE 15, Y = C_B_YELLOW 11,
# G = C_B_GREEN 10, g = C_GREEN 2. The letters e (guide, newbie) and E (pray) are each player's own choice in the game;
# these are what a new character starts with (bright green, and yellow).
GAME_CHANNELS = (
    ("ooc", "OOC", 3, 6),
    ("immortal", "Immortal", 15, 11),
    ("guide", "Guide", 11, 10),
    ("newbie", "Newbie", 11, 10),
    ("pray", "Pray", 10, 3),
    ("stalk", "STalk", 10, 2),
    ("legends", "Legends", 15, 6),
)
CHANNEL_TEMPLATE = "[{channel}] {name}: '{text}'"


def default_rules():
    """The game's channel lines: white brackets, name and quotes, the channel's name and message in its own colours."""
    rules = []
    for chan, label, pre, text in GAME_CHANNELS:
        rules.append({"name": "%s channel, as in the game" % label, "on": True, "pane": "Chat", "channel": chan,
                      "template": CHANNEL_TEMPLATE, "colours": [BASE, pre, BASE, BASE, BASE, text, BASE]})
    return rules
