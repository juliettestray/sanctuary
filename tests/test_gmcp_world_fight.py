"""The GMCP fight layout goes back to the calm one when a fight ends in a world that is not on screen."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sanctuary as sc
import gmcp
from sanctuary import Terminal, IAC, WILL, SB, SE
import tkinter as tk


def msg(text):
    return bytes([IAC, SB, 201]) + text.encode("utf-8").replace(b"\xff", b"\xff\xff") + bytes([IAC, SE])


sc.SETTINGS_PATH = os.path.join(tempfile.mkdtemp(), "s.json")
sc.user_skin_dir = lambda: os.path.join(tempfile.mkdtemp(), "none")
root = tk.Tk()
app = sc.App(root)
root.geometry("1100x700+20+20")


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.01)


def feed(session, text):
    """Data from a world, handled the way the pump does it: with that world as the one being handled."""
    prev, app.session = app.session, session
    try:
        app._on_data(msg(text))
    finally:
        app.session = prev


def regions(session):
    """How many regions the world's layout has: 5 in a fight, 2 when calm."""
    if session is app._shown:
        return len(app.cfg["layout"]["regions"])
    return None


pump(0.5)
app.cfg["gmcp"] = True
app.cfg["gmcp_layout"] = gmcp.LAYOUT_NAME
a = app.session
a.term = Terminal(want_mxp=True, want_gmcp=True)
a.connected = True
app._on_data(bytes([IAC, WILL, 201]))
b = app.add_session("Beta")
b.term = Terminal(want_mxp=True, want_gmcp=True)
b.connected = True
prev, app.session = app.session, b
app._on_data(bytes([IAC, WILL, 201]))
app.session = prev
assert app._shown is a and a.term.gmcp_on and b.term.gmcp_on

# the shown world still goes calm after its fight, as before
calm, fight = '{"fighting":false,"combat":"none","position":"standing"}', '{"fighting":true,"combat":"slow","position":"standing"}'
feed(a, "Char.Status " + calm); pump(0.3)
feed(a, "Char.Status " + fight); pump(0.4)
assert regions(a) == 5, regions(a)
feed(a, "Char.Status " + calm); pump(gmcp.FIGHT_HOLD_MS / 1000.0 + 0.6)
assert regions(a) == 2, "the world on screen drops the fight layout"

# a fight in a world that is behind another tab: it ends there, and you come back to it afterwards
feed(b, "Char.Status " + calm); pump(0.2)
feed(b, "Char.Status " + fight); pump(0.4)
assert b.term.gmcp_extra["mode"] == "fight"
feed(b, "Char.Status " + calm); pump(gmcp.FIGHT_HOLD_MS / 1000.0 + 0.6)
assert b.term.gmcp_extra["mode"] == "calm", "its fight is over, even though it was not on screen: %r" % b.term.gmcp_extra["mode"]
app.switch_session(b); pump(0.8)
assert app._shown is b and regions(b) == 2, "switching to it shows the calm layout, not the fight one (%r)" % regions(b)

# the same when you leave a world mid-fight, and it ends while you are away
app.switch_session(a); pump(0.5)
feed(b, "Char.Status " + fight); pump(0.4)
feed(b, "Char.Status " + calm); pump(gmcp.FIGHT_HOLD_MS / 1000.0 + 0.6)
app.switch_session(b); pump(0.8)
assert regions(b) == 2, regions(b)

# the world is closed during the hold: nothing runs on it afterwards
feed(a, "Char.Status " + fight); pump(0.4)
feed(a, "Char.Status " + calm); pump(0.3)
app.switch_session(b); pump(0.4)
app.close_world(a); pump(gmcp.FIGHT_HOLD_MS / 1000.0 + 0.6)
assert a not in app.sessions and app._shown is b, "closing a world during the hold leaves the other one alone"
print("gmcp world fight tests OK")
root.destroy()
