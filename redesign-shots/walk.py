"""Walks every screen of TRACE Field on an emulator against a local test API and saves day and night screenshots.
Every step is independent: a failure is logged with a screenshot and the walk goes on."""
import json, os, re, subprocess, sys, time, traceback, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
import io

OUT = Path(os.environ["SHOTS"]); OUT.mkdir(parents=True, exist_ok=True)
TRACE = Path(os.environ["TRACE_DIR"])
PKG = "com.yishai946.tracefield"
API = "http://localhost:3001"
PHONE = "0500000009"
OTP = os.environ["TEST_OTP_CODE"]
LOG = []
LAT, LNG = 31.762, 35.145  # inside polygon "מדרון דרומי" of the seed mission

def adb(*a, raw=False, timeout=60):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=timeout)
    return r.stdout if raw else r.stdout.decode("utf-8", "replace")

def sh(cmd): return adb("shell", cmd)

def note(msg):
    print(msg, flush=True); LOG.append(msg); (OUT / "log.txt").write_text("\n".join(LOG), encoding="utf-8")

def psql(sql):
    return subprocess.run(["psql", os.environ["DATABASE_URL"], "-tAc", sql], capture_output=True, text=True, check=True).stdout.strip()

def nodes():
    for _ in range(4):
        sh("uiautomator dump /sdcard/ui.xml")
        xml = adb("exec-out", "cat", "/sdcard/ui.xml")
        try:
            root = ET.fromstring(xml[xml.find("<"):])
        except ET.ParseError:
            time.sleep(1); continue
        out = []
        for n in root.iter("node"):
            b = list(map(int, re.findall(r"-?\d+", n.get("bounds", ""))))
            label = " ".join(((n.get("content-desc") or "") or (n.get("text") or "")).split())
            label = re.sub(r"[\u2066-\u2069\u200e\u200f]", "", label)
            if len(b) == 4 and b[2] > b[0] and b[3] > b[1]:
                out.append({"rid": n.get("resource-id", ""), "label": label, "text": n.get("text") or "", "cls": n.get("class", ""), "b": b,
                            "click": n.get("clickable") == "true", "enabled": n.get("enabled") == "true"})
        # The system's permission dialogs (in the device's language) block every screen: keep a picture and allow.
        allow = [n for n in out if re.search(r"permission_allow(_foreground_only|_always)?_button$", n["rid"])]
        if allow:
            global dialog_count
            dialog_count += 1
            grab(OUT / f"sys-{dialog_count:02d}.png")
            x, y = center(allow[0]); sh(f"input tap {x} {y}"); time.sleep(1.5); continue
        return out
    return []

dialog_count = 0

def find(labels, all_nodes=None):
    ns = all_nodes if all_nodes is not None else nodes()
    for exact in (True, False):
        for label in labels:
            hits = [n for n in ns if (n["label"] == label if exact else label in n["label"])]
            if hits:
                hits.sort(key=lambda n: (not n["click"], (n["b"][2]-n["b"][0])*(n["b"][3]-n["b"][1])))
                return hits[0]
    return None

def wait(*labels, t=20):
    end = time.time() + t
    while True:
        n = find(labels)
        if n: return n
        if time.time() > end: raise RuntimeError(f"not found: {labels}; on screen: {[x['label'] for x in nodes() if x['label']][:40]}")
        time.sleep(1)

def center(n): b = n["b"]; return (b[0]+b[2])//2, (b[1]+b[3])//2

def tap(*labels, t=15, scroll=True):
    for i in range(6):
        try:
            n = wait(*labels, t=t if i == 0 else 2)
            x, y = center(n); sh(f"input tap {x} {y}"); time.sleep(1.5); return
        except RuntimeError:
            if not scroll or i == 5: raise
            swipe_up()

def has(*labels): return find(labels) is not None
def swipe_up(): sh("input swipe 540 1700 540 900 350"); time.sleep(1)
def swipe_down(): sh("input swipe 540 900 540 1900 250"); time.sleep(0.8)
def back(): sh("input keyevent 4"); time.sleep(1.2)
def hide_kb():
    if "mInputShown=true" in sh("dumpsys input_method"): back()

def fields():
    return [n for n in nodes() if n["cls"].endswith("EditText")]

def type_into(index, text):
    f = fields()[index]; x, y = center(f); sh(f"input tap {x} {y}"); time.sleep(1)
    sh(f"input text '{text.replace(' ', '%s')}'"); time.sleep(1)

def type_code(text):
    # The code field is a transparent input over the boxes, so uiautomator sees only its caption: tap the boxes under it.
    n = wait("קוד אימות"); x, y = center(n); sh(f"input tap {x} {n['b'][3] + 100}"); time.sleep(1.5)
    sh(f"input text {text}"); time.sleep(1)

def grab(path):
    png = adb("exec-out", "screencap", "-p", raw=True)
    png = png[png.find(b"\x89PNG"):]
    img = Image.open(io.BytesIO(png)).convert("RGB")
    img.resize((540, img.height * 540 // img.width), Image.LANCZOS).save(path, optimize=True)

def night(on):
    sh(f"cmd uimode night {'yes' if on else 'no'}"); time.sleep(2.5)

def shot(name, both=True, settle=1.0):
    time.sleep(settle)
    grab(OUT / f"{name}.png")
    labels = [{"l": n["label"], "b": n["b"], "c": n["click"]} for n in nodes() if n["label"]]
    (OUT / f"{name}.json").write_text(json.dumps(labels, ensure_ascii=False), encoding="utf-8")
    if both:
        night(True); grab(OUT / f"{name}-night.png"); night(False)
    note(f"shot {name}")

def pages(name, n=3, both=False):
    """The rest of a scrolling screen."""
    last = None
    for i in range(2, 2 + n):
        swipe_up()
        cur = [(x["label"], x["b"][1]) for x in nodes() if x["label"]]
        if cur == last: break
        last = cur
        shot(f"{name}-{i}", both=both)
    for _ in range(n): swipe_down()

def step(name, fn):
    note(f"--- {name}")
    try:
        fn()
    except Exception as e:
        note(f"FAIL {name}: {e}")
        traceback.print_exc()
        try: grab(OUT / f"fail-{name}.png")
        except Exception: pass

def commander(*args):
    r = subprocess.run(["pnpm", "commander", *args], cwd=TRACE / "apps/api", capture_output=True, text=True, timeout=120,
                       env={**os.environ, "COMMANDER_EMAIL": "commander@trace.local", "COMMANDER_PASSWORD": "trace-dev-password"})
    note(f"commander {args[0]}: {r.returncode} {(r.stdout + r.stderr)[-300:]}")

def api_token():
    req = urllib.request.Request(API + "/api/auth/sign-in/email", method="POST",
        data=json.dumps({"email": "commander@trace.local", "password": "trace-dev-password"}).encode(),
        headers={"content-type": "application/json", "origin": "http://localhost:5173"})
    with urllib.request.urlopen(req) as r: return r.headers["set-auth-token"]

def api(method, path, body=None):
    req = urllib.request.Request(API + "/api" + path, method=method, data=None if body is None else json.dumps(body).encode(),
        headers={"authorization": "Bearer " + api_token(), **({} if body is None else {"content-type": "application/json"})})
    with urllib.request.urlopen(req, timeout=60) as r:
        t = r.read(); return json.loads(t) if t else None

MISSION, CODE = psql("select id, join_code from missions order by name limit 1").split("|")
B = psql(f"select id from polygons where mission_id='{MISSION}' and name='חורשת אורנים'")
C = psql(f"select id from polygons where mission_id='{MISSION}' and name='מדרון דרומי'")
(TRACE / "qa-runs").mkdir(exist_ok=True)
(TRACE / "qa-runs/commander.json").write_text(json.dumps({"api": API, "missionId": MISSION, "joinCode": CODE, "polygons": {"A": C, "B": B}}))
psql(f"update missions set commander_id=(select id from users where email='commander@trace.local') where id='{MISSION}'")

def callsign():
    return psql(f"select p.callsign from participations p join searchers s on s.id=p.searcher_id where s.phone='+972{PHONE[1:]}' and p.mission_id='{MISSION}'")

def launch(wait_s=6):
    sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1"); time.sleep(wait_s)

def restart():
    sh(f"am force-stop {PKG}"); launch()

# ---- walk ----
def setup():
    adb("reverse", "tcp:3001", "tcp:3001")
    night(False)
    sh("settings put global window_animation_scale 0")
    sh("settings put secure location_mode 3")
    adb("emu", "geo", "fix", str(LNG), str(LAT))

def splash():
    sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1"); time.sleep(1.2); grab(OUT / "01-splash.png")
    time.sleep(10); restart(); time.sleep(4)

def signin():
    wait("שליחת קוד", t=40)
    shot("02-phone")
    type_into(0, "123"); tap("שליחת קוד"); shot("03-phone-error", both=False)
    for _ in range(3): sh("input keyevent 67")
    type_into(0, PHONE); tap("שליחת קוד"); wait("אמת והמשך"); shot("04-code")
    type_code("000000"); time.sleep(3); shot("05-code-wrong", both=False)
    type_code(OTP); time.sleep(4)
    if has("אמת והמשך"): tap("אמת והמשך"); time.sleep(4)

def name():
    wait("שמור והמשך"); shot("06-name")
    type_into(0, "Itay Test"); hide_kb(); tap("שמור והמשך"); time.sleep(3)
    psql(f"update searchers set name='איתי מזרחי' where phone='+972{PHONE[1:]}'")
    psql(f"update users set name='איתי מזרחי' where phone_number='+972{PHONE[1:]}'")

def dialogs(tag):
    """Screenshot and accept any system permission dialog."""
    for i in range(4):
        n = find(["While using the app", "בזמן שימוש באפליקציה", "Allow", "אישור", "התרה", "ONLY THIS TIME"])
        if not n or not has("Allow", "Don’t allow", "Don't allow", "While using the app"): return
        grab(OUT / f"sys-{tag}-{i}.png"); x, y = center(n); sh(f"input tap {x} {y}"); time.sleep(1.5)

def join():
    dialogs("start")
    wait("אשר והצטרף", t=30); dialogs("join")
    shot("07-join")
    tap("המסעות שלי"); shot("08-mymissions-empty")
    tap("הפרופיל שלי"); time.sleep(2); shot("09-profile"); pages("09-profile", 5)
    back(); back()
    wait("אשר והצטרף")
    type_into(0, "ZZ999"); time.sleep(3); hide_kb(); shot("10-join-unknown", both=False)
    f = fields()[0]; x, y = center(f); sh(f"input tap {x} {y}"); time.sleep(1)
    sh("input keyevent 123"); sh("input keyevent " + " ".join(["67"] * 12)); sh("input keyevent " + " ".join(["112"] * 12))
    type_into(0, CODE.replace("-", "")); time.sleep(3); hide_kb(); shot("11-join-preview")
    tap("אשר והצטרף"); time.sleep(6); dialogs("joined")

def waiting():
    wait("ממתין לשיבוץ", t=30); time.sleep(8)
    shot("12-waiting"); pages("12-waiting", 4, both=True)
    tap("פרטי נעדר מלאים"); time.sleep(3); shot("13-person"); back()

def tabs_unassigned():
    tap("דיווחים", scroll=False); shot("14-reports-unassigned", both=False)
    tap("הודעות", scroll=False); shot("15-messages-empty")
    tap("עוד", scroll=False); shot("16-more-unassigned", both=False)
    tap("מסע", scroll=False)

def permissions():
    for p in ["ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS", "CAMERA", "ACCESS_BACKGROUND_LOCATION"]:
        sh(f"pm grant {PKG} android.permission.{p}")
    sh("dumpsys deviceidle whitelist +" + PKG)
    restart(); dialogs("perm"); time.sleep(8); shot("17-waiting-granted", both=False); pages("17-waiting-granted", 3)

def assign():
    commander("assign", callsign(), "A"); time.sleep(10); dialogs("assign")
    shot("18-map-assigned"); pages("18-map-assigned-sheet", 1)
    tap("הקטן את החלונית", scroll=False); shot("19-map-collapsed")
    tap("מקורות המפה", scroll=False); shot("19b-map-info", both=False); back()
    if not has("הרחב את החלונית"): restart(); time.sleep(5)
    tap("הרחב את החלונית", scroll=False)
    tap("התראות", scroll=False); shot("20-notifications"); back()

def searching():
    tap("התחל חיפוש"); time.sleep(5); dialogs("search"); adb("emu", "geo", "fix", str(LNG), str(LAT)); time.sleep(6)
    shot("21-searching"); pages("21-searching-sheet", 2)

def route():
    proposal = api("POST", f"/missions/{MISSION}/polygons/{C}/scan-routes/proposal", {"spacingMeters": 100})
    api("PUT", f"/missions/{MISSION}/polygons/{C}/scan-routes", {"spacingMeters": proposal["spacingMeters"], "routes": proposal["routes"]})
    time.sleep(10); adb("emu", "geo", "fix", str(LNG), str(LAT)); time.sleep(5); shot("22-route")

def report():
    tap("דווח על ממצא"); shot("23-report-choice")
    tap("דיווח שטח"); time.sleep(4); shot("24-report-form"); pages("24-report-form", 2)
    tap("שלח דיווח", scroll=False); shot("25-report-errors", both=False); pages("25-report-errors", 1)
    tap("ממצא / רמז"); type_into(0, "Blue cap near the stream"); hide_kb(); shot("26-report-filled", both=False)
    tap("ביטול", scroll=False); shot("27-report-cancel", both=False); tap("המשך לערוך", scroll=False)
    tap("שלח דיווח", scroll=False); time.sleep(4); shot("28-report-sent")
    tap("חזרה", "סגור", scroll=False)

def sighting():
    if not has("דווח על ממצא"): tap("מסע", scroll=False)
    tap("דווח על ממצא"); tap("תצפית בנעדר"); time.sleep(5); shot("29-sighting"); pages("29-sighting", 2)
    tap("שלח תצפית", scroll=False); time.sleep(4); shot("30-sighting-sent"); tap("חזרה למפה", scroll=False)

def reports():
    time.sleep(3); tap("דיווחים בפוליגון", scroll=False); time.sleep(3); shot("31-reports")
    tap("Blue cap"); shot("32-report-open", both=False)
    if has("עריכה"): tap("עריכה"); time.sleep(2); shot("33-report-edit"); back()
    tap("מפה", scroll=False); time.sleep(4); shot("34-reports-map")
    tap("מסע", scroll=False)

def messages():
    commander("message", "normal", "מים וציוד עזרה ראשונה מחכים בחניון העליון"); time.sleep(5); shot("35-banner-message")
    commander("message", "important", "לשים לב לבור פתוח ליד השביל המסומן", callsign()); time.sleep(3)
    commander("message", "critical", "להפסיק חיפוש ליד הנחל, חשש לשיטפון. אשרו קבלה"); time.sleep(5); shot("36-banner-critical")
    tap("הודעות", scroll=False); time.sleep(3); shot("37-messages"); pages("37-messages", 2)
    tap("קראתי ומאשר"); time.sleep(3); shot("38-messages-acked", both=False)
    tap("מסע", scroll=False)

def pause_search():
    time.sleep(3); tap("השהה"); time.sleep(4); shot("39-paused"); pages("39-paused-sheet", 1)
    tap("המשך חיפוש"); time.sleep(4)
    tap("סיימתי חיפוש"); shot("40-finish-search-confirm"); pages("40-finish-search-confirm", 1); tap("ביטול")

def sos():
    tap("SOS, פתח", scroll=False); time.sleep(3); shot("41-sos"); pages("41-sos", 2)
    n = wait("הפעל SOS"); x, y = center(n)
    p = subprocess.Popen(["adb", "shell", "input", "swipe", str(x), str(y), str(x), str(y), "5000"]); time.sleep(1.8)
    grab(OUT / "42-sos-holding.png"); p.wait(); time.sleep(5)
    shot("43-sos-active"); pages("43-sos-active", 2)
    tap("מסע", scroll=False); time.sleep(3); shot("44-map-sos-active")
    tap("SOS פעיל", "SOS, פתח", scroll=False); tap("סגור SOS"); shot("45-sos-close-confirm"); tap("כן, סגור"); time.sleep(4)
    shot("46-sos-closed", both=False); tap("מסע", scroll=False)

def offline():
    sh("svc wifi disable; svc data disable"); adb("reverse", "--remove", "tcp:3001"); time.sleep(20); shot("47-offline-map")
    tap("דווח על ממצא"); tap("דיווח שטח"); time.sleep(3); tap("כללי"); type_into(0, "No signal here"); hide_kb()
    tap("שלח דיווח", scroll=False); time.sleep(5); shot("48-offline-report"); tap("חזרה", "סגור", scroll=False)
    time.sleep(3); shot("49-offline-pending", both=False)
    tap("SOS, פתח", scroll=False); time.sleep(2)
    n = wait("הפעל SOS"); x, y = center(n); sh(f"input swipe {x} {y} {x} {y} 5000"); time.sleep(12); shot("50-sos-not-delivered")
    tap("מסע", scroll=False)
    adb("reverse", "tcp:3001", "tcp:3001"); sh("svc wifi enable; svc data enable"); time.sleep(20)

def mission_pause():
    tap("מסע", scroll=False); commander("pause"); time.sleep(8); shot("51-mission-paused"); pages("51-mission-paused-sheet", 1)
    commander("resume"); time.sleep(8); shot("52-mission-resumed", both=False)

def unassign():
    api("DELETE", f"/missions/{MISSION}/participants/{psql(f'select p.id from participations p join searchers s on s.id=p.searcher_id where s.phone=$$+972{PHONE[1:]}$$')}/assignment")
    time.sleep(8); shot("52b-unassigned", both=False); commander("assign", callsign(), "B"); time.sleep(8); shot("52c-moved", both=False)

def more():
    tap("עוד", scroll=False); shot("53-more"); pages("53-more", 1)
    tap("סיימתי פעילות"); time.sleep(3); shot("54-finish-activity"); pages("54-finish-activity", 1)
    tap("סיים פעילות"); time.sleep(6); tap("מסע", scroll=False); shot("55-ended")
    tap("המסעות שלי"); time.sleep(3); shot("56-mymissions")
    commander("end"); time.sleep(8); restart(); time.sleep(6); shot("57-after-mission-end", both=False)
    if has("המסעות שלי"): tap("המסעות שלי")
    time.sleep(3); shot("58-mymissions-history"); tap("מסע 0412"); time.sleep(4); shot("59-history-details"); pages("59-history-details", 2)

for fn in [setup, splash, signin, name, join, waiting, tabs_unassigned, permissions, assign, searching, route, report,
           sighting, reports, messages, pause_search, sos, offline, mission_pause, unassign, more]:
    step(fn.__name__, fn)
note("done")
