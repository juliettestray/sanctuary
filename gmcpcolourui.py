"""GMCP colours: the window (and the DOS look's lists) where you choose how the GMCP panes are coloured (mixed into the App).

The game sends no colour over GMCP, so the client colours the panes itself. Two things can be changed here:
  - the colour of each *role* (good, warn, bad, cyan ...), which is used by every pane that does not have a rule for the line;
  - colour *rules*: a template written like a line, `[{channel}] {name}: '{text}'`, and a colour for each part of it.
The logic is in gmcpcolour.py; gmcp.py applies it; this file only shows it."""
import tkinter as tk

import colortools as ct
import gmcp
import gmcpcolour as gc

try:
    import dosgrad
except ImportError:
    dosgrad = None
try:
    import gradwin
except ImportError:
    gradwin = None

ROLE_HELP = {"normal": "ordinary text", "dim": "labels and quiet text", "good": "good news, your own hits",
             "warn": "numbers, warnings", "bad": "danger, hits on you", "cyan": "cyan marks (people on the map)",
             "magenta": "stagger, special terrain", "blue": "water on the map", "brown": "brown text",
             "grey": "grey text", "head": "headings"}
DEFAULT_TEXT = "(its own)"
SAMPLE_QUOTE = "[OOC] Bob: 'Hello there'"


def _ink(hexcol):
    try:
        r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    except (ValueError, IndexError, TypeError):
        return "#000000"
    return "#000000" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 140 else "#ffffff"


def sample_for(template):
    """A line that fits the template, with each field showing its own name: '[channel] name: 'text''."""
    try:
        return "".join(v if k == "lit" else v for k, v in gc.parse_template(template))
    except ValueError:
        return ""


class GmcpColourMixin:
    def _gc_init(self):
        self._gc_win = None

    # ---- shared helpers ---------------------------------------------------------------------
    def _gc_describe(self, colour):
        if colour is None:
            return DEFAULT_TEXT
        return ("terminal colour %d" if colour < 16 else "colour %d") % colour

    def _gc_hex(self, colour, fallback=None):
        return self._gmcp_hex(colour) or fallback

    def _gc_save(self, rules=None, roles=None):
        if rules is not None:
            self.cfg["gmcp_rules"] = gc.clean_rules(rules) if rules else []
        if roles is not None:
            self.cfg["gmcp_roles"] = gc.clean_roles(roles)
        self._save_settings()
        self._gmcp_colours_changed()

    def _gc_rule_line(self, r):
        where = r["pane"] if r["pane"] != gc.ANY else "any pane"
        if r["channel"]:
            where += ", " + r["channel"]
        return "%s %s  (%s)" % ("[x]" if r["on"] else "[ ]", r["name"], where)

    def _gc_role_current(self, role):
        return (self.cfg.get("gmcp_roles") or {}).get(role)

    def _gc_role_effective_hex(self, role):
        return self._gmcp_key(role)[0] or self.theme["fg"]

    # ---- the normal look --------------------------------------------------------------------
    def open_gmcp_colours(self):
        if self.dos:
            return self._dos_gmcp_colours()
        win = getattr(self, "_gc_win", None)
        if win is not None:
            try:
                win.lift()
                return win
            except tk.TclError:
                self._gc_win = None
        top = self._gc_win = tk.Toplevel(self.root)
        top.title("GMCP colours")
        top.transient(self.root)
        tk.Label(top, anchor="w", justify="left", wraplength=560,
                 text="The game sends the text in the GMCP panes with no colour, so Sanctuary colours it. Role colours are "
                      "used wherever a line has no rule. A rule colours one kind of line part by part.").grid(
            row=0, column=0, columnspan=2, sticky="we", padx=10, pady=(8, 4))
        # roles
        rf = tk.LabelFrame(top, text="Role colours")
        rf.grid(row=1, column=0, sticky="nw", padx=10, pady=4)
        buttons = {}

        def paint(role):
            hexv = self._gc_role_effective_hex(role)
            buttons[role].configure(bg=hexv, fg=_ink(hexv), activebackground=hexv, activeforeground=_ink(hexv),
                                    text=self._gc_describe(self._gc_role_current(role)))

        def pick_role(role):
            def done(idx):
                roles = dict(self.cfg.get("gmcp_roles") or {})
                roles[role] = idx
                self._gc_save(roles=roles)
                paint(role)
            self._gc_pick(top, "Colour for %s" % role, self._gc_role_current(role), done)

        def reset_role(role):
            roles = dict(self.cfg.get("gmcp_roles") or {})
            roles.pop(role, None)
            self._gc_save(roles=roles)
            paint(role)
        for i, role in enumerate(gmcp.ROLES):
            tk.Label(rf, text=role, anchor="w", width=9).grid(row=i, column=0, sticky="w", padx=(6, 2))
            b = tk.Button(rf, width=14, command=lambda r=role: pick_role(r))
            b.grid(row=i, column=1, padx=2, pady=1)
            buttons[role] = b
            tk.Button(rf, text="Reset", command=lambda r=role: reset_role(r)).grid(row=i, column=2, padx=2)
            tk.Label(rf, text=ROLE_HELP.get(role, ""), anchor="w").grid(row=i, column=3, sticky="w", padx=(4, 6))
            paint(role)
        # rules
        ru = tk.LabelFrame(top, text="Colour rules (the first one that fits a line is used)")
        ru.grid(row=1, column=1, sticky="nsew", padx=(0, 10), pady=4)
        lb = tk.Listbox(ru, width=48, height=12, exportselection=False, activestyle="none")
        lb.grid(row=0, column=0, rowspan=8, sticky="nsew", padx=6, pady=6)
        ru.rowconfigure(7, weight=1)

        def rules():
            return [dict(r) for r in self.cfg.get("gmcp_rules") or []]

        def refill(select=None):
            lb.delete(0, "end")
            for r in rules():
                lb.insert("end", self._gc_rule_line(r))
            if select is not None and lb.size():
                lb.selection_set(max(0, min(select, lb.size() - 1)))
                lb.see(select)

        def current():
            sel = lb.curselection()
            return sel[0] if sel else None

        def add():
            def saved(r):
                rs = rules()
                if len(rs) >= gc.MAX_RULES:
                    return
                rs.append(r)
                self._gc_save(rules=rs)
                refill(len(rs) - 1)
            self._gc_rule_window(top, None, saved)

        def edit(_e=None):
            i = current()
            if i is None:
                return
            rs = rules()

            def saved(r):
                rs[i] = r
                self._gc_save(rules=rs)
                refill(i)
            self._gc_rule_window(top, rs[i], saved)

        def delete():
            i = current()
            if i is None:
                return
            rs = rules()
            del rs[i]
            self._gc_save(rules=rs)
            refill(i)

        def flip():
            i = current()
            if i is None:
                return
            rs = rules()
            rs[i]["on"] = not rs[i]["on"]
            self._gc_save(rules=rs)
            refill(i)

        def move(step):
            i = current()
            rs = rules()
            if i is None or not 0 <= i + step < len(rs):
                return
            rs[i], rs[i + step] = rs[i + step], rs[i]
            self._gc_save(rules=rs)
            refill(i + step)

        def game_rules():
            self._gc_save(rules=gc.default_rules())
            refill(0)
        for n, (label, fn) in enumerate((("Add...", add), ("Edit...", edit), ("Turn on / off", flip), ("Delete", delete),
                                         ("Move up", lambda: move(-1)), ("Move down", lambda: move(1)),
                                         ("The game's colours", game_rules))):
            tk.Button(ru, text=label, width=18, command=fn).grid(row=n, column=1, padx=(0, 6), pady=1, sticky="n")
        lb.bind("<Double-Button-1>", edit)
        lb.bind("<Return>", edit)
        bf = tk.Frame(top)
        bf.grid(row=2, column=0, columnspan=2, pady=8)

        def close():
            self._gc_win = None
            top.destroy()
        tk.Button(bf, text="Close", width=10, command=close).pack()
        top.protocol("WM_DELETE_WINDOW", close)
        top.bind("<Escape>", lambda e: close())
        top._rules_box = lb
        refill(0)
        self._theme_tree(top)
        for role, b in buttons.items():                    # (the theme pass must not undo the swatches)
            paint(role)
        return top

    def _gc_pick(self, parent, title, current, on_done):
        """The colour picker; on_done(index) only when a colour was chosen."""
        def closed(idx):
            if idx is not None:
                on_done(idx)
        return gradwin.ColourPicker(parent, title, 7 if current is None else current, self.theme, lambda idx: None, closed)

    def _gc_rule_window(self, parent, rule, on_save):
        """Edit one rule: its name, where it applies, the template, a colour for each part and a live sample."""
        r0 = dict(rule or {"name": "My rule", "on": True, "pane": "Chat", "channel": "", "template": "[{channel}] {name}: '{text}'",
                           "colours": []})
        win = tk.Toplevel(parent)
        win.title("Colour rule")
        win.transient(parent)
        name = tk.StringVar(value=r0["name"])
        pane = tk.StringVar(value=r0["pane"] if r0["pane"] != gc.ANY else "any")
        channel = tk.StringVar(value=r0["channel"])
        template = tk.StringVar(value=r0["template"])
        sample = tk.StringVar(value=sample_for(r0["template"]))
        on = tk.BooleanVar(value=r0["on"])
        cols = list(r0["colours"])
        r = 0
        for label, w in (("Name", tk.Entry(win, textvariable=name, width=40)),
                         ("Pane", tk.OptionMenu(win, pane, "any", *gc.PANES)),
                         ("Channel (blank: any)", tk.Entry(win, textvariable=channel, width=20)),
                         ("Template", tk.Entry(win, textvariable=template, width=52))):
            tk.Label(win, text=label).grid(row=r, column=0, sticky="w", padx=(10, 6), pady=2)
            w.grid(row=r, column=1, sticky="w", padx=(0, 10), pady=2)
            r += 1
        tk.Label(win, text="Write the line as it looks, with {name} where the text changes.", anchor="w").grid(
            row=r, column=1, sticky="w")
        r += 1
        tk.Label(win, text="Colours").grid(row=r, column=0, sticky="nw", padx=(10, 6), pady=2)
        pf = tk.Frame(win)
        pf.grid(row=r, column=1, sticky="w", pady=2)
        r += 1
        tk.Label(win, text="Sample line").grid(row=r, column=0, sticky="w", padx=(10, 6), pady=2)
        tk.Entry(win, textvariable=sample, width=52).grid(row=r, column=1, sticky="w", pady=2)
        r += 1
        pv = tk.Text(win, width=60, height=2, font=self.f_norm, state="disabled", wrap="char")
        pv.grid(row=r, column=0, columnspan=2, padx=10, pady=4)
        r += 1
        msg = tk.Label(win, text="", anchor="w", fg="#c04040")
        msg.grid(row=r, column=0, columnspan=2, sticky="we", padx=10)
        r += 1
        tk.Checkbutton(win, text="This rule is on", variable=on).grid(row=r, column=1, sticky="w")
        r += 1

        def parts():
            try:
                return gc.part_labels(template.get())
            except ValueError:
                return None

        def rule_now():
            p = pane.get()
            return {"name": name.get(), "on": on.get(), "pane": gc.ANY if p == "any" else p, "channel": channel.get(),
                    "template": template.get(), "colours": cols[:len(parts() or [])]}

        def preview(*_):
            pv.configure(state="normal")
            pv.delete("1.0", "end")
            labels = parts()
            if labels is None:
                try:
                    gc.parse_template(template.get())
                except ValueError as e:
                    msg.configure(text=str(e))
            else:
                msg.configure(text="")
                fit = gc.split_line(dict(template=template.get(), colours=cols), sample.get())
                if fit is None:
                    pv.insert("end", sample.get() + "\n")
                    msg.configure(text="The sample line does not fit the template, so it shows plain.")
                else:
                    for i, (t, c) in enumerate(fit):
                        tag = "p%d" % i
                        pv.tag_configure(tag, foreground=self._gc_hex(c, self.theme["fg"]))
                        pv.insert("end", t, tag)
            pv.configure(state="disabled")

        def rebuild(*_):
            for w in pf.winfo_children():
                w.destroy()
            labels = parts() or []
            while len(cols) < len(labels):
                cols.append(None)
            for i, lab in enumerate(labels):
                shown = lab if len(lab) <= 18 else lab[:15] + "..."
                tk.Label(pf, text=repr(shown)[1:-1] if not lab.startswith("{") else shown, width=18, anchor="w").grid(row=i, column=0)
                hexv = self._gc_hex(cols[i])
                b = tk.Button(pf, width=16, text=self._gc_describe(cols[i]),
                              command=lambda i=i: pick(i))
                if hexv:
                    b.configure(bg=hexv, fg=_ink(hexv), activebackground=hexv, activeforeground=_ink(hexv))
                b.grid(row=i, column=1, padx=2, pady=1)
                tk.Button(pf, text="Default", command=lambda i=i: setcol(i, None)).grid(row=i, column=2)
            preview()

        def setcol(i, idx):
            cols[i] = idx
            rebuild()

        def pick(i):
            self._gc_pick(win, "Colour for part %d" % (i + 1), cols[i], lambda idx: setcol(i, idx))

        def ok():
            cleaned = gc.clean_rule(rule_now())
            if cleaned is None:
                msg.configure(text="The template is not right yet.")
                return
            win.destroy()
            on_save(cleaned)
        template.trace_add("write", rebuild)
        sample.trace_add("write", preview)
        bf = tk.Frame(win)
        bf.grid(row=r, column=0, columnspan=2, pady=8)
        tk.Button(bf, text="Save", width=10, command=ok).pack(side="left", padx=4)
        tk.Button(bf, text="Cancel", width=10, command=win.destroy).pack(side="left", padx=4)
        win.bind("<Escape>", lambda e: win.destroy())
        rebuild()
        self._theme_tree(win)
        rebuild()
        return win

    # ---- the DOS look -------------------------------------------------------------------------
    def _dos_gc_palette(self, title, current, on_done, back):
        """The DOS palette; on_done(index) when a colour is chosen, `back()` when it is cancelled."""
        def result(idx):
            if idx is None:
                back()
            else:
                on_done(idx)
        pal = dosgrad.DosPalette(self.root, title, 7 if current is None else current, self._dc(), self.f_norm, result)
        self._overlay = pal
        pal.open()
        return pal

    def _dos_gmcp_colours(self, select=""):
        rules = [dict(r) for r in self.cfg.get("gmcp_rules") or []]
        options = [("Role colours...", "roles")]
        for i, r in enumerate(rules):
            options.append((self._gc_rule_line(r), "rule:%d" % i))
        options += [("Add a rule...", "add"), ("Use the game's colours", "game"), ("Done", "done")]

        def picked(v):
            if v == "roles":
                self._reopen(self._dos_gc_roles)
            elif v == "add":
                self._reopen(self._dos_gc_rule, None, None)
            elif v == "game":
                self._gc_save(rules=gc.default_rules())
                self.system("The game's own colour rules are back.")
                self._reopen(self._dos_gmcp_colours)
            elif v.startswith("rule:"):
                self._reopen(self._dos_gc_rule, int(v[5:]), None)
        return self.dos_choose("GMCP colours", options, select, picked)

    def _dos_gc_roles(self, select=""):
        options = []
        for role in gmcp.ROLES:
            cur = self._gc_role_current(role)
            options.append(("%-9s %-12s %s" % (role, self._gc_describe(cur), ROLE_HELP.get(role, "")), role,
                            self._gc_role_effective_hex(role)))
        options.append(("Back", "back"))

        def picked(role):
            if role == "back":
                self._reopen(self._dos_gmcp_colours)
                return
            self._reopen(lambda: self.dos_choose(
                "Colour for %s" % role, [("Pick a colour...", "pick"), ("Back to its own colour", "reset")], "",
                lambda v: self._reopen(self._dos_gc_role_do, role, v), back=lambda: self._dos_gc_roles(role)))
        return self.dos_choose("Role colours", options, select, picked, back=lambda: self._dos_gmcp_colours())

    def _dos_gc_role_do(self, role, what):
        roles = dict(self.cfg.get("gmcp_roles") or {})
        if what == "reset":
            roles.pop(role, None)
            self._gc_save(roles=roles)
            self._dos_gc_roles(role)
            return

        def done(idx):
            roles[role] = idx
            self._gc_save(roles=roles)
            self._reopen(self._dos_gc_roles, role)
        self._dos_gc_palette("Colour for %s" % role, roles.get(role), done, lambda: self._reopen(self._dos_gc_roles, role))

    def _dos_gc_rule(self, index, rule, note=None):
        """One rule as a form. `index` is its place in the list (None for a new one)."""
        rules = [dict(r) for r in self.cfg.get("gmcp_rules") or []]
        if rule is None:
            rule = rules[index] if index is not None else {"name": "My rule", "on": True, "pane": "Chat", "channel": "",
                                                          "template": "[{channel}] {name}: '{text}'", "colours": []}
        rule = dict(rule)
        labels = []
        try:
            labels = gc.part_labels(rule["template"])
        except ValueError:
            pass
        rule["colours"] = (list(rule.get("colours") or []) + [None] * len(labels))[:len(labels)] if labels else list(rule.get("colours") or [])
        fields = [{"key": "name", "label": "Name", "type": "text", "value": rule["name"], "width": 36},
                  {"key": "pane", "label": "Pane", "type": "pick", "value": rule["pane"] if rule["pane"] != gc.ANY else "any", "width": 12},
                  {"key": "channel", "label": "Channel", "type": "text", "value": rule["channel"], "width": 18},
                  {"key": "template", "label": "Template", "type": "text", "value": rule["template"], "width": 50},
                  {"key": "colours", "label": "Colours", "type": "pick", "mark": "►", "width": 40,
                   "value": "%d part%s" % (len(labels), "" if len(labels) == 1 else "s")},
                  {"key": "on", "label": "On", "type": "check", "value": bool(rule["on"])}]

        def read(got):
            new = dict(rule, name=got.get("name", rule["name"]), channel=got.get("channel", ""),
                       template=got.get("template", rule["template"]), on=bool(got.get("on", True)))
            p = got.get("pane", "")
            new["pane"] = rule["pane"] if p not in gc.PANES + ("any",) else (gc.ANY if p == "any" else p)
            return new

        def result(res, got):
            new = read(got)
            if isinstance(res, tuple):
                if res[1] == "pane":
                    self._reopen(lambda: self.dos_choose(
                        "Pane", [("any", "any")] + [(p, p) for p in gc.PANES], new["pane"] if new["pane"] != gc.ANY else "any",
                        lambda v: self._reopen(self._dos_gc_rule, index, dict(new, pane=gc.ANY if v == "any" else v)),
                        back=lambda: self._dos_gc_rule(index, new)))
                else:
                    self._reopen(self._dos_gc_parts, index, new)
                return
            if res == "cancel":
                self._reopen(self._dos_gmcp_colours)
                return
            if res == "delete":
                if index is not None:
                    del rules[index]
                    self._gc_save(rules=rules)
                self._reopen(self._dos_gmcp_colours)
                return
            cleaned = gc.clean_rule(new)
            if cleaned is None:
                try:
                    gc.parse_template(new["template"])
                except ValueError as e:
                    why = str(e)
                else:
                    why = "That rule cannot be used."
                self._reopen(self._dos_gc_rule, index, new, why)
                return
            if index is None:
                rules.append(cleaned)
            else:
                rules[index] = cleaned
            self._gc_save(rules=rules)
            self._reopen(self._dos_gmcp_colours)
        buttons = [("Save", "ok"), ("Delete", "delete"), ("Cancel", "cancel")]
        return self._dos_dialog("Colour rule", fields, buttons, result, width=76,
                                message=note or "Template: write the line as it looks, {name} where the text changes.")

    def _dos_gc_parts(self, index, rule, select=0):
        """The colour of each part of a rule's template."""
        try:
            labels = gc.part_labels(rule["template"])
        except ValueError as e:
            self._reopen(self._dos_gc_rule, index, rule, str(e))
            return
        cols = (list(rule.get("colours") or []) + [None] * len(labels))[:len(labels)]
        options = []
        for i, lab in enumerate(labels):
            options.append(("%-18s %s" % (lab if len(lab) <= 18 else lab[:15] + "...", self._gc_describe(cols[i])), i,
                            self._gc_hex(cols[i])))
        options.append(("Done", -1))
        back = lambda: self._dos_gc_rule(index, dict(rule, colours=cols))

        def picked(i):
            if i == -1:
                self._reopen(self._dos_gc_rule, index, dict(rule, colours=cols))
                return
            self._reopen(lambda: self.dos_choose(
                "Colour for %s" % labels[i], [("Pick a colour...", "pick"), ("Default (the pane's ordinary colour)", "reset")], "",
                lambda v: self._reopen(self._dos_gc_part_do, index, rule, cols, i, v), back=lambda: self._dos_gc_parts(index, dict(rule, colours=cols), i)))
        return self.dos_choose("Colours of the parts", options, select, picked, back=back)

    def _dos_gc_part_do(self, index, rule, cols, i, what):
        cols = list(cols)
        if what == "reset":
            cols[i] = None
            self._dos_gc_parts(index, dict(rule, colours=cols), i)
            return

        def done(idx):
            cols[i] = idx
            self._reopen(self._dos_gc_parts, index, dict(rule, colours=cols), i)
        self._dos_gc_palette("Colour for part %d" % (i + 1), cols[i], done,
                             lambda: self._reopen(self._dos_gc_parts, index, dict(rule, colours=cols), i))
