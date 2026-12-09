"""Markup pieces with Project Thermostat's exact styles (screens/Main.dc.html, Model.dc.html), as literal HTML strings."""
import html

MONO = "font-family: 'IBM Plex Mono', monospace"
NOTE_BG = "#FFF4E5"
CASE_STYLE = {  # card background, border, label colour
    "base": ("#FFFFFF", "#101828", "#344054"),
    "bull": ("#DCFCE7", "#166534", "#166534"),
    "bear": ("#FDE7E7", "#991B1B", "#991B1B"),
}
PILL = {"Open": ("#FFF4E5", "#9A3412"), "Pending": ("#E8EEFC", "#1E40AF"), "Not started": ("#EEF0F3", "#344054"),
        "Locked": ("#EEF0F3", "#344054"), "Pass": ("#DCFCE7", "#166534"), "FAIL": ("#FDECEC", "#991B1B")}
PRI = {"HIGH": ("#FDECEC", "#991B1B"), "MEDIUM": ("#FFF4E5", "#9A3412"), "LOW": ("#EEF0F3", "#344054")}


def esc(s):
    return html.escape(str(s), quote=False)


def money(v, dollar=False):
    v = round(v)
    s = f"{abs(v):,.0f}"
    if dollar:
        return ("−$" if v < 0 else "$") + s
    return f"({s})" if v < 0 else s


def usd(v):
    return money(v, True)


def pct(v, sign=False, d=1):
    s = f"{abs(v) * 100:.{d}f}%"
    if sign:
        return ("−" if v < 0 else "+") + s
    return ("−" if v < 0 else "") + s


def mult(v, d=1):
    return f"{v:.{d}f}x"


def lab(text):
    """An evidence label or status in mono type."""
    return f'<span style="{MONO}">{esc(text)}</span>'


def section(sid, title, body, link=None, gap=10, flex=None, pad=18):
    style = f"background: #FFFFFF; border: 1px solid #E3E6EB; border-radius: 10px; padding: {pad}px; display: flex; flex-direction: column; gap: {gap}px"
    if flex:
        style = f"flex: {flex}; min-width: 0; " + style
    h2 = f'<h2 id="{sid}" style="margin: 0; font-size: 16px; font-weight: 600">{title}</h2>'
    if link:
        h2 = (f'<div style="display: flex; justify-content: space-between; align-items: center">{h2}'
              f'<a href="{link[0]}" style="font-size: 13px; font-weight: 600">{link[1]}</a></div>')
    return f'<section aria-labelledby="{sid}" style="{style}">\n{h2}\n{body}\n</section>'


def row_of(*sections):
    return '<div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: stretch">\n' + "\n".join(sections) + "\n</div>"


def h3(text, hid=None):
    i = f' id="{hid}"' if hid else ""
    return f'<h3{i} style="margin: 8px 0 0; font-size: 14px; font-weight: 600">{text}</h3>'


def lead(text):
    return f'<p style="margin: 0; font-size: 13px; color: #475467">{text}</p>'


def note(text):
    return f'<p style="margin: 0; font-size: 12px; color: #475467">{text}</p>'


def body(text):
    return f'<p style="margin: 0; font-size: 14px; line-height: 1.5">{text}</p>'


def callout(title, text):
    return (f'<div role="note" style="display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; border-radius: 8px; background: #FFF4E5; border: 1px solid #F7C98B; color: #7A2E0E">\n'
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"></path></svg>\n'
            f'<span style="line-height: 1.5"><b>{title}</b> {text}</span>\n</div>')


def header(crumb, title, pills, button="Export brief"):
    p = []
    for i, t in enumerate(pills):
        if i == 0:
            p.append(f'<span style="padding: 6px 10px; border-radius: 999px; background: #E8EEFC; color: #1E40AF; font-weight: 600; font-size: 12px">{t}</span>')
        else:
            p.append(f'<span style="padding: 6px 10px; border-radius: 999px; background: #EEF0F3; color: #344054; font-size: 12px">{t}</span>')
    for label in ([button] if isinstance(button, str) else button or []):  # one label or several; the live build wires the workbook ones
        p.append(f'<button type="button" style="min-height: 44px; padding: 0 16px; border-radius: 8px; border: 1px solid #D0D5DD; background: #FFFFFF; font: inherit; font-weight: 600; color: #101828">{label}</button>')
    return ('<header style="display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between">\n'
            '<div style="display: flex; flex-direction: column; gap: 4px">\n'
            f'<span style="font-size: 12px; color: #475467">{crumb}</span>\n'
            f'<h1 style="margin: 0; font-size: 26px; font-weight: 700">{title}</h1>\n</div>\n'
            '<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">\n' + "\n".join(p) + "\n</div>\n</header>")


def banner():
    return ('<div style="font-size: 12.5px; color: #9A3412; background: #FFF4E5; border: 1px solid #F7C98B; border-radius: 8px; padding: 6px 12px">'
            'Fictional scenario for coursework. ABC Cinemas, XYZ Realty, Buyer Co. and the peers are invented. Market data is real and cited.</div>')


# ---------- tables ----------

def _th(text, est=False, dark=False, left=False):
    st = "padding: 8px; font-weight: 500; text-align: " + ("left" if left else "right")
    if dark:
        st += "; background: #F7C98B; color: #7A2E0E; font-weight: 700"
    elif est:
        st += "; background: #FFF4E5; color: #7A2E0E"
    return f'<th scope="col" style="{st}">{text}</th>'


class Text(str):
    """A table cell of words, not a figure: left aligned in body type."""


class Cell(str):
    """A figure cell with attributes, e.g. the client's-price markers the live app recalculates (data-cp, data-cpk, data-of)."""
    def __new__(cls, text, attrs):
        o = str.__new__(cls, text)
        o.attrs = attrs
        return o


def attrs(a):
    return "".join(f' {k}="{v}"' for k, v in a.items())


def cp(kind, text, of=None, **extra):
    """A figure in running text that follows the client's price in the live app: kind is a data-cp value (price, gap, sgap,
    dir, pct, ev, evx) or, with key=..., a data-cpk figure the script reads."""
    a = {"data-cpk": extra.pop("key")} if "key" in extra else {"data-cp": kind}
    if of:
        a["data-of"] = of
    a.update({k.replace("_", "-"): v for k, v in extra.items()})
    return f"<span{attrs(a)}>{text}</span>"


def fixed(text):
    """Text that still uses the workpaper's client price: the live app notes it when the reader sets another price."""
    return f"<span data-cp-fixed>{text}</span>"


def _text_td(text):
    return f'<td style="padding: 10px 8px; text-align: left; font-size: 12px; color: #475467; line-height: 1.4">{text}</td>'


def _td(text, est=False, bold=False, dark=False, left=False):
    st = (f"padding: 10px 8px; text-align: {'left' if left else 'right'}; {MONO}; font-weight: {600 if bold else 400}; white-space: nowrap")
    if dark:
        st += "; background: #F7C98B; font-weight: 700"
    elif est:
        st += "; background: #FFF4E5"
    return f"<td{attrs(getattr(text, 'attrs', {}))} style=\"{st}\">{text}</td>"


def table(head, rows, est=(), dark_cols=(), min_width=720, first="Line", table_attrs=None, head_attrs=None):
    """head: column headings after the first; rows: list of
       ("group", text) | (label, [cells], {"bold": bool, "dark": set of col index, "key": ...})."""
    n = len(head)
    th = [_th(first, left=True)] + [_th(h, est=i in est, dark=i in dark_cols) for i, h in enumerate(head)]
    if head_attrs:  # one dict per column heading after the first (the live charts read them)
        th = [th[0]] + [t.replace("<th ", f"<th{attrs(head_attrs[i])} ", 1) for i, t in enumerate(th[1:])]
    out = [f'<div style="overflow-x: auto">\n<table{attrs(table_attrs or {})} style="width: 100%; border-collapse: collapse; font-size: 13px; min-width: {min_width}px">',
           '<thead><tr style="color: #475467">' + "".join(th) + "</tr></thead>", "<tbody>"]
    for r in rows:
        if r[0] == "group":
            out.append(f'<tr style="border-top: 1px solid #E3E6EB; background: #F5F7FA"><th scope="row" colspan="{n + 1}" style="padding: 8px; text-align: left; font-weight: 600; font-size: 12px; color: #344054">{r[1]}</th></tr>')
            continue
        label, cells = r[0], r[1]
        o = r[2] if len(r) > 2 else {}
        bold = o.get("bold", False)
        dark = o.get("dark", set())
        swatch = o.get("swatch")
        sw = (f'<span style="display: inline-block; width: 10px; height: 10px; margin-right: 8px; border-radius: 2px; background: {CASE_STYLE[swatch][0]}; border: 1px solid {CASE_STYLE[swatch][1]}"></span>' if swatch else "")
        tds = "".join(_text_td(c) if isinstance(c, Text) else _td(c, est=i in est, bold=bold, dark=i in dark) for i, c in enumerate(cells))
        out.append(f'<tr{attrs(o.get("tr", {}))} style="border-top: 1px solid #EEF0F3"><th scope="row" style="padding: 10px 8px; text-align: left; font-weight: {600 if bold else 500}; vertical-align: top">{sw}{label}</th>{tds}</tr>')
    out += ["</tbody>", "</table>", "</div>"]
    return "\n".join(out)


def text_table(head, rows, min_width=720, widths=None):
    """A table of words (Thermostat's QoE issues layout): first column is the row header, all cells left aligned."""
    th = "".join(f'<th scope="col" style="padding: 8px; font-weight: 500; text-align: left">{h}</th>' for h in head)
    out = [f'<div style="overflow-x: auto">\n<table style="width: 100%; border-collapse: collapse; font-size: 13px; min-width: {min_width}px">',
           f'<thead><tr style="color: #475467">{th}</tr></thead>', "<tbody>"]
    for r in rows:
        cells = "".join(f'<td style="padding: 10px 8px; text-align: left; vertical-align: top; line-height: 1.5">{c}</td>' for c in r[1:])
        out.append(f'<tr style="border-top: 1px solid #EEF0F3"><th scope="row" style="padding: 10px 8px; text-align: left; font-weight: 600; vertical-align: top; white-space: nowrap">{r[0]}</th>{cells}</tr>')
    out += ["</tbody>", "</table>", "</div>"]
    return "\n".join(out)


def chip(text, kind="HIGH"):
    bg, fg = PRI.get(kind, PILL.get(kind, ("#EEF0F3", "#344054")))
    return f'<span style="flex: none; padding: 2px 8px; height: 20px; border-radius: 4px; font-size: 11px; font-weight: 700; background: {bg}; color: {fg}">{text}</span>'


def pill(text):
    bg, fg = PILL.get(text, ("#EEF0F3", "#344054"))
    return f'<span style="padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: {bg}; color: {fg}">{text}</span>'


# ---------- blocks ----------

def case_block(case, label, value, lines, ol_title, items, link="Model.dc.html"):
    bg, border, col = CASE_STYLE[case]
    spans = "\n".join(f'<span style="font-size: 13px; color: #475467">{t}</span>' for t in lines)
    lis = "\n".join(f'<li style="line-height: 1.5"><b>{b}</b> {t}</li>' for b, t in items)
    return (f'<div data-case="{case}" style="display: flex; flex-wrap: wrap; gap: 16px; align-items: stretch">\n'
            f'<div style="flex: 1 1 260px; background: {bg}; border: 1px solid {border}; border-radius: 10px; padding: 18px; display: flex; flex-direction: column; gap: 6px">\n'
            f'<span style="font-size: 12px; font-weight: 600; color: {col}">{label}</span>\n'
            f'<span style="font-size: 36px; font-weight: 700; {MONO}; color: #101828">{value}</span>\n{spans}\n'
            f'<a href="{link}" style="font-size: 13px; font-weight: 600">See how this price is built</a>\n</div>\n'
            '<div style="flex: 2 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 8px">\n'
            f'<span style="font-size: 13px; font-weight: 600">{ol_title}</span>\n'
            f'<ol style="margin: 0; padding-left: 20px; font-size: 13px; display: flex; flex-direction: column; gap: 6px">\n{lis}\n</ol>\n</div>\n</div>')


def kpi(title, value, sub, src, review=False):
    tag = '<span style="padding: 2px 8px; border-radius: 999px; background: #FFF4E5; color: #9A3412; font-size: 11px; font-weight: 700">REVIEW</span>' if review else ""
    return ('<div style="background: #FFFFFF; border: 1px solid #E3E6EB; border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 8px">\n'
            f'<span style="font-size: 15px; font-weight: 700; color: #101828">{title}</span>\n'
            f'<div style="display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap">\n<span style="font-size: 26px; font-weight: 700; {MONO}">{value}</span>\n{tag}\n</div>\n'
            f'<span style="font-size: 12px; color: #475467">{sub}</span>\n'
            f'<span style="font-size: 11px; color: #475467; border-top: 1px solid #EEF0F3; padding-top: 8px; {MONO}; overflow-wrap: anywhere">{src}</span>\n</div>')


def kpi_grid(tiles, minw=200):
    return f'<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax({minw}px, 1fr)); gap: 12px">\n' + "\n".join(tiles) + "\n</div>"


def gate(code, title, sub, status):
    return ('<div style="display: flex; gap: 12px; align-items: center; padding: 10px 0; border-top: 1px solid #EEF0F3">\n'
            f'<span style="width: 36px; height: 36px; border-radius: 8px; background: #EEF0F3; display: flex; align-items: center; justify-content: center; font-weight: 700; {MONO}">{code}</span>\n'
            f'<div style="flex: 1; display: flex; flex-direction: column; gap: 2px"><span style="font-weight: 600">{title}</span><span style="font-size: 12px; color: #475467">{sub}</span></div>\n'
            f'{pill(status)}\n</div>')


def exception(pri, title, sub):
    return ('<div style="display: flex; gap: 10px; padding: 10px 0; border-top: 1px solid #EEF0F3">\n'
            f'{chip(pri, pri)}\n'
            f'<div style="display: flex; flex-direction: column; gap: 2px"><span style="font-weight: 600">{title}</span><span style="font-size: 12px; color: #475467">{sub}</span></div>\n</div>')


def legend(items):
    out = []
    for kind, text in items:
        sw = {"range": '<span style="flex: none; width: 24px; height: 12px; border-radius: 2px; background: #E8EEFC; border: 1.5px solid #1D4ED8"></span>',
              "base": '<span style="flex: none; width: 3px; height: 16px; background: #101828"></span>',
              "adviser": '<span style="flex: none; width: 24px; height: 12px; border-radius: 2px; border: 1.5px dashed #98A2B3"></span>',
              "client": '<span style="flex: none; width: 0; height: 16px; border-left: 2px dashed #9A3412"></span>'}[kind]
        out.append(f'<span style="display: flex; gap: 8px; align-items: center; font-size: 13px; color: #344054; line-height: 1.4">{sw}{text}</span>')
    return '<div style="display: flex; flex-wrap: wrap; gap: 8px 20px">\n' + "\n".join(out) + "\n</div>"


def chart_stub(key):
    """Placeholder SVG; tools/charts/update_charts.py draws the chart from its table."""
    return f'<div style="overflow-x: auto">\n<svg viewBox="0 0 1 1" width="100%" role="img" aria-labelledby="c-{key}-t c-{key}-d"><title id="c-{key}-t">chart</title><desc id="c-{key}-d">chart</desc></svg>\n</div>'


def refs(rows, book):
    """Workpaper references: (figure, value, cell, how it is built)."""
    return text_table(["Figure", "Value", "Workpaper cell", "How it is built"],
                      [(f, f'<span style="{MONO}">{v}</span>', f'<span style="{MONO}; font-size: 12px">{book} › {c}</span>', h) for f, v, c, h in rows], min_width=860)
