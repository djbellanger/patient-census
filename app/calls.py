"""Story 7.6: the people who call during onboarding, and what they say.

Each checklist task has one caller and one line in onboarding_calls.json.
A call sets the scene for the next task. It never gives the answer.

Everyone here is invented. The portraits are drawn in code.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import base64
import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

CALLS_FILE = Path(__file__).with_name("onboarding_calls.json")


@dataclass(frozen=True)
class Person:
    role: str
    skin: str
    hair: str
    style: str       # short, bun, long, curly, or bald
    top: str
    glasses: bool = False


PEOPLE = {
    "Theo": Person("Senior analyst, your lead", "#8d5a3c", "#2a1c16", "bald", "#2f4858", True),
    "Sam": Person("IT Service Desk", "#f0c8a6", "#b5582e", "short", "#5b4b8a"),
    "Dana": Person("Nursing Leadership", "#e8b48c", "#6f6a68", "long", "#7a2e4d"),
    "Kelly": Person("Registered nurse, med-surg", "#f3cdb0", "#d9a441", "bun", "#2e86ab"),
    "Priya": Person("Nursing Informatics", "#b9794f", "#1d1513", "long", "#d1603d", True),
    "Marcus": Person("Pharmacy", "#5f3b27", "#17100d", "short", "#f4f7f7"),
    "Renee": Person("Change Advisory Board", "#7a4a30", "#2b1a14", "curly", "#3f6b4f"),
}

HAIR_BEHIND = {
    "long": '<path d="M27 48c0-22 9-32 23-32s23 10 23 32v26H27z" fill="{h}"/>',
    "curly": '<g fill="{h}"><circle cx="30" cy="38" r="13"/><circle cx="70" cy="38" r="13"/><circle cx="50" cy="26" r="18"/>'
             '<circle cx="28" cy="52" r="9"/><circle cx="72" cy="52" r="9"/></g>',
    "bun": '<circle cx="50" cy="13" r="9" fill="{h}"/>',
}
HAIR_FRONT = {
    "short": '<path d="M31 43c-2-18 7-26 20-26s21 9 18 26c-3-8-7-11-12-12-9 1-18 0-22 3-2 2-3 5-4 9z" fill="{h}"/>',
    "long": '<path d="M31 44c0-17 8-25 19-25s19 8 19 25c-5-9-12-13-20-14-7 2-14 6-18 14z" fill="{h}"/>',
    "bun": '<path d="M31 43c0-16 8-24 19-24s19 8 19 24c-4-8-11-12-19-12s-15 4-19 12z" fill="{h}"/>',
    "curly": '<g fill="{h}"><circle cx="38" cy="28" r="8"/><circle cx="50" cy="25" r="9"/><circle cx="62" cy="28" r="8"/></g>',
    "bald": '<path d="M36 57c1 12 7 17 14 17s13-5 14-17c-3 6-8 6-14 6s-11 0-14-6z" fill="{h}"/>',
}


def calls():
    """{task id: (caller, what they say)}"""
    return {k: tuple(v) for k, v in json.loads(CALLS_FILE.read_text(encoding="utf-8")).items()}


def portrait(name):
    """A small drawn portrait, as an address an <img> can show."""
    p = PEOPLE[name]
    beard = p.style == "bald"
    glasses = ('<g fill="none" stroke="#1c2b2e" stroke-width="2"><circle cx="42" cy="47" r="6.5"/>'
               '<circle cx="58" cy="47" r="6.5"/><path d="M48.5 47h3"/></g>') if p.glasses else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#bfe3de"/>'
           + HAIR_BEHIND.get(p.style, "").format(h=p.hair)
           + f'<path d="M14 100c2-20 16-26 36-26s34 6 36 26z" fill="{p.top}"/>'
           f'<path d="M41 62h18v13c-3 6-15 6-18 0z" fill="{p.skin}"/>'
           f'<ellipse cx="50" cy="47" rx="19" ry="23" fill="{p.skin}"/>'
           + HAIR_FRONT[p.style].format(h=p.hair)
           + '<g fill="#1c1210"><circle cx="42" cy="47" r="2.3"/><circle cx="58" cy="47" r="2.3"/></g>'
           f'<path d="M43 {60 if not beard else 61}q7 6 14 0" fill="none" stroke="{"#fff" if beard else "#7c2f25"}" '
           f'stroke-width="2.4" stroke-linecap="round"/>{glasses}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


CSS = """<style>
.cl{font-family:Figtree,"Segoe UI",system-ui,sans-serif;line-height:1.4}
.cl *{box-sizing:border-box}
.cl-ring{background:#00616b;color:#fff;border-radius:14px;text-align:center;padding:26px 20px 24px}
.cl-face{width:132px;height:132px;margin:14px auto 16px;position:relative}
.cl img{display:block;border-radius:50%;border:4px solid #fff;max-width:none}
.cl-face img{width:132px;height:132px;position:relative}
.cl-face:before,.cl-face:after{content:"";position:absolute;inset:0;border-radius:50%;background:#ffb59f66;animation:cl 1.8s ease-out infinite}
.cl-face:after{animation-delay:.9s}.cl-face img{z-index:1}
@keyframes cl{from{transform:scale(1);opacity:.9}to{transform:scale(1.45);opacity:0}}
.cl-name{font-size:27px;font-weight:800;line-height:1.1}.cl-role{font-size:16px}
.cl-line{display:grid;grid-template-columns:72px minmax(0,1fr);gap:16px;align-items:start}
.cl-line img{width:72px;height:72px;border-color:#00808b}
.cl-say{background:#dff1ee;color:#0c2b2f;border-radius:4px 14px 14px 14px;padding:12px 16px;font-size:17px;margin-top:6px}
@media(prefers-reduced-motion:reduce){.cl-face:before,.cl-face:after{animation:none;opacity:0}}
</style>"""


def ringing(name):
    return (f'{CSS}<div class="cl"><div class="cl-ring"><div>Incoming call</div><div class="cl-face">'
            f'<img src="{portrait(name)}" alt=""></div><div class="cl-name">{escape(name)}</div>'
            f'<div class="cl-role">{escape(PEOPLE[name].role)}</div></div></div>')


def talking(name, line):
    return (f'{CSS}<div class="cl"><div class="cl-line"><img src="{portrait(name)}" alt=""><div>'
            f'<b>{escape(name)}</b>, {escape(PEOPLE[name].role)}<div class="cl-say">{escape(line)}</div></div></div></div>')
