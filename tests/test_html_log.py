"""Logs as coloured HTML pages: the page writer, the Log as HTML option, and what lands in the file."""
import os, re, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import htmllog
import sanctuary as sc
import tkinter as tk

# ---- the page writer
tmp = tempfile.mkdtemp()
p = os.path.join(tmp, "w.html")
lg = htmllog.HtmlLog(open(p, "a", encoding="utf-8"), "T <x>", fg="#c0c0c0", bg="#000000", family='Cour"ier<', size=-14)
lg.write("plain <b> & \r\n")
lg.write_styled("red", ("#ff0000", None, True, False, True))
lg.write_styled("none", None)
lg.write_styled("<tag>", (None, "#112233", False, True, False))
lg.close()
page = open(p, encoding="utf-8").read()
assert page.startswith("<!DOCTYPE html>") and "<title>T &lt;x&gt;</title>" in page and "background:#000000;color:#c0c0c0" in page
assert "font-size:14pt" in page and '"Courier",Consolas' in page, "the font name cannot break out of the style"
assert "plain &lt;b&gt; &amp; \n" in page and "\r" not in page
assert '<span style="color:#ff0000;font-weight:bold;text-decoration:underline">red</span>' in page
assert "none" in page and '<span style="none"' not in page
assert '<span style="background-color:#112233;font-style:italic">&lt;tag&gt;</span>' in page
assert page.rstrip().endswith("</pre></body></html>")
lg = htmllog.HtmlLog(open(p, "a", encoding="utf-8"))                         # more added to an earlier log
lg.write("again"); lg.close()
page = open(p, encoding="utf-8").read()
assert page.count("<!DOCTYPE") == 1 and "<hr>" in page and page.rstrip().endswith("again</pre></body></html>")

# ---- in the client
home = tempfile.mkdtemp()
os.environ["USERPROFILE"] = os.environ["HOME"] = home
sc.SETTINGS_PATH = os.path.join(home, "s.json")
sc.user_skin_dir = lambda: os.path.join(tempfile.mkdtemp(), "none")
root = tk.Tk()
app = sc.App(root)
root.geometry("1100x700+20+20")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.01)


pump(0.5)
assert any(k == "log_html" for k, *_ in sc.EXTRA_BOOLS) and app.cfg["log_html"] is False, "off by default"
assert sc.clean_settings({"host": "x", "log_html": "yes"})["log_html"] is False
os.chdir(tmp)
# a name that says what it is, whatever the option
a = os.path.join(tmp, "a.html")
app.toggle_log(a); pump(0.1)
assert isinstance(app.logfile, htmllog.HtmlLog)
app._on_data(b"\x1b[31mred words\x1b[0m and <plain> text\r\n"); pump(0.3)
app.input.delete(0, "end"); app.input.insert(0, "look"); app._append([("look\n", "echo")]); pump(0.1)
app.system("a note"); pump(0.1)
app.toggle_log(); pump(0.1)
assert app.logfile is None
page = open(a, encoding="utf-8").read()
m = re.search(r'<span style="([^"]*)">red words</span>', page)
assert m and "color:#" in m.group(1), page[-400:]
assert " and &lt;plain&gt; text" in page and "look" in page and "a note" in page
assert page.rstrip().endswith("</pre></body></html>") and "background:#" in page
# bold and italic come from the tag's font object
assert app._log_style(app._tag_for((None, None, True, False, False, False)))[2:] == (True, False, False)
assert app._log_style(app._tag_for((None, None, False, True, False, False)))[2:] == (False, True, False)
b2 = app._log_style(app._tag_for(("#ff0000", None, True, True, True, False)))
assert b2[0] and b2[2:] == (True, True, True) and app._log_style(None) is None and app._log_style("") is None
assert htmllog.css(b2) == "color:#ff0000;font-weight:bold;font-style:italic;text-decoration:underline"
h = os.path.join(tmp, "h.html")
app.toggle_log(h); app._on_data(b"\x1b[1mbold words\x1b[0m\r\n"); pump(0.3); app.toggle_log()
assert re.search(r'<span style="[^"]*font-weight:bold[^"]*">bold words</span>', open(h, encoding="utf-8").read())
# .log is plain text even when the option is on
app.cfg["log_html"] = True
b = os.path.join(tmp, "b.log")
app.toggle_log(b); app._on_data(b"\x1b[31mred\x1b[0m\r\n"); pump(0.2); app.toggle_log()
txt = open(b, encoding="utf-8").read()
assert "red" in txt and "<span" not in txt and "<html" not in txt
# no extension, or no name: the option decides
c = os.path.join(tmp, "c")
app.toggle_log(c); assert isinstance(app.logfile, htmllog.HtmlLog); app.toggle_log()
assert "</html>" in open(c, encoding="utf-8").read()
app.toggle_log(); assert isinstance(app.logfile, htmllog.HtmlLog)
app.toggle_log()
made = [f for f in os.listdir(tmp) if f.startswith("sanctuary-")]
assert len(made) == 1 and made[0].endswith(".html"), made
app.cfg["log_html"] = False
app.toggle_log(); assert not isinstance(app.logfile, htmllog.HtmlLog); app.toggle_log()
assert any(f.startswith("sanctuary-") and f.endswith(".log") for f in os.listdir(tmp))
# quitting closes the page properly
d = os.path.join(tmp, "d.html")
app.toggle_log(d); app._on_data(b"before quit\r\n"); pump(0.2)
f = app.logfile
app.on_quit()
assert open(d, encoding="utf-8").read().rstrip().endswith("</pre></body></html>")
print("html log tests OK")
