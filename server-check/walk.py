"""Checks the Field flow of the new APK commit on an emulator against a local test API, with screenshots.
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

def tap(*labels, t=45, scroll=True):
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
    # uiautomator does not list the transparent code field: tap the boxes, under the "change" link.
    n = wait("שינוי מספר", "שינוי"); sh(f"input tap 540 {n['b'][3] + 130}"); time.sleep(1.5)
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
    if False:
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

def tab(label):
    """A tab of the bar at the bottom: the same words also stand on the screens."""
    hits = [n for n in nodes() if label in n["label"] and n["b"][1] > 2080]
    if not hits: raise RuntimeError(f"no tab {label}")
    hits.sort(key=lambda n: not n["click"]); x, y = center(hits[0]); sh(f"input tap {x} {y}"); time.sleep(2)

def clear_alerts():
    for _ in range(4):
        if has("קראתי ומאשר"): tap("קראתי ומאשר", scroll=False)
        elif has("סגור"): tap("סגור", scroll=False)
        else: return

def signin():
    wait("שליחת קוד", t=40)
    shot("02-phone")
    type_into(0, "123"); hide_kb(); tap("שליחת קוד"); shot("03-phone-error", both=False)
    x, y = center(fields()[0]); sh(f"input tap {x} {y}"); sh("input keyevent 123")
    for _ in range(5): sh("input keyevent 67")
    type_into(0, PHONE); shot("03b-phone-keyboard", both=False); hide_kb(); tap("שליחת קוד"); wait("הקלד את הקוד"); time.sleep(1); shot("04-code")
    type_code("000000"); time.sleep(4); shot("05-code-wrong", both=False)
    if not has("איך קוראים לך?"): sh("input keyevent 67 67 67 67 67 67"); type_code(OTP); time.sleep(5)
    if has("אמת והמשך"): tap("אמת והמשך"); time.sleep(4)

def name():
    wait("שמור והמשך"); shot("06-name")
    type_into(0, "Itay Test"); hide_kb(); tap("שמור והמשך"); time.sleep(3)
    psql(f"update searchers set name='איתי מזרחי' where phone='+972{PHONE[1:]}'")
    psql(f"update users set name='איתי מזרחי' where phone_number='+972{PHONE[1:]}'")
    psql("update users set phone_number='+972500000077' where email='commander@trace.local'")

def check(name, ok):
    note(("PASS " if ok else "FAIL ") + name)

def appears(*labels, t=20):
    try:
        wait(*labels, t=t); return True
    except RuntimeError:
        return False

def join():
    wait("הצטרפות למסע", t=30); time.sleep(3)
    sh(f"am start -a android.intent.action.VIEW -d trace-field://j/{CODE} {PKG}"); time.sleep(6)
    check("join link opens the app on the mission preview", appears("הצטרף למסע"))
    shot("02-join-link")
    if not has("הצטרף למסע"): type_into(0, CODE.replace("-", "")); time.sleep(4); hide_kb()
    tap("הצטרף למסע"); time.sleep(6)
def tab(label):
    hits = [n for n in nodes() if label in n["label"] and n["b"][1] > 2080]
    if not hits: raise RuntimeError(f"no tab {label}")
    hits.sort(key=lambda n: not n["click"]); x, y = center(hits[0]); sh(f"input tap {x} {y}"); time.sleep(2)

def clear_alerts():
    for _ in range(4):
        if has("קראתי ומאשר"): tap("קראתי ומאשר", scroll=False)
        elif has("הבנתי"): tap("הבנתי", scroll=False)
        else: return

def permissions():
    for p in ["ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS", "CAMERA", "ACCESS_BACKGROUND_LOCATION"]:
        sh(f"pm grant {PKG} android.permission.{p}")
    sh("dumpsys deviceidle whitelist +" + PKG)
    restart(); time.sleep(8)

def assign():
    commander("assign", callsign(), "A"); time.sleep(12); clear_alerts()
    if not has("התחל חיפוש"): restart(); time.sleep(6); clear_alerts()
    check("map with own area and start button", appears("התחל חיפוש"))
    shot("03-map-own-area")

def searching():
    tap("התחל חיפוש", scroll=False); time.sleep(5)
    for i in range(10):
        adb("emu", "geo", "fix", str(LNG + i * 0.0001), str(LAT)); time.sleep(8)
    check("search is running", appears("סיימתי חיפוש"))
    shot("04-searching")
    tap("סיימתי חיפוש", scroll=False); tap("כן, סיימתי חיפוש", scroll=False); time.sleep(5)
    check("search finished", not has("השהה"))
    shot("05-search-finished")

def finish_activity():
    clear_alerts(); tab("עוד"); tap("סיימתי פעילות"); time.sleep(3); tap("סיים פעילות"); time.sleep(8)

def leave():
    finish_activity()
    check("left the mission", appears("המסעות שלי"))
    shot("06-left")

def history():
    tap("המסעות שלי"); time.sleep(4); shot("07-my-missions")
    tap("יצאתי", "מסע 0412"); time.sleep(5); shot("08-history")
    check("history shows the left mission as read only", appears("יצאתי מהמסע", t=5))
    check("summary shows search time", appears("סה״כ זמן חיפוש", t=5))
    check("search time is not zero", appears("דקה אחת", "2 דקות", "3 דקות", t=3))
    check("rejoin button", appears("הצטרף שוב", t=3))

def rejoin():
    tap("הצטרף שוב"); time.sleep(5)
    if has("הצטרף למסע"): tap("הצטרף למסע")
    time.sleep(8); clear_alerts()
    check("rejoined: the tab bar is back", appears("עוד", t=10))
    shot("09-rejoined")

def sign_out_blocked():
    tab("עוד"); tap("יציאה מהחשבון"); time.sleep(3)
    check("sign-out is blocked in a mission", appears("אתה באמצע מסע", t=5))
    shot("10-signout-blocked"); tap("הבנתי", scroll=False)

def sign_out():
    if has("עוד"): finish_activity()
    tap("המסעות שלי"); time.sleep(3)
    tap("יציאה מהחשבון"); time.sleep(3); shot("11-signout-ask"); tap("יציאה", scroll=False); time.sleep(3); shot("11b-after-confirm-3s"); time.sleep(12); shot("11c-after-confirm-15s")
    (OUT / "logcat.txt").write_text(adb("logcat", "-d", "-s", "ReactNativeJS:*", "AndroidRuntime:E"), encoding="utf-8")
    check("signed out to the phone screen", appears("שליחת קוד", t=15))
    restart(); time.sleep(5)
    check("still signed out after restart", appears("שליחת קוד", t=15))
    shot("12-signed-out")

for fn in [setup, splash, signin, name, join, permissions, assign, searching, leave, history, rejoin, sign_out_blocked, sign_out]:
    step(fn.__name__, fn)
note("done")
