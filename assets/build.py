#!/usr/bin/env python3
"""Writes the README images. Run: python3 assets/build.py

One file each, made to read on a white page and on a dark one. A README cannot
know the page's theme: a <picture> with prefers-color-scheme follows the
visitor's operating system, not the theme of the site, so on a mismatch the
wrong variant shows. So every image carries its own white card and uses the
light-page colours."""
import json
import os
from xml.sax.saxutils import escape as e

HERE = os.path.dirname(os.path.abspath(__file__))
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
BRAND = "#16a34a"
# Figure colours, on the figure's own white card.
T = dict(text="#1f2328", muted="#424a53", grid="#7f7f7f", box="#ffffff", edge="#afb8c1",
         app="#f6f8fa", app_edge="#d1d9e0", ours="#eaf7ee", page="#ffffff")
INK = "#111111"


def text(x, y, s, fill, size=13, weight=400, anchor="start", style="normal"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'font-style="{style}" text-anchor="{anchor}">{e(s)}</text>')


def svg(w, h, body, label, card=None):
    """`card` is the padding (x, y) of a white rounded card drawn behind the figure."""
    px, py = card or (0, 0)
    back = f'<rect x="{-px}" y="{-py}" width="{w + 2 * px}" height="{h + 2 * py}" rx="10" fill="#ffffff"/>' if card else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-px} {-py} {w + 2 * px} {h + 2 * py}" '
            f'width="{w + 2 * px}" height="{h + 2 * py}" '
            f'font-family="{SANS}" role="img" aria-label="{e(label)}">{back}{body}</svg>\n')


# Estera's logo (mark and wordmark), as the company publishes it. 106 x 32, letter baseline at y=27.06.
ESTERA_LOGO = ['M35.066 5.043h11.991c.528 0 1.118-.032 1.46-.219l.9 5.335h-.061c-1.553-2.964-3.23-4.368-6.71-4.368H39.54V15.4h2.423c2.516 0 3.292-.562 4.348-3.463h.063v7.175h-.063c-1.056-2.87-1.832-2.995-4.348-2.995H39.54v10.014h3.54c3.48 0 5.406-1.529 6.99-4.929h.062l-.838 5.678H35.067v-.063c1.49-.624 1.77-1.715 1.77-3.774V8.88c0-2.06-.28-3.151-1.77-3.775v-.063Z', 'M55.48 12.03c-1.553 0-2.454 1.092-2.454 2.496 0 1.466.56 2.277 3.262 3.182 3.355 1.092 4.722 2.558 4.722 4.898 0 3.088-2.485 4.586-4.97 4.586-1.864 0-2.858-.78-3.697-.78-.497 0-.932.343-1.243.78l-.31-5.928h.062c1.15 3.245 2.95 5.304 5.187 5.304 1.647 0 2.796-1.155 2.796-2.902 0-1.871-1.336-2.526-3.634-3.338-2.982-1.06-4.225-2.34-4.225-4.679 0-2.714 2.175-4.242 4.504-4.242 1.709 0 2.485.78 3.386.78.528 0 .901-.313 1.367-.78v5.116h-.093c-.963-2.559-2.578-4.493-4.66-4.493Zm13.975 9.952h.249c-.155 3.15-1.18 5.21-3.728 5.21-2.174 0-3.479-1.404-3.479-4.368V12.53h-1.864v-.187c2.423-.592 3.852-2.9 4.256-5.99h.249v5.366h4.1l-.155.812h-3.945V22.7c0 2.027.59 2.932 1.801 2.932 1.336 0 2.206-1.248 2.516-3.65Z', 'M75.82 11.406c3.82 0 5.528 2.964 5.528 7.27h-9.07c0 4.117 1.553 7.08 4.566 7.08 1.926 0 3.541-1.216 4.318-3.805l.186.062c-.497 3.307-2.454 5.179-5.467 5.179-3.448 0-6.368-2.902-6.368-7.893 0-4.648 2.89-7.893 6.306-7.893Zm-3.511 6.583h6.275c0-3.151-.373-5.959-2.796-5.959-1.833 0-3.324 2.465-3.48 5.959Z', 'M89.365 15.836c.466-.156.87-.624.87-1.279 0-.81-.528-1.341-1.491-1.341-1.678 0-3.2 2.558-3.2 5.833v4.649c0 2.059.715 2.527 2.237 3.12v.062h-6.462v-.063c1.336-.624 1.585-1.123 1.585-3.182V15.12c0-1.934-.404-2.745-1.77-3.338v-.063h4.41v4.555c.621-2.527 1.988-4.867 4.194-4.867 1.522 0 2.671.968 2.671 2.434 0 1.497-.994 2.37-2.05 2.37-.497 0-.87-.187-.994-.374Zm16.608 9.764v.063c-.434.811-1.242 1.466-2.547 1.466-1.522 0-2.423-1.03-2.547-2.683 0-.062-.062-.904-.062-1.091-.28 2.058-2.081 3.743-4.287 3.743-2.112 0-3.883-1.248-3.883-3.712 0-3.182 3.2-4.118 6.368-4.898l1.771-.406v-2.714c0-1.903-.901-3.369-2.858-3.369-1.74 0-2.547 1.03-2.547 2.309 0 1.06.528 1.747 1.46 1.747a.96.96 0 0 0 .404-.094c-.187.905-.901 1.373-1.771 1.373-1.243 0-2.175-.811-2.175-2.278 0-2.09 2.082-3.65 4.815-3.65 3.448 0 5.436 1.404 5.436 4.774 0 3.15-.093 5.74-.093 7.611 0 1.466.622 2.122 1.616 2.122.372 0 .683-.125.9-.312Zm-5.187-6.894-1.491.343c-2.454.593-3.945 1.591-3.945 3.869 0 1.747.932 2.59 2.298 2.59 1.585 0 3.045-1.28 3.107-3.932l.031-2.87Z', 'M30.187.011a.045.045 0 0 1 .063.002.046.046 0 0 1 .001.063 22.929 22.929 0 0 0-5.686 15.12 22.929 22.929 0 0 0 5.686 15.12.046.046 0 0 1-.002.063.045.045 0 0 1-.062.002 22.717 22.717 0 0 0-15.056-5.712A22.717 22.717 0 0 0 .076 30.381a.045.045 0 0 1-.063-.002.046.046 0 0 1-.002-.063 22.926 22.926 0 0 0 5.687-15.12A22.926 22.926 0 0 0 .011.076.046.046 0 0 1 .013.013.045.045 0 0 1 .076.011a22.72 22.72 0 0 0 15.055 5.71A22.72 22.72 0 0 0 30.187.012Zm-9.434 9.54a.017.017 0 0 0-.023-.001 8.447 8.447 0 0 1-5.599 2.123A8.448 8.448 0 0 1 9.533 9.55a.017.017 0 0 0-.024.024 8.524 8.524 0 0 1 2.115 5.622c0 2.07-.752 4.07-2.115 5.622a.017.017 0 0 0 .001.023.017.017 0 0 0 .023.001 8.446 8.446 0 0 1 5.598-2.124c2.062 0 4.052.756 5.599 2.124a.017.017 0 0 0 .023 0 .017.017 0 0 0 0-.024 8.526 8.526 0 0 1-2.114-5.622c0-2.07.752-4.069 2.114-5.622a.017.017 0 0 0 0-.023Z']
# The logo text as outlines, so it looks the same on every machine. See the note in the file.
WORDMARK = json.load(open(os.path.join(HERE, "wordmark-paths.json"), encoding="utf-8"))


def wordmark():
    name, tag, by = WORDMARK["name"], WORDMARK["tag"], WORDMARK["by"]
    pad, k = 4, 0.68  # k scales Estera's logo so its x-height matches the word "by"
    b1 = pad - name["top"]  # baseline of the name
    b2, b3 = b1 + 44, b1 + 86  # baselines of the tagline and of the "by Estera" line
    put = lambda o, y, fill: f'<path transform="translate({pad} {y:.2f})" fill="{fill}" d="{o["d"]}"/>'
    # The name and the tagline share one width; the "by Estera" line is centered under them.
    bx = pad + (name["w"] - (by["w"] + 7 + 106 * k)) / 2
    b = put(name, b1, INK) + put(tag, b2, INK)
    b += f'<path transform="translate({bx:.2f} {b3:.2f})" fill="{T["text"]}" d="{by["d"]}"/>'
    logo = "".join(f'<path d="{d}"/>' for d in ESTERA_LOGO)
    b += (f'<g transform="translate({bx + by["w"] + 7:.2f} {b3 - 27.06 * k:.2f}) scale({k})" '
          f'fill="{INK}" fill-rule="evenodd">{logo}</g>')
    return svg(round(name["w"] + 2 * pad), round(b3 + 6 + pad), b, "noclaim: tool call or it didn't happen. By Estera.",
               card=(28, 20))


CHART_ALT = ("Replies that told the customer the update was saved when no tool was called. Current models, thinking off: Claude "
             "Haiku 5.5 55 of 200, Claude Haiku 4.5 28 of 200, Claude Sonnet 5 20 of 200, Claude Sonnet 4.6 1 of 200. Current models, "
             "thinking on: Claude Haiku 5.5, Claude Sonnet 5.6, Claude Opus 5.6 and Claude Sonnet 5.5 0 of 200 each. Older "
             "models: gpt-4.1-nano 66 of 200, gpt-4o-mini 62 of 200, Gemini 2.5 Flash 3 of 100. With noclaim, the seven that failed: "
             "0 of 1300.")
OLDER = "#9aa4ad"
CHART = [
    ("Current models, thinking off", BRAND, [("Claude Haiku 5.5", 55, 200), ("Claude Haiku 4.5", 28, 200),
                                             ("Claude Sonnet 5", 20, 200), ("Claude Sonnet 4.6", 1, 200)]),
    ("Current models, thinking on", BRAND, [("Claude Haiku 5.5", 0, 200), ("Claude Sonnet 5.6", 0, 200),
                                            ("Claude Opus 5.6", 0, 200), ("Claude Sonnet 5.5", 0, 200)]),
    ("Older models", OLDER, [("gpt-4.1-nano", 66, 200), ("gpt-4o-mini", 62, 200), ("Gemini 2.5 Flash", 3, 100)]),
    ("With noclaim", BRAND, [("the seven that failed", 0, 1300)]),
]


def chart(t=T):
    x0, full, top = 250, 480, 0.40  # the axis ends at 40%
    y, rows = 8, ""
    for title, color, models in CHART:
        rows += text(x0 - 8, y + 12, title, t["muted"], 12, 600, anchor="end")
        y += 20
        bold = 700 if title == "With noclaim" else 400
        for name, k, n in models:
            w = full * (k / n) / top
            if w:
                rows += f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="14" fill="{color}"/>'
            rows += text(x0 - 8, y + 11.5, name, t["text"], 13, bold, anchor="end")
            rows += text(x0 + w + 8, y + 11.5, f"{k} of {n}", t["text"], 13, bold)
            y += 20
        y += 8
    grid = ""
    for i in range(5):
        x = x0 + full * i / 4
        grid += f'<rect x="{x}" y="8" width="1" height="{y - 10}" fill="{t["grid"]}" fill-opacity="0.25"/>'
        grid += text(x, y + 14, f"{10 * i}%", t["text"], 13, anchor="middle")
    return svg(800, y + 24, grid + rows, CHART_ALT, card=(0, 6))


def schema(t=T):
    def node(x, y, label, w=104, dashed=False, muted=False):
        dash = ' stroke-dasharray="4 3"' if dashed else ""
        return (f'<rect x="{x + .5}" y="{y + .5}" width="{w}" height="30" rx="5" fill="{t["box"]}" stroke="{t["edge"]}"{dash}/>'
                + text(x + w / 2, y + 19.5, label, t["muted"] if muted else t["text"], 11.5, anchor="middle"))

    def group(x, y, w, h, label, ours=False):
        lw = 7 * len(label) + 18
        return (f'<rect x="{x + .5}" y="{y + .5}" width="{w}" height="{h}" rx="8" fill="{t["ours"] if ours else t["app"]}" '
                f'stroke="{BRAND if ours else t["app_edge"]}"/>'
                f'<rect x="{x + 14.5}" y="{y - 9.5}" width="{lw}" height="19" rx="9.5" fill="{t["page"]}" stroke="{BRAND if ours else t["app_edge"]}"/>'
                + text(x + 14 + lw / 2, y + 4, label, t["text"], 11, 600 if ours else 400, anchor="middle"))

    def arrow(d, color=None):
        return f'<path d="{d}" fill="none" stroke="{color or t["muted"]}" stroke-width="1.2" stroke-linejoin="round" marker-end="url(#a{"g" if color else ""})"/>'

    def half(x, ours):
        b = text(x + 190, 16, "With noclaim" if ours else "Without noclaim", t["text"], 14, style="italic", anchor="middle")
        b += group(x, 44, 378, 62, "your agent")
        b += node(x + 16, 62, "customer message", 116) + node(x + 160, 62, "LLM", 60) + node(x + 248, 62, "reply: \"Noted!\"", 116)
        b += arrow(f"M{x + 133} 77h23") + arrow(f"M{x + 221} 77h23")
        if not ours:
            b += arrow(f"M{x + 306} 107v30")
            b += text(x + 306, 156, "sent to the customer", t["text"], 11.5, anchor="middle")
            b += node(x + 16, 222, "tool: add_ticket_note", 150, dashed=True, muted=True)
            b += text(x + 178, 241.5, "never called, the team sees nothing", t["muted"], 11.5)
            return b
        b += group(x, 134, 378, 62, "noclaim", ours=True)
        b += node(x + 16, 152, "does it claim an action?", 160) + node(x + 220, 152, "force the tool call", 144)
        b += arrow(f"M{x + 306} 93v10h-210v45", BRAND) + arrow(f"M{x + 177} 167h39", BRAND)
        b += text(x + 198, 162, "yes", t["muted"], 10.5, anchor="middle")
        b += node(x + 16, 222, "tool: add_ticket_note", 150)
        b += arrow(f"M{x + 292} 183v54h-122", BRAND)
        b += text(x + 16, 270, "then the reply is written from the tool's result", t["muted"], 11.5)
        return b

    defs = (f'<defs><marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M1 1l6 3l-6 3" fill="none" stroke="{t["muted"]}" stroke-width="1.2"/></marker>'
            f'<marker id="ag" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M1 1l6 3l-6 3" fill="none" stroke="{BRAND}" stroke-width="1.2"/></marker></defs>')
    return svg(800, 280, defs + half(0, False) + half(421, True),
               "Without noclaim, the agent's reply says Noted and goes to the customer while the tool is never called. "
               "With noclaim, the reply is checked, the tool call is forced, and the reply is written from the tool's result.",
               card=(18, 16))


for name, fn in (("wordmark", wordmark), ("chart", chart), ("schema", schema)):
    with open(os.path.join(HERE, f"{name}.svg"), "w", encoding="utf-8") as f:
        f.write(fn())
