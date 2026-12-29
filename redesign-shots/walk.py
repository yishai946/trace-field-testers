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

def join():
    wait("הצטרפות למסע", t=30); time.sleep(3); shot("07-join")
    tap("המסעות שלי"); time.sleep(2); shot("08-mymissions-empty"); back()
    tap("הפרופיל שלי"); time.sleep(2); shot("09-profile"); pages("09-profile", 5); back()
    wait("הצטרפות למסע")
    type_into(0, "ZZ999"); time.sleep(4); hide_kb(); shot("10-join-unknown", both=False)
    x, y = center(fields()[0]); sh(f"input tap {x} {y}"); time.sleep(1)
    sh("input keyevent 123"); sh("input keyevent " + " ".join(["67"] * 12)); sh("input keyevent " + " ".join(["112"] * 12))
    type_into(0, CODE.replace("-", "")); time.sleep(4); hide_kb(); shot("11-join-preview")
    tap("הצטרף למסע"); time.sleep(6)

def waiting():
    time.sleep(8); shot("12-waiting"); pages("12-waiting", 3, both=True)

def tabs_unassigned():
    tab("הנעדר"); shot("13-person"); pages("13-person", 2)
    tab("דיווחים"); shot("14-reports-unassigned", both=False)
    tab("הודעות"); shot("15-messages-empty")
    tab("עוד"); shot("16-more-unassigned", both=False)
    tab("מפה")

def permissions():
    for p in ["ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS", "CAMERA", "ACCESS_BACKGROUND_LOCATION"]:
        sh(f"pm grant {PKG} android.permission.{p}")
    sh("dumpsys deviceidle whitelist +" + PKG)
    restart(); time.sleep(8); shot("17-waiting-granted"); pages("17-waiting-granted", 2)

def assign():
    commander("assign", callsign(), "A"); time.sleep(10); shot("18-map-assigned", both=False)
    clear_alerts()
    if has("הבנתי"): tap("הבנתי", scroll=False)
    shot("18b-map-ready"); tap("הקטן את החלונית", "הקטן", scroll=False); shot("19-map-collapsed")
    tap("הרחב את החלונית", "הרחב", scroll=False)
    tap("מקורות המפה", scroll=False); shot("19b-map-info", both=False); back()
    if not has("התחל חיפוש"): restart(); time.sleep(5)

def searching():
    tap("התחל חיפוש", scroll=False); time.sleep(5); adb("emu", "geo", "fix", str(LNG), str(LAT)); time.sleep(6)
    shot("21-searching"); tap("הקטן את החלונית", "הקטן", scroll=False); shot("21b-searching-collapsed", both=False)
    tap("הרחב את החלונית", "הרחב", scroll=False)

def route():
    proposal = api("POST", f"/missions/{MISSION}/polygons/{C}/scan-routes/proposal", {"spacingMeters": 100})
    api("PUT", f"/missions/{MISSION}/polygons/{C}/scan-routes", {"spacingMeters": proposal["spacingMeters"], "routes": proposal["routes"]})
    time.sleep(10); adb("emu", "geo", "fix", str(LNG), str(LAT)); time.sleep(5); clear_alerts(); shot("22-route")
    adb("emu", "geo", "fix", "35.16", "31.75"); time.sleep(20); shot("22b-outside"); clear_alerts(); shot("22c-outside-card", both=False)
    adb("emu", "geo", "fix", str(LNG), str(LAT)); time.sleep(12)

def report():
    clear_alerts(); tab("מפה")
    tap("דיווח שטח", scroll=False); time.sleep(4); shot("24-report-form"); pages("24-report-form", 2)
    tap("שלח דיווח", scroll=False); shot("25-report-errors", both=False)
    tap("ממצא / רמז"); type_into(0, "Blue cap near the stream"); hide_kb(); shot("26-report-filled", both=False)
    tap("ביטול", scroll=False); shot("27-report-cancel", both=False); tap("המשך לערוך", scroll=False)
    tap("שלח דיווח", scroll=False); time.sleep(5); shot("28-report-sent")
    tap("חזרה למפה", scroll=False)

def sighting():
    tap("תצפית בנעדר", scroll=False); time.sleep(5); shot("29-sighting"); pages("29-sighting", 2)
    tap("שלח תצפית למנהל", scroll=False); time.sleep(5); shot("30-sighting-sent"); tap("חזרה למפה", scroll=False)

def reports():
    time.sleep(3); tab("דיווחים"); time.sleep(3); shot("31-reports"); pages("31-reports", 1)
    if has("עריכה"): tap("עריכה", scroll=False); time.sleep(3); shot("33-report-edit"); back()
    n = [x for x in nodes() if x["label"] == "מפה" and x["b"][1] < 2000]
    if n: x, y = center(n[0]); sh(f"input tap {x} {y}"); time.sleep(4); shot("34-reports-map")
    tab("מפה")

def messages():
    commander("message", "normal", "מים וציוד עזרה ראשונה מחכים בחניון העליון"); time.sleep(5); shot("35-alert-message"); clear_alerts()
    commander("message", "important", "לשים לב לבור פתוח ליד השביל המסומן", callsign()); time.sleep(4); shot("35b-alert-important", both=False); clear_alerts()
    commander("message", "critical", "להפסיק חיפוש ליד הנחל, חשש לשיטפון. אשרו קבלה"); time.sleep(5); shot("36-critical")
    tap("קראתי ומאשר", scroll=False); time.sleep(3); tab("הודעות"); time.sleep(3); shot("37-messages"); pages("37-messages", 2)
    tab("מפה")

def pause_search():
    time.sleep(3); tap("השהה", scroll=False); time.sleep(4); shot("39-paused")
    tap("המשך חיפוש", scroll=False); time.sleep(4)
    tap("סיימתי חיפוש", scroll=False); shot("40-finish-search-confirm"); tap("חזרה לחיפוש", scroll=False)

def hold():
    n = wait("הפעל SOS", t=8); x, y = center(n)
    return subprocess.Popen(["adb", "shell", "input", "swipe", str(x), str(y), str(x), str(y), "5000"])

def sos():
    tap("SOS, פתח", scroll=False); time.sleep(3); shot("41-sos"); pages("41-sos", 1)
    p = hold(); time.sleep(1.8); grab(OUT / "42-sos-holding.png"); p.wait(); time.sleep(5)
    shot("43-sos-active"); pages("43-sos-active", 1)
    tab("מפה"); time.sleep(3); shot("44-map-sos-active")
    tab("דיווחים"); shot("44b-tab-sos-active"); tab("מפה")
    tap("לפעולות החיפוש", scroll=False); shot("44c-map-sos-actions")
    tap("SOS פעיל", scroll=False); time.sleep(2); tap("סגור SOS"); shot("45-sos-close-confirm"); tap("כן, סגור"); time.sleep(4)
    shot("46-sos-closed", both=False); tab("מפה")

def offline():
    clear_alerts(); sh("svc wifi disable; svc data disable"); adb("reverse", "--remove", "tcp:3001"); time.sleep(20); shot("47-offline-map")
    tap("דיווח שטח", scroll=False); time.sleep(3); tap("כללי"); type_into(0, "No signal here"); hide_kb()
    tap("שלח דיווח", scroll=False); time.sleep(6); shot("48-offline-report"); tap("חזרה למפה", scroll=False)
    time.sleep(3); shot("49-offline-pending")
    tap("SOS, פתח", scroll=False); time.sleep(2); hold().wait(); time.sleep(12); shot("50-sos-not-delivered")
    tab("מפה"); shot("50b-map-sos-not-delivered")
    tap("דיווח שטח", scroll=False); time.sleep(3); shot("50c-report-sos-not-delivered"); back(); time.sleep(2)
    adb("reverse", "tcp:3001", "tcp:3001"); sh("svc wifi enable; svc data enable"); time.sleep(20)

def reconnect():
    """Whatever happened offline, the rest of the walk needs the network."""
    adb("reverse", "tcp:3001", "tcp:3001"); sh("svc wifi enable; svc data enable"); time.sleep(5); clear_alerts()

def mission_pause():
    tab("מפה"); commander("pause"); time.sleep(8); shot("51-mission-paused"); clear_alerts(); shot("51b-mission-paused-sheet", both=False)
    commander("resume"); time.sleep(8); clear_alerts(); shot("52-mission-resumed", both=False)

def unassign():
    api("DELETE", f"/missions/{MISSION}/participants/{psql(f'select p.id from participations p join searchers s on s.id=p.searcher_id where s.phone=$$+972{PHONE[1:]}$$')}/assignment")
    time.sleep(8); shot("52b-unassigned", both=False); commander("assign", callsign(), "B"); time.sleep(8); shot("52c-moved"); clear_alerts()

def more():
    tab("עוד"); shot("53-more"); pages("53-more", 1)
    tap("סיימתי פעילות"); time.sleep(3); shot("54-finish-activity"); pages("54-finish-activity", 1)
    tap("סיים פעילות"); time.sleep(6)
    shot("55-ended"); tap("המסעות שלי"); time.sleep(3); shot("56-mymissions")
    # Only this walk's own throwaway database: the seed's searchers never leave the field by themselves.
    psql(f"update participations set status='ended', polygon_id=null, task_status=null where mission_id='{MISSION}'")
    commander("end"); time.sleep(8); restart(); time.sleep(6); shot("57-after-mission-end", both=False)
    if has("המסעות שלי"): tap("המסעות שלי", scroll=False)
    time.sleep(3); shot("58-mymissions-history"); tap("מסע 0412"); time.sleep(4); shot("59-history-details"); pages("59-history-details", 2)

for fn in [setup, splash, signin, name, join, waiting, tabs_unassigned, permissions, assign, searching, route, report,
           sighting, reports, messages, pause_search, sos, offline, reconnect, mission_pause, unassign, more]:
    step(fn.__name__, fn)
note("done")
