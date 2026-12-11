"""A log file written as a coloured HTML page (Options > Log as HTML, or /log name.html).

The text goes in as it is on the screen: each piece in the colours, bold, italic and underline it was shown with, in the
display font, on the screen's background, so the page reads like the client did. It is written as it goes (a page that is
cut short by a crash still opens in a browser) and closed properly when logging stops."""
import html


def css(style):
    """The inline style for (fg, bg, bold, italic, underline), or '' when there is none."""
    if not style:
        return ""
    fg, bg, bold, italic, underline = style
    bits = []
    if fg:
        bits.append("color:%s" % fg)
    if bg:
        bits.append("background-color:%s" % bg)
    if bold:
        bits.append("font-weight:bold")
    if italic:
        bits.append("font-style:italic")
    if underline:
        bits.append("text-decoration:underline")
    return ";".join(bits)


def _family(name):
    name = "".join(c for c in str(name or "") if c not in "\"'<>;{}\\\r\n")[:60]
    return ('"%s",' % name if name else "") + 'Consolas,"Cascadia Mono","DejaVu Sans Mono",monospace'


class HtmlLog:
    """Behaves like the log file the client has always written to (write, flush, close), plus write_styled."""

    def __init__(self, f, title="Sanctuary log", fg="#c0c0c0", bg="#000000", family="", size=11):
        self.f = f
        fresh = True
        try:
            fresh = f.tell() == 0
        except (OSError, ValueError):
            pass
        if fresh:
            f.write('<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>%s</title>\n<style>\n'
                    'body{background:%s;color:%s;margin:0;padding:12px}\n'
                    'pre{margin:0;font-family:%s;font-size:%spt;white-space:pre-wrap;word-wrap:break-word}\n'
                    '</style></head><body><pre>' % (html.escape(title), bg, fg, _family(family), abs(int(size))))
        else:
            f.write("</pre><hr><pre>")             # added to an earlier log: carry on after a rule

    def write(self, text):
        self.f.write(html.escape(str(text).replace("\r", ""), quote=False))

    def write_styled(self, text, style=None):
        text = html.escape(str(text).replace("\r", ""), quote=False)
        rule = css(style)
        self.f.write('<span style="%s">%s</span>' % (rule, text) if rule else text)

    def flush(self):
        self.f.flush()

    def close(self):
        try:
            self.f.write("</pre></body></html>\n")
        finally:
            self.f.close()
