"""Zach 'Selected work' template: builds 1080x1350 slides from a JSON spec and renders PNGs.
Usage: python3 build_z2.py spec.json OUTDIR PREFIX
"""
import sys, json, os, asyncio, html
from playwright.async_api import async_playwright

SKILL = "/home/claude/skill5/zach-pharma-post"
FONTS = f"{SKILL}/.render/node_modules/@fontsource"
BOOK = f"{SKILL}/assets/book_cutout.png"
NAVY, CREAM, LIME, INK, MUTED_D, MUTED_L = "#121729", "#F4F1EA", "#D4F64F", "#121729", "#B9BED0", "#4A4F60"
if os.environ.get("THEME") == "orange":
    NAVY, CREAM, LIME, INK, MUTED_D, MUTED_L = "#1A1A1A", "#F0EEE9", "#E05A4B", "#1A1A1A", "#C9C6BF", "#3A3A3A"
RULE_D, RULE_L = ("#3A3A3A", "#D8D4CB") if os.environ.get("THEME") == "orange" else ("#2E3550", "#D9D4C7")

def face(fam, pkg, w, style="normal"):
    return (f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{style};"
            f"src:url('file://{FONTS}/{pkg}/files/{pkg}-latin-{w}-{style}.woff2') format('woff2')}}")
FACES = "\n".join([face("DM Sans", "dm-sans", w) for w in (400, 500, 700)] +
                  [face("Courier Prime", "courier-prime", 700), face("Courier Prime", "courier-prime", 400)])

def H(t): return html.escape(t).replace("\n", "<br>")
def qbold(t):
    if '?' in t:
        a, b = t.split('?', 1)
        return f'<b style="font-weight:700">{H(a)}?</b>{H(b)}'
    return H(t)

def frame(bg, fg, rule, label, n, total, body, foot_left, label_sq=None):
    sq = label_sq or (LIME if bg != LIME else INK)
    return f"""<div style="width:1080px;height:1350px;box-sizing:border-box;padding:72px 76px 56px;background:{bg};color:{fg};
font-family:'DM Sans',sans-serif;display:flex;flex-direction:column">
<div style="display:flex;align-items:center;gap:14px;padding-bottom:26px;border-bottom:2px solid {rule}">
<span style="width:14px;height:14px;background:{sq};display:inline-block"></span>
<span style="font-family:'Courier Prime',monospace;font-weight:700;font-size:26px;letter-spacing:0.12em">{H(label)}</span></div>
<div style="flex:1;display:flex;flex-direction:column;padding-top:44px">{body}</div>
<div style="display:flex;justify-content:space-between;align-items:flex-end;gap:40px;padding-top:24px;border-top:2px solid {rule}">
<span style="font-size:30px;line-height:1.3;max-width:800px">{foot_left}</span>
<span style="font-family:'Courier Prime',monospace;font-weight:700;font-size:26px;letter-spacing:0.12em;white-space:nowrap">{n:02d} / {total:02d}</span></div></div>"""

def big(t, size=128, color=None, mt=0):
    c = f"color:{color};" if color else ""
    return f'<h1 style="margin:{mt}px 0 0;font-weight:700;font-size:{size}px;line-height:0.98;letter-spacing:-0.035em;text-wrap:balance;{c}">{H(t)}</h1>'

def slide(s, n, total):
    t = s["type"]
    if t == "cover":
        body = (big(s["headline"], s.get("size", 120)) + big(s["lime"], s.get("size", 120), LIME, 6) +
                f'<div style="margin:auto 0 40px;padding-left:26px;border-left:8px solid {LIME}">'
                f'<p style="margin:0;font-size:40px;line-height:1.3;color:{MUTED_D}">{H(s["sub"])}</p></div>')
        foot = f'<span style="color:{LIME};font-weight:700;letter-spacing:0.08em">SWIPE →</span>'
        return frame(NAVY, "#F4F1EA", RULE_D, s["label"], n, total, body, foot)
    if t == "table":
        rows = "".join(f'<div style="display:flex;align-items:center;gap:32px;padding:18px 0;border-top:2px solid {RULE_L}">'
                       f'<span style="font-weight:700;font-size:108px;line-height:0.9;width:72px;text-align:left">{H(a)}</span>'
                       f'<span style="font-weight:700;font-size:52px;line-height:1.1">{H(b)}</span></div>' for a, b in s["rows"])
        body = (big(s["headline"], s.get("size", 110)) +
                f'<p style="margin:18px 0 0;font-size:34px;line-height:1.3;color:{MUTED_L}">{H(s["sub"])}</p>'
                f'<p style="margin:28px 0 0"><span style="background:{LIME};font-weight:700;font-size:42px;padding:6px 16px">{H(s["pill"])}</span></p>'
                f'<p style="margin:36px 0 8px;font-size:36px;line-height:1.3">{H(s["lead"])}</p>{rows}'
                f'<p style="margin:0;padding-top:26px;border-top:2px solid {RULE_L};font-weight:700;font-size:50px;line-height:1.1;letter-spacing:-0.02em">{H(s["closer"])}</p>')
        return frame(CREAM, INK, RULE_L, s["label"], n, total, body, H(s["source"]), INK)
    if t == "rows":
        dark = s.get("dark", True)
        bg, fg, rule, mut = (NAVY, "#F4F1EA", RULE_D, MUTED_D) if dark else (CREAM, INK, RULE_L, INK)
        rows = "".join(f'<div style="display:flex;gap:36px;padding:{s.get("row_pad",26)}px 0;border-top:2px solid {rule}">'
                       f'<span style="flex:0 0 190px;font-family:\'Courier Prime\',monospace;font-weight:700;font-size:26px;letter-spacing:0.1em;'
                       f'{"color:"+LIME if dark else "background:"+LIME+";align-self:flex-start;padding:4px 10px;flex-basis:auto"};padding-top:8px">{H(k)}</span>'
                       f'<span style="font-size:{s.get("row_size",38)}px;line-height:1.3;text-wrap:pretty;color:{mut}">{qbold(v)}</span></div>' for k, v in s["rows"]) if s["rows"] and s["rows"][0][0] else "".join(
                       f'<p style="margin:0;padding:{s.get("row_pad",26)}px 0;border-top:2px solid {rule};font-size:{s.get("row_size",38)}px;line-height:1.3;text-wrap:pretty;color:{mut}">{H(v)}</p>' for k, v in s["rows"])
        lime_line = big(s["lime"], s.get("size", 104), LIME if dark else None, 8) if s.get("lime") else ""
        closer = (f'<p style="margin:0;padding-top:30px;border-top:2px solid {rule};margin-bottom:auto;font-weight:700;font-size:64px;letter-spacing:-0.03em;color:{LIME}">{H(s["closer"])}</p>'
                  if dark else
                  f'<p style="margin:10px 0 0;background:{INK};color:#F4F1EA;border-left:10px solid {LIME};padding:28px 34px;font-weight:700;font-size:54px;line-height:1.08;letter-spacing:-0.02em">{H(s["closer"])}</p>')
        lead = f'<p style="margin:36px 0 0;font-size:36px;line-height:1.3;color:{mut}">{H(s["lead"])}</p>' if s.get("lead") else ""
        body = big(s["headline"], s.get("size", 104)) + lime_line + lead + f'<div style="margin-top:{20 if lead else 40}px">{rows}</div>' + closer
        return frame(bg, fg, rule, s["label"], n, total, body, H(s["source"]), None if dark else INK)
    if t == "ledger":
        col = lambda v, l: (f'<div style="flex:1"><div style="font-weight:700;font-size:64px;letter-spacing:-0.03em;line-height:1">{H(v)}</div>'
                            f'<div style="margin-top:12px;font-size:32px;line-height:1.3">{H(l)}</div></div>')
        body = (big(s["statement"], s.get("size", 120)) +
                f'<div style="display:flex;gap:48px;margin-top:56px;padding-top:36px;border-top:3px solid {INK}">'
                + col(*s["left"]) + f'<div style="width:3px;background:{INK}"></div>' + col(*s["right"]) + '</div>'
                f'<p style="margin:auto 0 40px;padding-top:30px;border-top:3px solid {INK};font-weight:700;font-size:62px;line-height:1.05;letter-spacing:-0.03em">{H(s["closer"])}</p>')
        return frame(LIME, INK, INK, s["label_top"], n, total, body, H(s["source"]), INK)
    if t == "reveal":
        body = (big(s["headline"], 128) + big(s["lime"], 128, LIME, 4) +
                f'<div style="margin-top:64px;position:relative">'
                f'<div style="position:absolute;left:14px;top:14px;right:-14px;bottom:-14px;background:{LIME}"></div>'
                f'<div style="position:relative;background:{CREAM};color:{INK};display:flex;align-items:center;gap:44px;padding:40px 48px">'
                f'<img src="file://{BOOK}" style="width:300px;height:auto;display:block">'
                f'<div style="flex:1"><p style="margin:0;font-weight:700;font-size:56px;line-height:1.05;letter-spacing:-0.02em;padding-bottom:22px;border-bottom:2px solid {INK}">I write<br>the ads.</p>'
                f'<p style="margin:22px 0 0;font-weight:700;font-size:56px;line-height:1.05;letter-spacing:-0.02em">This book<br>is about me.</p></div></div></div>'
                + (f'<p style="margin:64px 0 0;font-size:38px;line-height:1.3;color:{MUTED_D}">{H(s["note"])}</p>' if s.get("note") else ''))
        return frame(NAVY, "#F4F1EA", RULE_D, s["label"], n, total, body,
                     f'<span style="color:{MUTED_D}">PILLARS / A NOVEL BY DR. ANDREW BRANDEIS</span>')

async def main(spec, out, prefix):
    s = json.load(open(spec)); slides = s["slides"]; os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1080, "height": 1350})
        for i, sl in enumerate(slides, 1):
            doc = f"<!doctype html><html><head><meta charset='utf-8'><style>{FACES} body{{margin:0}}</style></head><body>{slide(sl, i, len(slides))}</body></html>"
            open(f"{out}/{prefix}-{i}.html", "w").write(doc)
            await pg.goto(f"file://{out}/{prefix}-{i}.html"); await pg.wait_for_timeout(300)
            over = await pg.evaluate("""()=>{const r=document.body.firstElementChild;return [r.scrollHeight, r.scrollWidth]}""")
            print(f"{prefix}-{i}", "OVERFLOW" if over[0] > 1350 or over[1] > 1080 else "ok", over)
            await pg.screenshot(path=f"{out}/{prefix}-{i}.png")
        await b.close()
    from PIL import Image
    ims = [Image.open(f"{out}/{prefix}-{i}.png").resize((540, 675)) for i in range(1, len(slides) + 1)]
    sheet = Image.new("RGB", (3 * 540 + 4 * 20, 2 * 675 + 3 * 20), "#E4E2DC")
    for k, im in enumerate(ims): sheet.paste(im, (20 + (k % 3) * 560, 20 + (k // 3) * 695))
    sheet.save(f"{out}/contact-sheet.png")

asyncio.run(main(*sys.argv[1:4]))
