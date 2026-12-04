"""قصّة فيسبوك (Story) لأسعار المحروقات: صورة طولية 1080×1920 تختفي بعد 24 ساعة.
تُنشر مرة واحدة لكل جدول جديد، على صفحة دليل بعلبك والهرمل."""
import html, json, os, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fuel import ar_date, USD_RATE  # noqa: E402
from weather_image import FONTS, PHONE, PHONE_ICON, SITE_NAME, SITE_URL  # noqa: E402

STATE_FILE = os.path.join(ROOT, "posted.json")
SHORT = {"بنزين 95 أوكتان": "بنزين 95", "بنزين 98 أوكتان": "بنزين 98",
         "المازوت (ديزل أويل)": "المازوت", "قارورة الغاز": "الغاز"}
UNIT = {"بنزين 95": "صفيحة 20 ليتر", "بنزين 98": "صفيحة 20 ليتر", "المازوت": "صفيحة 20 ليتر", "الغاز": "قارورة 10 كلغ"}


def build_html(fuel):
    f = lambda w, s="arabic": f"url(file://{FONTS}/cairo-{s}-{w}-normal.woff2)"
    rows = []
    for it in fuel["items"]:
        name = SHORT.get(it["name"], it["name"])
        c = it.get("change", 0)
        arrow, cls = ("▼", "down") if c < 0 else ("▲", "up") if c > 0 else ("●", "same")
        ch = f"{arrow} {abs(c):,}" if c else "دون تغيير"
        rows.append(
            f'<div class="row"><div class="nm"><b>{html.escape(name)}</b><small>{UNIT.get(name, "")}</small></div>'
            f'<div class="pr"><b>{it["price"]:,}</b><small>${it["price"] / USD_RATE:.2f}</small></div>'
            f'<div class="ch {cls}">{ch}</div></div>')
    return f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:C;font-weight:400;src:{f(400)}}}
@font-face{{font-family:C;font-weight:700;src:{f(700)}}}
@font-face{{font-family:C;font-weight:900;src:{f(900)}}}
@font-face{{font-family:L;font-weight:700;src:{f(700,'latin')}}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}}
body{{font-family:C,L,sans-serif;color:#fff;background:linear-gradient(170deg,#6e2a0c 0%,#c2551a 50%,#e8913f 100%);position:relative}}
.wrap{{position:absolute;top:0;left:0;right:0;bottom:200px;display:flex;flex-direction:column;justify-content:space-evenly;align-items:center;line-height:1.25}}
.kick{{display:inline-block;margin-bottom:28px;background:#fff;color:#8a3b12;font-weight:900;font-size:44px;padding:6px 40px;border-radius:50px}}
h1{{margin:0;font-size:118px;font-weight:900;text-align:center;line-height:1.1;text-shadow:0 5px 20px rgba(0,0,0,.25)}}
.date{{font-size:54px;font-weight:700;margin-top:10px;text-align:center}}
.list{{width:940px;display:flex;flex-direction:column;gap:26px}}
.row{{display:flex;align-items:center;background:rgba(255,255,255,.16);border:2px solid rgba(255,255,255,.35);border-radius:34px;padding:26px 36px}}
.nm{{flex:1.1;display:flex;flex-direction:column}} .nm b{{font-size:58px;font-weight:900}} .nm small{{font-size:30px;opacity:.9}}
.pr{{flex:1.3;display:flex;flex-direction:column;align-items:center;font-family:L,C}} .pr b{{font-size:62px}} .pr small{{font-size:34px;opacity:.9}}
.ch{{flex:.9;text-align:center;font-family:L,C;font-weight:700;font-size:38px;border-radius:24px;padding:8px 0;direction:rtl}}
.down{{background:#1e8449}} .up{{background:#b03a2e}} .same{{background:rgba(0,0,0,.25);font-family:C}}
.note{{font-size:32px;opacity:.95;text-align:center}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:200px;background:#23704F;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;line-height:1.2}}
.brand{{font-size:62px;font-weight:900}}
.line{{display:flex;align-items:center;gap:30px;font-family:L,C;font-weight:700;font-size:42px;direction:ltr}}
.line .ph{{display:flex;align-items:center;gap:10px;color:#F2B35B}}
</style></head><body>
<div class="wrap">
 <div style="text-align:center"><span class="kick">جدول جديد</span>
 <h1>أسعار<br>المحروقات</h1><div class="date">{html.escape(ar_date(fuel["date"]))}</div></div>
 <div class="list">{''.join(rows)}</div>
 <div class="note">الأسعار بالليرة اللبنانية — الدولار = {USD_RATE:,} ل.ل.</div>
</div>
<div class="bar"><div class="brand">{SITE_NAME}</div>
<div class="line"><span>{SITE_URL}</span><span class="ph">{PHONE_ICON}{PHONE}</span></div></div>
</body></html>"""


def render(fuel, out_path):
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("Chrome غير موجود")
    with tempfile.TemporaryDirectory() as d:
        page, png = os.path.join(d, "f.html"), os.path.join(d, "f.png")
        open(page, "w", encoding="utf-8").write(build_html(fuel))
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1080,1920", "--allow-file-access-from-files",
                        "--virtual-time-budget=4000", f"--screenshot={png}", "file://" + page],
                       check=True, capture_output=True, timeout=90)
        from PIL import Image
        Image.open(png).convert("RGB").save(out_path, quality=88, optimize=True)
    return out_path


def _post(url, fields, file_path=None):
    if file_path:
        boundary = "----bhf" + str(int(time.time() * 1000))
        parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="source"; filename="fuel.jpg"\r\n'
                     f'Content-Type: image/jpeg\r\n\r\n'.encode() + open(file_path, "rb").read() + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        req = urllib.request.Request(url, data=b"".join(parts), method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=90).read())


def post_story(fuel):
    page, token = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")
    if not (page and token):
        print("أسرار فيسبوك غير موجودة، تخطّي القصّة")
        return None
    img = render(fuel, "/tmp/fuel-story.jpg")
    # 1) رفع الصورة دون نشرها  2) نشرها كقصّة
    photo = _post(f"https://graph.facebook.com/{page}/photos", {"published": "false", "access_token": token}, img)
    if os.environ.get("STORY_TEST") == "1":      # تجربة: رفع الصورة فقط دون نشر القصّة
        print("تجربة: رُفعت الصورة (غير منشورة)، رقمها:", photo.get("id"))
        return None
    res = _post(f"https://graph.facebook.com/{page}/photo_stories", {"photo_id": photo["id"], "access_token": token})
    print("تم نشر قصّة المحروقات على فيسبوك:", res.get("post_id"), res.get("success"))
    return res.get("post_id") or True


def main():
    fuel = json.load(open(os.path.join(ROOT, "fuel.json"), encoding="utf-8"))
    if os.environ.get("STORY_PREVIEW") == "1":     # تجربة: رسم الصورة فقط
        print(render(fuel, "/tmp/fuel-story.jpg"))
        return
    state = json.load(open(STATE_FILE, encoding="utf-8")) if os.path.exists(STATE_FILE) else {}
    if os.environ.get("STORY_TEST") != "1" and state.get("story_date") == fuel["date"]:
        print("سبق نشر قصّة هذا الجدول:", fuel["date"])
        return
    if os.environ.get("STORY_TEST") != "1" and state.get("fuel_date") != fuel["date"]:
        print("لم يُنشر خبر الجدول على الموقع بعد، لا قصّة")
        return
    try:
        sid = post_story(fuel)
    except urllib.error.HTTPError as e:
        print("فشل نشر القصّة:", e.code, e.read().decode()[:400])
        return
    except Exception as e:  # noqa: BLE001 — فشل القصّة لا يُفشل تحديث الأسعار
        print("فشل نشر القصّة:", e)
        return
    if sid:
        state.update({"story_date": fuel["date"], "story_id": sid if isinstance(sid, str) else ""})
        json.dump(state, open(STATE_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
