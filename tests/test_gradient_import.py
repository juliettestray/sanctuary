"""Importing the exports of patorjk's gradient maker and colors.haven.cat, keeping any number of saved patterns, choosing
which of them the menus list, and the full text editor behind the Text line of the DOS gradient maker."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sanctuary as sc
import colortools as ct
import dosui
import dosgrad
import tkinter as tk

# ---- the reader (no window needed)
PATORJK = {"__local_Bruising": {"name": "Bruising", "author": "Me", "colors": ["#7da585", "#904064", "#e10c79"]},
           "__local_Plain": {"colors": ["#ff0000", "#00ff00"]},
           "__local_Broken": {"name": "Broken", "colors": ["#ff0000", "nonsense"]}}
src = ct.parse_gradient_export(json.dumps(PATORJK))
assert src["source"] == "patorjk" and [n for n, _c in src["items"]] == ["Bruising", "Plain"], src
assert src["bad"] == 1 and src["items"][1][1] == [196, 46], src["items"]

HAVEN = {"__New Profile__": {"nonDeletable": True, "h": [{"angle": 88, "sat": 0.8, "val": 1}], "v": []},
         "Warm": {"h": [{"angle": 0, "sat": 1, "val": 1}, {"angle": 120, "sat": 1, "val": 1}], "v": []},
         "Down": {"h": [{"angle": 240, "sat": 1, "val": 1}], "v": [{"angle": 0, "sat": 1, "val": 1}]},
         "OnlyV": {"h": [], "v": [{"angle": 0, "sat": 0, "val": 1}]},
         "Nothing": {"h": [], "v": []},
         "Long": {"h": [{"angle": i * 9, "sat": 1, "val": 1} for i in range(40)], "v": []},
         "BadNum": {"h": [{"angle": "x", "sat": 1, "val": 1}], "v": []}}
hv = ct.parse_gradient_export(json.dumps(HAVEN))
names = [n for n, _c in hv["items"]]
assert hv["source"] == "haven.cat" and names == ["Warm", "Down", "OnlyV", "Long"], names
assert dict(hv["items"])["Warm"] == [196, 46], dict(hv["items"])["Warm"]
assert len(dict(hv["items"])["Long"]) == 32 and hv["thinned"] == 1 and hv["vertical"] == 1 and hv["bad"] == 2, hv
for bad in ("not json", "[]", "{}", '{"a": {"x": 1}}', '{"a": 5}'):
    try:
        ct.parse_gradient_export(bad)
    except ValueError as e:
        assert str(e)
    else:
        raise AssertionError(bad)
tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "grad.json")
open(path, "w", encoding="utf-8-sig").write(json.dumps(PATORJK))
assert ct.read_gradient_file('"%s"' % path)["source"] == "patorjk", "quotes round a pasted path are fine"
for nope in (os.path.join(tmp, "missing.json"), tmp):
    try:
        ct.read_gradient_file(nope)
    except ValueError as e:
        assert "cannot" in str(e), e
    else:
        raise AssertionError(nope)

# ---- the saved list: any number, switched on and off
big = [{"name": "p%d" % i, "colours": [i % 200 + 16], "shown": False} for i in range(300)]
sv = ct.validate_saved(big)
assert len(sv) == 300 and all(s.get("shown") is False for s in sv), "no longer cut at 60, and 'shown' survives"
assert ct.validate_saved([{"name": "a", "colours": [1], "shown": True}]) == [{"name": "a", "colours": [1]}]
assert ct.menu_pattern_names(sv) == list(ct.PRESETS), "switched-off patterns are not in the menus"
assert ct.find_pattern("P7", sv) == [23], "but they still work by name"
on = ct.set_shown(sv, ["p1", "P2"])
assert [s["name"] for s in on if ct.is_shown(s)] == ["p1", "p2"] and ct.menu_pattern_names(on)[-2:] == ["p1", "p2"]
assert on[1]["colours"] == [17] and "shown" not in on[1] and ct.validate_saved(on) == on
saved, added, same, full = ct.add_patterns([], [("Fire", ct.PRESETS["Fire"]), ("Ocean", [1, 2]), ("New", [3]), ("New", [3]), ("New", [4])])
assert added == ["Ocean (2)", "New", "New (2)"] and same == 2 and full == 0, (added, same)
assert all(s["shown"] is False for s in saved) and saved[0]["colours"] == [1, 2]
assert ct.unique_name("x" * 40, {"x" * 30}) == "x" * 26 + " (2)" and len(ct.unique_name("y" * 40, {"y" * 30})) == 30
assert "shown" not in ct.add_patterns([], [("A", [1])], shown=True)[0][0]
full_list = [{"name": "s%d" % i, "colours": [1]} for i in range(ct.MAX_SAVED)]
_o, a2, s2, f2 = ct.add_patterns(full_list, [("extra", [2])])
assert a2 == [] and f2 == 1 and len(_o) == ct.MAX_SAVED, "a full list says so and drops nothing it has"
msg = ct.import_report(hv, ["a", "b"], 1, 0)
assert msg.startswith("Imported 2 patterns from haven.cat") and "1 already here" in msg and "vertical" in msg, msg

# ---- in the DOS look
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


def focus_ed(d, kind, what=None):
    d._set_focus(d._order.index((kind, what))); pump(0.1)


def menu_labels():
    m = overlay(); assert isinstance(m, dosui.DosMenu), type(m)
    return [it["label"] if it else None for it in m._items]


def menu_pick(label):
    names = menu_labels()
    overlay().select(names.index(next(n for n in names if n and n.startswith(label)))); pump(0.1)
    key(overlay(), "Return")


pump(0.8)
assert app.dos
open(path, "w", encoding="utf-8").write(json.dumps({"__local_Bruising": PATORJK["__local_Bruising"],
                                                    "__local_Plain": PATORJK["__local_Plain"]}))
ok, m, added = app.import_pattern_file(path)
assert ok and added == ["Bruising", "Plain"] and "Imported 2 patterns from patorjk" in m, (ok, m, added)
assert [g["name"] for g in app.cfg["gradients"]] == ["Bruising", "Plain"] and all(g.get("shown") is False for g in app.cfg["gradients"])
assert app._pattern_colours("bruising") == app.cfg["gradients"][0]["colours"], "a hidden pattern still works by name"
ok, m, added = app.import_pattern_file(path)
assert ok and added == [] and "2 already here" in m, m
ok, m, added = app.import_pattern_file(os.path.join(tmp, "nothing.json"))
assert not ok and "cannot find" in m and len(app.cfg["gradients"]) == 2

app._grad_state = {"pattern": "Fire", "mode": "stretch", "text": "", "prefix": "", "smooth": True}
d = app.open_gradient(); pump(0.4)
focus_ed(d, "pick", "pattern"); key(d, "Return")
labels = menu_labels()
assert "Bruising" not in labels and "Fire" in labels, "imported patterns stay out of the menu until chosen"
assert "Import from a file..." in labels and "Choose which show..." in labels and "Delete one of mine..." in labels
menu_pick("Choose which show"); pump(0.4)
assert menu_labels()[:3] == ["Tick them one by one...", "Show all of mine", "Hide all of mine"]
menu_pick("Show all"); pump(0.5)
assert not any(g.get("shown") is False for g in app.cfg["gradients"]) and isinstance(overlay(), dosgrad.DosGradientEditor)
d = overlay(); focus_ed(d, "pick", "pattern"); key(d, "Return")
assert "Bruising" in menu_labels() and "Plain" in menu_labels()
menu_pick("Choose which show"); menu_pick("Tick them one by one"); pump(0.4)
labels = menu_labels()
assert labels[:2] == ["Bruising", "Plain"], labels
menu_pick("Bruising"); pump(0.4)                       # switch it off; the list comes back where it was
key(overlay(), "Escape"); pump(0.5)                    # leaving keeps what was ticked
assert [g["name"] for g in app.cfg["gradients"] if ct.is_shown(g)] == ["Plain"], app.cfg["gradients"]
assert isinstance(overlay(), dosgrad.DosGradientEditor)

# import from a file in the DOS look: the dialog says what is wrong, then lists what came in
d = overlay(); focus_ed(d, "pick", "pattern"); key(d, "Return"); menu_pick("Import from a file"); pump(0.4)
dlg = overlay(); assert isinstance(dlg, dosui.DosDialog) and dlg._title == "Import gradients"
dlg._fields[0]["entry"].insert(0, os.path.join(tmp, "nothing.json")); dlg._press(0); pump(0.5)
dlg = overlay(); assert isinstance(dlg, dosui.DosDialog) and "cannot find" in dlg._message
dlg._fields[0]["entry"].delete(0, "end")
hpath = os.path.join(tmp, "haven.json"); open(hpath, "w", encoding="utf-8").write(json.dumps(HAVEN))
dlg._fields[0]["entry"].insert(0, hpath); dlg._press(0); pump(0.6)
assert [g["name"] for g in app.cfg["gradients"]][-4:] == ["Warm", "Down", "OnlyV", "Long"]
assert all(g.get("shown") is False for g in app.cfg["gradients"][-4:])
assert menu_labels()[0] == "Tick them one by one..." and "Hide all of mine" in menu_labels(), "it goes straight to choosing"
key(overlay(), "Escape"); pump(0.5)
assert isinstance(overlay(), dosgrad.DosGradientEditor)

# ---- the Text line opens the full editor
app._grad_state = {"pattern": "Fire", "mode": "line", "text": "one\\ntwo", "prefix": "", "smooth": False}
d = app.open_gradient(); pump(0.4)
assert "text" not in d._entries and d._text_value == "one\\ntwo" and ("pick", "text") in d._order
assert d.state()["text"] == "one\\ntwo" and d._preview_coded()[1] is not None
focus_ed(d, "pick", "text"); key(d, "Return"); pump(0.4)
ed = overlay(); assert isinstance(ed, dosui.DosTextEditor) and ed.text() == "one\ntwo", "the old \\n spelling opens as real lines"
ed._cv.insert("end", "\nthree"); ed._cv.event_generate("<Control-s>"); pump(0.6)
d = overlay(); assert isinstance(d, dosgrad.DosGradientEditor) and d._text_value == "one\ntwo\nthree"
assert app.build_gradient(dict(d.state(), prefix=""))[0].count("\n") == 2, "three lines, a colour for each"
focus_ed(d, "pick", "text"); key(d, "Return"); pump(0.4)
ed = overlay(); ed._cv.insert("end", " changed"); ed._cv.event_generate("<Escape>"); pump(0.5)
d = overlay(); assert isinstance(d, dosgrad.DosGradientEditor) and d._text_value == "one\ntwo\nthree", "Esc leaves the text alone"
app.dos_close_overlay(); pump(0.2)

root.destroy()
print("gradient import tests OK")
