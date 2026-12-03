"""GMCP colours in the DOS look: the lists, the palette and the rule form."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sanctuary as sc
import gmcpcolour as gc
import dosui
import dosgrad
import tkinter as tk

home = tempfile.mkdtemp()
os.environ["USERPROFILE"] = os.environ["HOME"] = home
sc.SETTINGS_PATH = os.path.join(home, "s.json")
sc.user_skin_dir = lambda: os.path.join(tempfile.mkdtemp(), "none")
json.dump({"ui_mode": "dos"}, open(sc.SETTINGS_PATH, "w"))
root = tk.Tk()
app = sc.App(root)
root.geometry("1200x720+10+10")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.01)


def key(w, ks):
    w.event_generate("<%s>" % ks); pump(0.35)


def overlay():
    return app._overlay if app._overlay_open() else None


def labels():
    m = overlay(); assert isinstance(m, dosui.DosMenu), type(m)
    return [it["label"] if it else None for it in m._items]


def menu_pick(label):
    names = labels()
    overlay().select(names.index(next(n for n in names if n and n.startswith(label)))); pump(0.1)
    key(overlay(), "Return")


def focus_field(d, k):
    i = [f["key"] for f in d._fields].index(k)
    d._set_focus(d._stops.index(("field", i))); pump(0.1)


pump(0.8)
assert app.dos and len(app.cfg["gmcp_rules"]) == 7
app.open_gmcp_colours(); pump(0.4)
names = labels()
assert names[0] == "Role colours..." and names[1] == "[x] OOC channel, as in the game  (Chat, ooc)" and names[-3:] == [
    "Add a rule...", "Use the game's colours", "Done"], names

# role colours: pick one with the palette, then put it back
menu_pick("Role colours"); pump(0.3)
assert any(n and n.startswith("cyan") for n in labels()) and labels()[-1] == "Back"
menu_pick("cyan"); pump(0.3)
assert labels() == ["Pick a colour...", "Back to its own colour"]
menu_pick("Pick a colour"); pump(0.4)
pal = overlay(); assert isinstance(pal, dosgrad.DosPalette) and pal._current == 7
key(pal, "Right"); key(pal, "Return"); pump(0.4)
assert app.cfg["gmcp_roles"] == {"cyan": 8}, app.cfg["gmcp_roles"]
assert app._gmcp_key("cyan")[0] == app.theme["ansi"][8]
assert any(n and n.startswith("cyan") and "terminal colour 8" in n for n in labels()), "the list shows the new colour"
menu_pick("cyan"); menu_pick("Back to its own"); pump(0.4)
assert app.cfg["gmcp_roles"] == {} and app._gmcp_key("cyan")[0] == app.theme["ansi"][14]
menu_pick("cyan"); menu_pick("Pick a colour"); pal = overlay(); key(pal, "Escape"); pump(0.4)
assert app.cfg["gmcp_roles"] == {} and isinstance(overlay(), dosui.DosMenu), "Esc in the palette changes nothing"
menu_pick("Back"); pump(0.4)
assert labels()[0] == "Role colours..."

# a rule as a form
menu_pick("[x] OOC"); pump(0.5)
d = overlay(); assert isinstance(d, dosui.DosDialog) and d._title == "Colour rule"
assert [f["key"] for f in d._fields] == ["name", "pane", "channel", "template", "colours", "on"]
assert d._fields[3]["entry"].get() == "[{channel}] {name}: '{text}'" and d._fields[4]["value"] == "7 parts"
focus_field(d, "colours"); key(d, "Return"); pump(0.4)
parts = labels()
assert len(parts) == 8 and parts[0].startswith("[ ") and "{name}" in parts[3] and parts[-1] == "Done", parts
menu_pick("{name}"); menu_pick("Pick a colour"); pump(0.4)
pal = overlay(); assert isinstance(pal, dosgrad.DosPalette) and pal._current == 7
key(pal, "Right"); key(pal, "Return"); pump(0.4)
assert "colour 8" in labels()[3] or "terminal colour 8" in labels()[3], labels()[3]
menu_pick("Done"); pump(0.5)
d = overlay(); assert isinstance(d, dosui.DosDialog) and d._title == "Colour rule"
d._press(0); pump(0.5)
assert app.cfg["gmcp_rules"][0]["colours"] == [7, 3, 7, 8, 7, 6, 7], app.cfg["gmcp_rules"][0]
assert isinstance(overlay(), dosui.DosMenu)

# a new rule: a bad template says why, a good one is kept
menu_pick("Add a rule"); pump(0.5)
d = overlay(); e = d._fields[3]["entry"]
e.delete(0, "end"); e.insert(0, "{a}{b}"); d._press(0); pump(0.5)
d = overlay(); assert isinstance(d, dosui.DosDialog) and "between" in d._message and len(app.cfg["gmcp_rules"]) == 7
e = d._fields[3]["entry"]; e.delete(0, "end"); e.insert(0, "Exits: {list}")
d._fields[0]["entry"].delete(0, "end"); d._fields[0]["entry"].insert(0, "Exit line")
d._press(0); pump(0.5)
assert len(app.cfg["gmcp_rules"]) == 8 and app.cfg["gmcp_rules"][-1]["name"] == "Exit line" and app.cfg["gmcp_rules"][-1]["colours"] == [None, None]
assert labels()[-4].startswith("[x] Exit line") and labels()[-4].endswith("(Chat)"), labels()[-4]

# delete it, and the game's own set comes back on request
menu_pick("[x] Exit line"); pump(0.5)
overlay()._press(1); pump(0.5)
assert len(app.cfg["gmcp_rules"]) == 7 and isinstance(overlay(), dosui.DosMenu)
app._gc_save(rules=[])
app.dos_close_overlay(); app.open_gmcp_colours(); pump(0.4)
assert labels() == ["Role colours...", "Add a rule...", "Use the game's colours", "Done"]
menu_pick("Use the game's"); pump(0.5)
assert app.cfg["gmcp_rules"] == gc.default_rules() and isinstance(overlay(), dosui.DosMenu)
menu_pick("Done"); pump(0.3)
assert not app._overlay_open()
root.destroy()
print("gmcp colour dos tests OK")
