"""Story 6.5: the made-up hospital's look, shared by the pages.

Colors and fonts come from .streamlit/config.toml. This module holds the
pieces Streamlit has no widget for: the welcome banner with the ID badge,
the nine-day route, and the ticket card. Anything a person typed is
escaped before it goes into the HTML.

Wasatch Valley Health is invented, and the badge and sidebar say so.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import re
from html import escape

import query_runner
from calls import PEOPLE

HOSPITAL = "Wasatch Valley Health"
TEAM = "Clinical Applications"
LOGO = query_runner.ROOT / "assets" / "logo.svg"
MARK = query_runner.ROOT / "assets" / "logo_mark.svg"
TICKET = re.compile(r'Ticket (#\d+), from (\w+)[^:]*: "(.+)"', re.DOTALL)

CSS = """<style>
.wv{font-family:Figtree,"Segoe UI",system-ui,sans-serif;line-height:1.45}
.wv *{box-sizing:border-box}
.wv-hero{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:28px;align-items:center;background:#00616b;color:#fff;border-radius:14px;padding:0 34px;overflow:hidden}
.wv-hero>div:first-child{padding:30px 0}
.wv-org{font-size:15px;font-weight:600}.wv-hi{font-size:34px;font-weight:800;line-height:1.1;margin:10px 0 8px}
.wv-sub{font-size:17px;max-width:46ch}.wv-bar{height:10px;border-radius:9px;background:#004a52;margin:20px 0 6px;max-width:420px;overflow:hidden}
.wv-bar i{display:block;height:100%;background:#ffb59f;border-radius:9px}.wv-num{font-size:15px;font-weight:600}
.wv-badge{width:190px;position:relative;padding:62px 0 22px}
.wv-badge:before{content:"";position:absolute;top:0;left:84px;width:22px;height:58px;background:#e4512f}
.wv-badge:after{content:"";position:absolute;top:50px;left:78px;width:34px;height:16px;border-radius:4px;background:#c9d8d9}
.wv-card{background:#fff;color:#0c2b2f;border-radius:12px;overflow:hidden;text-align:center;box-shadow:7px 8px 0 #003d44}
.wv-top{background:#e4512f;color:#fff;font-weight:700;font-size:14px;padding:12px 6px 8px}
.wv-pic{width:66px;height:74px;margin:12px auto 8px;border-radius:8px;background:#bfe3de;color:#00616b;font-size:28px;font-weight:800;display:grid;place-items:center}
.wv-name{font-size:18px;font-weight:800;line-height:1.15;padding:0 10px;overflow-wrap:anywhere}.wv-role{font-size:13px;padding:3px 8px 0}
.wv-code{height:22px;margin:9px 26px 4px;background:repeating-linear-gradient(90deg,#0c2b2f 0 2px,#fff 2px 5px,#0c2b2f 5px 9px,#fff 9px 11px,#0c2b2f 11px 12px,#fff 12px 16px)}
.wv-fine{font-size:12px;padding-bottom:9px}
.wv ol.wv-route{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));list-style:none;margin:26px 0 4px!important;padding:0!important}
.wv-route li{position:relative;padding:36px 8px 0 0;margin:0;font-size:13px;line-height:1.25}.wv-route b{display:block;font-size:15px}
.wv-route li:before{content:"";position:absolute;top:9px;left:0;right:0;height:8px;background:#6fa9a6}
.wv-route li:last-child:before{right:auto;width:14px}
.wv-route li:after{content:"";position:absolute;top:0;left:0;width:26px;height:26px;border-radius:50%;background:#fff;border:6px solid #00808b;color:#fff;font-size:14px;font-weight:800;line-height:26px;text-align:center}
.wv-route .done:after{content:"\\2713";background:#00808b;border:0}.wv-route .now:after{border-color:#e4512f;box-shadow:0 0 0 4px #e4512f44}
.wv-ticket{border:1px solid #6fa9a6;border-radius:10px;overflow:hidden}
.wv-head{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center;background:#00616b;color:#fff;padding:10px 18px;font-weight:700}
.wv-state{margin-left:auto;background:#fff;color:#0c2b2f;border-radius:99px;padding:2px 12px;font-size:13px}
.wv-from{padding:14px 18px 0;font-size:14px}.wv-from b{font-size:16px}.wv-ask{padding:6px 18px 18px;font-size:18px;max-width:70ch}
@media(max-width:760px){.wv-hero{grid-template-columns:1fr;padding:0 20px}.wv-badge{display:none}.wv ol.wv-route{grid-template-columns:1fr}.wv-route li{padding:2px 0 14px 40px}.wv-route li:before{top:0;bottom:0;left:9px;right:auto;width:8px}.wv-route li:last-child:before{width:8px;bottom:auto;height:14px}}
</style>"""


def initials(name):
    words = re.findall(r"\w+", name)
    return "".join(w[0] for w in (words[:1] + words[1:][-1:])).upper() or "?"


def greeting(hour):
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"


def badge(name):
    return (f'<div class="wv-badge"><div class="wv-card"><div class="wv-top">{HOSPITAL}</div>'
            f'<div class="wv-pic">{escape(initials(name))}</div><div class="wv-name">{escape(name)}</div>'
            '<div class="wv-role">Clinical Applications Analyst</div><div class="wv-code"></div>'
            '<div class="wv-fine">Training badge</div></div></div>')


def banner(title, text, extra="", name=None):
    return (f'{CSS}<div class="wv"><div class="wv-hero"><div><div class="wv-org">{HOSPITAL}, {TEAM}</div>'
            f'<div class="wv-hi">{escape(title)}</div><div class="wv-sub">{escape(text)}</div>{extra}</div>'
            f'{badge(name) if name else ""}</div></div>')


def progress(done, total):
    return (f'<div class="wv-bar"><i style="width:{done / total * 100:.0f}%"></i></div>'
            f'<div class="wv-num">{done} of {total} tasks done</div>')


def route(days, finished, current):
    """days: titles in order. finished: set of positions. current: the open one."""
    stops = "".join(
        f'<li class="{"done" if n in finished else ""}{" now" if n == current else ""}">'
        f'<b>Day {n + 1}</b>{escape(title)}</li>' for n, title in enumerate(days))
    return f'{CSS}<div class="wv"><ol class="wv-route">{stops}</ol></div>'


def steps(names, current):
    """The stages of a ticket, drawn like the nine-day route."""
    stops = "".join(f'<li class="{"done" if n < current else "now" if n == current else ""}"><b>{escape(s)}</b></li>'
                    for n, s in enumerate(names))
    return (f'{CSS}<div class="wv"><ol class="wv-route" style="grid-template-columns:repeat({len(names)},minmax(0,1fr))">'
            f'{stops}</ol></div>')


def ticket_card(heading, state, sender, ask):
    return (f'{CSS}<div class="wv"><div class="wv-ticket"><div class="wv-head"><span>{escape(heading)}</span>'
            f'<span class="wv-state">{escape(state)}</span></div>'
            f'<div class="wv-from"><b>{escape(sender)}</b><br>{PEOPLE[sender].role}</div>'
            f'<div class="wv-ask">{escape(ask)}</div></div></div>')


def ticket(goal, resolved):
    """A ticket card when the day's goal is a requester's ticket, otherwise None."""
    match = TICKET.search(goal)
    if not match:
        return None
    number, sender, ask = match.groups()
    return ticket_card(f"Ticket {number}", "Resolved" if resolved else "Open", sender, ask)
