"""The normal-look gradient window: Import file, Choose the list, and the pattern menu that lists only what was chosen."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sanctuary as sc
import colortools as ct
import tkinter as tk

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


def menu_labels(menu):
    n = menu.index("end")
    return [menu.entrycget(i, "label") for i in range(n + 1)] if n is not None else []


pump(0.6)
assert not app.dos
data = {"Warm": {"h": [{"angle": 0, "sat": 1, "val": 1}, {"angle": 60, "sat": 1, "val": 1}], "v": []},
        "Cool": {"h": [{"angle": 200, "sat": 1, "val": 1}, {"angle": 240, "sat": 1, "val": 1}], "v": []},
        "Warmer": {"h": [{"angle": 10, "sat": 1, "val": 1}], "v": []}}
path = os.path.join(tempfile.mkdtemp(), "haven.json")
open(path, "w", encoding="utf-8").write(json.dumps(data))
app.save_pattern("Mine", "17 21")
ok, m, added = app.import_pattern_file(path)
assert ok and added == ["Warm", "Cool", "Warmer"] and len(app.cfg["gradients"]) == 4

win = app.open_gradient(); pump(0.4)
panel = win._panel
labels = menu_labels(panel._pat_menu)
assert "Mine" in labels and "Warm" not in labels, "imported patterns wait for the list to be chosen"
assert int(find(win, tk.Text)[0].cget("height")) >= 6, "room for several lines of text"
for text in ("Import file...", "Choose the list...", "Import line...", "Share"):
    assert find(win, tk.Button, text), text

# the list window
done = []
lw = app.pattern_list_window(win, lambda: done.append(1)); pump(0.3)
lb = find(lw, tk.Listbox)[0]
rows = lb.get(0, "end")
assert rows == ("[ ] Cool", "[x] Mine", "[ ] Warm", "[ ] Warmer"), rows
flt = find(lw, tk.Entry)[0]
flt.insert(0, "warm"); pump(0.3)
assert lb.get(0, "end") == ("[ ] Warm", "[ ] Warmer"), "the filter narrows the list"
find(lw, tk.Button, "Show these")[0].invoke(); pump(0.2)
assert lb.get(0, "end") == ("[x] Warm", "[x] Warmer")
lb.event_generate("<Button-1>", x=10, y=5); pump(0.3)        # click the first one: it is switched off again
assert lb.get(0, "end") == ("[ ] Warm", "[x] Warmer"), lb.get(0, "end")
flt.delete(0, "end"); pump(0.3)
assert lb.get(0, "end") == ("[ ] Cool", "[x] Mine", "[ ] Warm", "[x] Warmer")
find(lw, tk.Button, "Done")[0].invoke(); pump(0.3)
assert done == [1] and not lw.winfo_exists()
assert [g["name"] for g in app.cfg["gradients"] if ct.is_shown(g)] == ["Mine", "Warmer"]
panel.refresh_patterns()
labels = menu_labels(panel._pat_menu)
assert "Warmer" in labels and "Mine" in labels and "Warm" not in labels and "Cool" not in labels

# Cancel changes nothing; the same list works for a long list too
lw = app.pattern_list_window(win, None); pump(0.2)
find(lw, tk.Button, "Hide these")[0].invoke(); find(lw, tk.Button, "Cancel")[0].invoke(); pump(0.2)
assert [g["name"] for g in app.cfg["gradients"] if ct.is_shown(g)] == ["Mine", "Warmer"]
app.cfg["gradients"] = ct.validate_saved([{"name": "n%03d" % i, "colours": [i % 200 + 16]} for i in range(500)])
panel.refresh_patterns()
assert len(menu_labels(panel._pat_menu)) == len(ct.PRESETS) + 500, "every shown pattern is in the menu (in columns)"
app.cfg["gradients"] = []
assert app.pattern_list_window(win, None) is None, "nothing saved, nothing to choose"
win.destroy(); app._grad_win = None
root.destroy()
print("gradient import window tests OK")
