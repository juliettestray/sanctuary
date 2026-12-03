"""GMCP colours: the template rules (pure), the game's own channel colours, and the panes and window that use them."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import gmcpcolour as gc

# ---- templates
assert gc.part_labels("[{channel}] {name}: '{text}'") == ["[", "{channel}", "] ", "{name}", ": '", "{text}", "'"]
for bad in ("", "   ", "{a}{b}", "{}", "{a b}", "x{", "}x", "{a}" * 7 + "-", "a" * 200, "{a}-" * 9):
    try:
        gc.parse_template(bad)
    except ValueError as e:
        assert str(e), bad
    else:
        raise AssertionError(repr(bad))
assert gc.parse_template("Exits: {list}") == [("lit", "Exits: "), ("field", "list")]

# ---- the game's own channel lines, from src/act_comm.c, src/comm.c and src/const.h
rules = gc.default_rules()
line = "[OOC] Bob: 'Hello there'"
assert gc.colour_line(rules, "Chat", "ooc", line + "\n\r") == [
    ("[", 7), ("OOC", 3), ("] ", 7), ("Bob", 7), (": '", 7), ("Hello there", 6), ("'", 7)], "white brackets, brown OOC, white name and quotes, cyan message"
SOURCE = {"ooc": (3, 6), "immortal": (15, 11), "guide": (11, 10), "newbie": (11, 10), "pray": (10, 3), "stalk": (10, 2), "legends": (15, 6)}
assert [c for c, *_ in gc.GAME_CHANNELS] == list(SOURCE) and len(rules) == 7
for r in rules:
    pre, text = SOURCE[r["channel"]]
    assert r["colours"] == [7, pre, 7, 7, 7, text, 7] and r["pane"] == "Chat" and r["on"], r
assert gc.colour_line(rules, "Chat", "newbie", "[Newbie] Ann: 'help'")[5] == ("help", 10)
assert gc.colour_line(rules, "Chat", "ooc", "[OOC] Bob smiles") is None, "an emote does not fit the quoted shape"
assert gc.colour_line(rules, "Chat", "say", line) is None, "no rule for another channel"
assert gc.colour_line(rules, "Phone", "ooc", line) is None, "or another pane"
assert gc.colour_line(rules, "Chat", "ooc", "[OOC] " + "x" * 700 + ": 'y'") is None, "very long lines are left alone"
assert gc.colour_line(rules, "Chat", "ooc", "[OOC] A: 'it's: 'odd''")[5][0] == "it's: 'odd'", "the name ends at the first ': ' mark"
# rules in order, turning one off, any pane, any channel
mine = [{"name": "a", "on": False, "pane": "*", "channel": "", "template": "{x}", "colours": [1]},
        {"name": "b", "on": True, "pane": "*", "channel": "", "template": "Exits: {list}", "colours": [5, 6]}]
assert gc.colour_line(mine, "Here", "", "Exits: n e") == [("Exits: ", 5), ("n e", 6)], "the first rule is off"

# ---- what the settings file may hold
assert len(gc.clean_rules(None)) == 7 and gc.clean_rules([]) == [] and len(gc.clean_rules("junk")) == 7
c = gc.clean_rules([{"name": "  Mine \x07 ", "pane": "Nope", "channel": "OOC!", "template": "a {b}", "colours": [300, True, "x", 5]},
                    "junk", {"template": "{a}{b}"}, {"template": "z", "colours": [1, 2, 3]}])
assert len(c) == 2 and c[0] == {"name": "Mine", "on": True, "pane": "*", "channel": "ooc", "template": "a {b}", "colours": [None, None]}, c
assert c[1]["colours"] == [1] and c[1]["name"] == "Colour rule"
assert len(gc.clean_rules([{"template": "t%d" % i} for i in range(200)])) == gc.MAX_RULES
assert gc.clean_roles({"Cyan": 33, "bad": 999, "x": True, 5: 1, "warn": -1}) == {"cyan": 33}
assert gc.clean_roles("x") == {}
t0 = time.time()
for _ in range(50):
    gc.split_line({"template": "{a} {b} {c} {d} {e} {f}", "colours": []}, ("word " * 118).strip() + "!")
assert time.time() - t0 < 3, "a template with many fields stays fast on a long line"

# ---- the panes and the window
import sanctuary as sc
import colortools as ct
import gmcp
from sanctuary import Terminal, IAC, WILL, SB, SE
import tkinter as tk


def msg(text):
    return bytes([IAC, SB, 201]) + text.encode("utf-8").replace(b"\xff", b"\xff\xff") + bytes([IAC, SE])


home = tempfile.mkdtemp()
os.environ["USERPROFILE"] = os.environ["HOME"] = home
sc.SETTINGS_PATH = os.path.join(home, "s.json")
sc.user_skin_dir = lambda: os.path.join(tempfile.mkdtemp(), "none")
root = tk.Tk()
app = sc.App(root)
root.geometry("1200x720+20+20")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.01)


def find(widget, cls, text=None):
    out = []
    for w in widget.winfo_children():
        if isinstance(w, cls) and (text is None or w.cget("text") == text):
            out.append(w)
        out += find(w, cls, text)
    return out


def fg_at(pane, index):
    t = app._panes[pane.lower()]["text"]
    for name in t.tag_names(index):
        v = t.tag_cget(name, "foreground")
        if v:
            return v.lower()
    return None


pump(0.6)
assert not app.dos and len(app.cfg["gmcp_rules"]) == 7 and app.cfg["gmcp_roles"] == {}, "the game's own rules are there from the start"
app.cfg["gmcp"] = True
app.term = Terminal(want_mxp=True, want_gmcp=True)
app.session.connected = True
app._on_data(bytes([IAC, WILL, 201])); app.set_screen_reader(False); pump(0.2)
app._local("/gmcp layout")
app._on_data(msg('Room.Info {"num":1,"name":"a bedroom","exits":{"n":2}}'))
app._on_data(msg('Room.Players []')); app._on_data(msg('Room.Mobs []')); pump(0.4)
ansi = app.theme["ansi"]
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "ooc", "text": "[OOC] Bob: 'Hello there'\n\r"}))); pump(0.3)
text = app._panes["chat"]["text"].get("1.0", "end").strip()
assert text == "[OOC] Bob: 'Hello there'", repr(text)
assert [fg_at("Chat", "1.%d" % i) for i in (0, 1, 4, 6, 10, 13, 22, 23)] == \
    [ansi[7], ansi[3], ansi[7], ansi[7], ansi[7], ansi[6], ansi[6], ansi[7]], "brackets, OOC, name, quotes and message"
assert fg_at("Chat", "1.1") != ansi[14], "the OOC message is the game's plain cyan, not the bright one"
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "newbie", "text": "[Newbie] Ann: 'help me'"}))); pump(0.3)
assert fg_at("Chat", "2.1") == ansi[11] and fg_at("Chat", "2.19") == ansi[10], (fg_at("Chat", "2.1"), fg_at("Chat", "2.19"))
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "ooc", "text": "[OOC] Bob smiles"}))); pump(0.3)
assert fg_at("Chat", "3.2") == ansi[14], "a line no rule fits keeps its role colour"
# the rules can be changed, turned off, and the panes follow
rl = [dict(r) for r in app.cfg["gmcp_rules"]]
rl[0]["colours"] = [None, 33, None, 34, None, 35, None]
app._gc_save(rules=rl)
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "ooc", "text": "[OOC] Cy: 'yo'"}))); pump(0.3)
assert [fg_at("Chat", "4.%d" % i) for i in (1, 6, 12)] == [ct.XTERM[33], ct.XTERM[34], ct.XTERM[35]], "colours 16 and up are fixed"
app._gc_save(rules=[])
assert app.cfg["gmcp_rules"] == [] and not gc.clean_rules(app.cfg["gmcp_rules"])
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "ooc", "text": "[OOC] Dee: 'no rule'"}))); pump(0.3)
assert fg_at("Chat", "5.2") == ansi[14], "no rules: the role colour, as before"
# role colours
app._gc_save(roles={"cyan": 202})
assert app._gmcp_key("cyan")[0] == ct.XTERM[202] and app._gmcp_key("warn")[0] == ansi[11]
app._gc_save(roles={"cyan": 202, "warn": 1})
assert app._gmcp_key("warn")[0] == ansi[1], "0-15 follow the theme"
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "ooc", "text": "[OOC] Eve: 'x'"}))); pump(0.3)
assert fg_at("Chat", "6.2") == ct.XTERM[202]
app._gc_save(roles={})
assert app._gmcp_key("cyan")[0] == ansi[14]
app._gc_save(rules=gc.default_rules())
# the map is never coloured by line rules
assert "Map" not in gc.PANES
# phone texts go through the same door
app._gc_save(rules=[{"name": "t", "on": True, "pane": "Phone", "channel": "text", "template": "{when}: {msg}", "colours": [10, None, 12]}])
app._on_data(msg("Comm.Channel.Text " + json.dumps({"channel": "text", "text": "Bob: hi there"}))); pump(0.3)
assert app._panes["phone"]["text"].get("1.0", "end").strip() == "Bob: hi there"
assert fg_at("Phone", "1.0") == ansi[10] and fg_at("Phone", "1.6") == ansi[12]
app._gc_save(rules=gc.default_rules())

# ---- the window
win = app.open_gmcp_colours(); pump(0.4)
assert win.winfo_exists() and app.open_gmcp_colours() is win, "one window"
lb = win._rules_box
assert lb.size() == 7 and lb.get(0) == "[x] OOC channel, as in the game  (Chat, ooc)", lb.get(0)
roles_buttons = [b for b in find(win, tk.Button) if b.cget("text") in ("(its own)",)]
assert len(roles_buttons) == len(gmcp.ROLES) == 11
lb.selection_clear(0, "end"); find(win, tk.Button, "Delete")[0].invoke(); pump(0.1)   # nothing selected: nothing happens
assert lb.size() == 7
lb.selection_set(0); find(win, tk.Button, "Turn on / off")[0].invoke(); pump(0.2)
assert lb.get(0).startswith("[ ] ") and app.cfg["gmcp_rules"][0]["on"] is False
find(win, tk.Button, "Move down")[0].invoke(); pump(0.2)
assert app.cfg["gmcp_rules"][1]["channel"] == "ooc" and app.cfg["gmcp_rules"][0]["channel"] == "immortal"
find(win, tk.Button, "Delete")[0].invoke(); pump(0.2)
assert lb.size() == 6
find(win, tk.Button, "The game's colours")[0].invoke(); pump(0.2)
assert lb.size() == 7 and app.cfg["gmcp_rules"] == gc.default_rules()
# Add...: the rule window shows each part and a live sample
before = set(win.winfo_children())
find(win, tk.Button, "Add...")[0].invoke(); pump(0.4)
rw = [w for w in win.winfo_children() if w not in before and isinstance(w, tk.Toplevel)][0]
assert rw.title() == "Colour rule"
entries = find(rw, tk.Entry)
tpl = entries[2]                                                            # name, channel, template, sample
tpl.delete(0, "end"); tpl.insert(0, "Exits: {list}"); pump(0.3)
assert len([b for b in find(rw, tk.Button) if b.cget("text") == "Default"]) == 2, "one colour button for each part"
tpl.delete(0, "end"); tpl.insert(0, "{a}{b}"); pump(0.3)
assert any("between" in l.cget("text") for l in find(rw, tk.Label)), "a bad template says why"
tpl.delete(0, "end"); tpl.insert(0, "Exits: {list}"); pump(0.3)
find(rw, tk.Button, "Save")[0].invoke(); pump(0.4)
assert lb.size() == 8 and app.cfg["gmcp_rules"][-1]["template"] == "Exits: {list}" and app.cfg["gmcp_rules"][-1]["colours"] == [None, None]
win.destroy(); app._gc_win = None
root.destroy()
print("gmcp colour tests OK")
