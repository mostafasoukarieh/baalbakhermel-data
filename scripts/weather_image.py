"""صورة نشرة الطقس اليومية (1080×1080) لفيسبوك: التاريخ، حالة الطقس، بعلبك والهرمل، اسم الموقع ورقم الهاتف.
تُرسم بصفحة HTML ثم تُلتقط بمتصفح Chrome (موجود على GitHub Actions)."""
import html, os, shutil, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
PHONE = "76 705 190"
SITE_NAME = "دليل بعلبك والهرمل"
SITE_URL = "baalbakhermel.com"

# فئة الطقس ← (خلفية، أيقونة)
def category(code):
    if code in (0, 1):
        return "sun"
    if code == 2:
        return "partly"
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code >= 95:
        return "storm"
    if code >= 51:
        return "rain"
    return "cloud"


BG = {
    "sun": "linear-gradient(165deg,#0f5e9c 0%,#2a8fd6 55%,#7cc4f2 100%)",
    "partly": "linear-gradient(165deg,#14527f 0%,#3a86c2 55%,#9ccbec 100%)",
    "cloud": "linear-gradient(165deg,#3b4f63 0%,#64809b 55%,#a9bccd 100%)",
    "fog": "linear-gradient(165deg,#56606b 0%,#8a949e 55%,#c9cfd5 100%)",
    "rain": "linear-gradient(165deg,#1f3247 0%,#3f5d7d 55%,#7f9bb6 100%)",
    "snow": "linear-gradient(165deg,#5b7fa6 0%,#9db9d6 55%,#e4eef7 100%)",
    "storm": "linear-gradient(165deg,#191f2e 0%,#3a3f5c 55%,#6b6f8f 100%)",
}

SUN = ('<g transform="translate(150 150)"><g stroke="#FFD36E" stroke-width="14" stroke-linecap="round">'
       '<line x1="0" y1="-135" x2="0" y2="-105"/><line x1="0" y1="105" x2="0" y2="135"/>'
       '<line x1="-135" y1="0" x2="-105" y2="0"/><line x1="105" y1="0" x2="135" y2="0"/>'
       '<line x1="-95" y1="-95" x2="-74" y2="-74"/><line x1="74" y1="74" x2="95" y2="95"/>'
       '<line x1="-95" y1="95" x2="-74" y2="74"/><line x1="74" y1="-74" x2="95" y2="-95"/></g>'
       '<circle r="80" fill="#FFC94A"/></g>')
CLOUD = ('<g fill="{c}"><circle cx="110" cy="190" r="55"/><circle cx="175" cy="165" r="72"/>'
         '<circle cx="240" cy="200" r="48"/><rect x="60" y="195" width="225" height="58" rx="29"/></g>')
DROPS = '<g fill="#bfe0f7">' + "".join(
    f'<path d="M{x} {y} q10 17 0 27 q-10-10 0-27z"/>' for x, y in ((110, 270), (160, 285), (210, 270), (260, 285))) + "</g>"
FLAKES = '<g fill="#fff">' + "".join(f'<circle cx="{x}" cy="{y}" r="9"/>' for x, y in ((110, 278), (165, 292), (220, 278), (270, 292))) + "</g>"
BOLT = '<path d="M180 245 L150 300 L178 300 L160 345 L215 280 L186 280 L205 245 Z" fill="#FFD36E"/>'
FOG = '<g stroke="#eef2f5" stroke-width="14" stroke-linecap="round"><line x1="60" y1="275" x2="260" y2="275"/><line x1="90" y1="305" x2="290" y2="305"/></g>'

ICONS = {
    "sun": SUN,
    "partly": '<g transform="translate(40 -30) scale(.8)">' + SUN + "</g>" + CLOUD.format(c="#ffffff"),
    "cloud": CLOUD.format(c="#f1f5f9"),
    "fog": CLOUD.format(c="#e3e8ec") + FOG,
    "rain": CLOUD.format(c="#dbe6ef") + DROPS,
    "snow": CLOUD.format(c="#ffffff") + FLAKES,
    "storm": CLOUD.format(c="#cfd5e3") + BOLT,
}

PHONE_ICON = ('<svg width="38" height="38" viewBox="0 0 24 24" fill="#F2B35B"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6'
              'l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5'
              'a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.6a1 1 0 0 1-.25 1z"/></svg>')


def build_html(date_text, cond_text, code, towns, alert):
    """towns: [(اسم, صغرى, عظمى), ...] — alert: نص قصير أو ''."""
    cat = category(code)
    f = lambda w, s="arabic": f"url(file://{FONTS}/cairo-{s}-{w}-normal.woff2)"
    cards = "".join(
        f'<div class="card"><div class="tn">{html.escape(n)}</div>'
        f'<div class="tt"><span class="mx">{mx}°</span><span class="mn">{mn}°</span></div>'
        f'<div class="tl">الصغرى · العظمى</div></div>' for n, mn, mx in towns)
    alert_html = f'<div class="alert">⚠ {html.escape(alert)}</div>' if alert else ""
    return f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:C;font-weight:400;src:{f(400)}}}
@font-face{{font-family:C;font-weight:700;src:{f(700)}}}
@font-face{{font-family:C;font-weight:900;src:{f(900)}}}
@font-face{{font-family:L;font-weight:700;src:{f(700,'latin')}}}
html,body{{margin:0;width:1080px;height:1080px;overflow:hidden}}
body{{font-family:C,L,sans-serif;color:#fff;background:{BG[cat]};position:relative}}
.wrap{{position:absolute;top:0;left:0;right:0;bottom:140px;display:flex;flex-direction:column;justify-content:space-evenly}}
.top{{text-align:center;line-height:1.25}}
.kick{{display:inline-block;background:#F2B35B;color:#3b2a06;font-weight:700;font-size:34px;padding:4px 30px;border-radius:40px}}
h1{{margin:8px 0 0;font-size:80px;font-weight:900;text-shadow:0 4px 16px rgba(0,0,0,.25)}}
.date{{font-size:42px;font-weight:700;margin-top:0;opacity:.97}}
.mid{{display:flex;align-items:center;justify-content:center;gap:24px;margin-top:0;height:250px}}
.cond{{font-size:66px;font-weight:900;text-shadow:0 3px 12px rgba(0,0,0,.25)}}
.cards{{display:flex;justify-content:center;gap:40px;margin-top:4px;line-height:1.15}}
.card{{background:rgba(255,255,255,.17);border:2px solid rgba(255,255,255,.35);border-radius:28px;width:380px;padding:12px 0 12px;text-align:center}}
.tn{{font-size:46px;font-weight:900}}
.tt{{direction:ltr;font-family:L,C;font-weight:700;margin-top:0;line-height:1.05}}
.mx{{font-size:84px}} .mn{{font-size:52px;opacity:.85;margin-left:22px}}
.tl{{font-size:26px;opacity:.9}}
.alert{{margin:0 auto;line-height:1.3;width:860px;text-align:center;background:rgba(255,190,90,.95);color:#3b2206;font-size:34px;font-weight:700;border-radius:20px;padding:10px 20px}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:140px;line-height:1.2;background:#23704F;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}}
.brand{{font-size:50px;font-weight:900}}
.row{{display:flex;align-items:center;gap:26px;font-family:L,C;font-weight:700;font-size:36px;direction:ltr}}
.row .ph{{display:flex;align-items:center;gap:10px;color:#F2B35B}}
.row .url{{opacity:.95}}
</style></head><body>
<div class="wrap"><div class="top"><span class="kick">النشرة اليومية</span><h1>طقس بعلبك والهرمل</h1><div class="date">{html.escape(date_text)}</div></div>
<div class="mid"><svg width="240" height="250" viewBox="0 0 330 360">{ICONS[cat]}</svg><div class="cond">{html.escape(cond_text)}</div></div>
<div class="cards">{cards}</div>
{alert_html}</div>
<div class="bar"><div class="brand">{SITE_NAME}</div>
<div class="row"><span class="url">{SITE_URL}</span><span class="ph">{PHONE_ICON}{PHONE}</span></div></div>
</body></html>"""


def render(date_text, cond_text, code, towns, alert, out_path):
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("Chrome غير موجود")
    with tempfile.TemporaryDirectory() as d:
        page = os.path.join(d, "w.html")
        png = os.path.join(d, "w.png")
        open(page, "w", encoding="utf-8").write(build_html(date_text, cond_text, code, towns, alert))
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1080,1080", "--allow-file-access-from-files",
                        "--virtual-time-budget=4000", f"--screenshot={png}", "file://" + page],
                       check=True, capture_output=True, timeout=90)
        try:
            from PIL import Image
            Image.open(png).convert("RGB").save(out_path, quality=88, optimize=True)
        except ImportError:
            shutil.copy(png, out_path)
    return out_path


if __name__ == "__main__":   # تجربة محلية
    render("الأربعاء 2 كانون الأول 2026", "غائم جزئياً", 2,
           [("بعلبك", 4, 14), ("الهرمل", 6, 17)], "صقيع ليلاً في القاع وعرسال", "/tmp/weather-test.jpg")
    print("/tmp/weather-test.jpg")
