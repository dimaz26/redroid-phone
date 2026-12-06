#!/usr/bin/env python3
"""Scripted UI test for Muse Aufi trim build (id.aufi.bersih) on Redroid. v4 (run 6).

Reads pkg.txt (package written by the verdict step). Writes:
  uitest/<stage>.png, uitest/<stage>.xml, uitest/uitest.log
  uitest-summary.txt (CHECK lines), logcat-full.txt, uitest/logcat-app.txt
Every stage is best-effort: failures are logged, never abort the run.
Time budget: 40 minutes from script start, then go to final logcat.

v4 fixes (from run 5 / RUN5-VERDICT.md):
  (1) TRANSLATOR PICKER: the picker section only renders when the
      Auto translation Switch is ON (run 5 diagnosis: Switch
      checked=false, 6 swipes found nothing below; the user's 17:31
      screenshot shows Google / Gratis visible with auto-translation
      ON). v4 taps the Switch node by content-desc 'Auto translation'
      (the Switch — NOT the label TextView sharing the same text),
      re-dumps, verifies checked=true, THEN scrolls for the picker
      options (Free (Google) / Google / Gratis (Google)). Fallback:
      tap a 'Translator' row first if the options sit behind a
      picker sheet.
  (2) TRANSLATE 1 CHAPTER: no Translate button exists in the reader
      (run 5) — translation flows through auto-translation. v4 waits
      ~15s (x2) after opening the chapter and scores Indonesian
      stopwords in the long body paragraphs (the sample chapter is
      English, so Indonesian words in the body = Google translated it).
      The TTS dialog is dismissed before each reader step.
  (3) VOICE PICKER via Options: the reader dump has no voice nodes
      (run 5) — v4 opens the Options button, logs every clickable
      entry (evidence for next runs), and taps a voice entry
      (Voice/Suara/Gadis/Ardi) if one appears. Redroid has no TTS
      engine, so proof = picker opens + voice selected without a
      Premium banner (no audio).
  (4) SYNC EXECUTION: the Sync modal has no 'Sync Now' button — only
      Agree / Not now (run 5 dump 03-sync-modal.xml). v4 taps Agree
      and checks the app stays alive afterwards.
  (5) Best effort: Story memory screen open (log the stored-story
      count — a 2nd story cannot be fabricated on a fresh phone, so
      #2 itself stays unproven) + Smooth rewrite promo tap in the
      reader (no paywall expected — premium is patched open).
  Kept from v3: EN-first + ID fallback labels (user decision 19:01 —
  do NOT change the device locale); safe_back(); scroll_to_text();
  is_reader_open(); dismiss_tts_dialog(); foreground via
  ResumedActivity; tap Play exact.

v2 fixes (from run 3 / RUN3-VERDICT.md):
  (1) ENGLISH-FIRST matching. Redroid boots en-US, so the app UI is
      English. Every label is matched EN first, Indonesian as fallback.
      English labels are EVIDENCE, not guesses:
        - seen on-screen in run 3 dumps (00-home-after-onboard.xml,
          05-home.xml): Home/Library/Profile, Skip, "Shadow Slave .
          Chapter 1", "Lord of the Mysteries . Chapter 1".
        - verified present in the fix2 bundle string table
          (bundle-fix2.objdump.txt): App Language, AI Translation
          Settings, AI usage statistics, Sync across devices,
          Storage & Cache, Push notifications, Appearance,
          Listening & translation, Data & notifications,
          Terms & Policies, Support & Feedback, Social Media Links,
          Terms of Service, Privacy Policy, Open-source licenses,
          Rate Aufi, Guest, Sign in for free, Manage subscription,
          Logout, Delete account, Version {v}, Watch ad (...),
          Free (Google), Translate & rewrite, Google, Gemini.
      Section headers are rendered UPPERCASE by the app, so EN checks
      use e.g. "LISTENING & TRANSLATION" (stored "Listening &
      translation"). ONE honest gap: the HELP section header has no
      standalone English string in the bundle ("Help" as a label does
      not exist) — that section is checked via its 3 rows only.
  (2) NO Back key on the Home screen. run 3 pressed KEYEVENT 4 on Home
      and the app exited to the launcher; the script then tapped the
      Gallery icon. safe_back() dumps first and refuses Back on Home.
  (3) Foreground check before every stage: dumpsys mCurrentFocus must
      contain the package; if the app left the foreground, relaunch it
      (am start) and re-dump before continuing.
  (4) Open a chapter via the sample card on Home ("Shadow Slave .
      Chapter 1" / "Lord of the Mysteries . Chapter 1"), NOT via a
      search path that does not exist on a fresh phone.

v3 fixes (from run 4 / RUN4-VERDICT.md):
  (1) SCROLL BEFORE TAP for rows below the fold: stage Sync (the
      "Sync across devices" row is visible in run 4 dump 01b after one
      swipe, but stage 3 dumped the Profile TOP without scrolling) and
      stage translator picker (run 4 dump 07 shows only the top of
      "Translate & rewrite"; the Google/Gratis vs Gemini options are
      below). scroll_to_text() swipes up + re-dumps until the target
      is visible, then taps.
  (2) Correct "chapter open" detection: tapping the sample card opens
      the reader DIRECTLY (run 4 dump 13: title + body text + player
      bar). v2 wrongly required a node exactly "Chapter 1" (chapter
      list screen). is_reader_open() = title + long body text +
      player bar (Play/Chapter list/Next chapter/Previous chapter).
  (3) Dismiss the "No speech voice installed" dialog (Redroid has no
      TTS engine — not a crash) with Cancel before the play/translate/
      picker steps, or it covers the screen (run 4 dump 13).
  (4) Fix foreground detection: v2 foreground_pkg() returned
      "(unknown)" 6x in run 4 (relaunch before every stage). v3 logs
      the raw dumpsys lines and uses ResumedActivity (dumpsys activity
      activities) as the primary comparator, mCurrentFocus/mFocusedApp
      as fallback; relaunch ONLY when the foreground package is known
      and different; when unknown, verify by screen content instead
      of relaunching blindly.
  Kept from v2: EN-first + ID fallback labels (user decision 19:01 —
  do NOT change the device locale); safe_back() (never Back on Home);
  open chapter via sample card; foreground check before every tap.
  Bonus fix found while reading run 4 dumps: the Play tap in stage 7b
  matched "Expand player" first ("play" is a substring of "player");
  v3 taps the exact "Play" control first.
"""
import subprocess, time, os, re, sys
import xml.etree.ElementTree as ET

DEVICE = "localhost:5555"
PKG = "id.aufi.bersih"
if os.path.exists("pkg.txt"):
    v = open("pkg.txt").read().strip()
    if v:
        PKG = v
OUT = "uitest"
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
BUDGET = 40 * 60
SUMMARY = []

# ---------------- label tables: [EN, ID] (EN first) ----------------
NAV_HOME = ["Home", "Beranda"]
NAV_LIBRARY = ["Library", "Pustaka"]
NAV_PROFILE = ["Profile", "Profil"]
NAV_ABSENT = [["Leaderboard", "Peringkat"], ["Inbox", "Info"]]
ONBOARD_DISMISS = ["Skip", "Lewati", "Mulai"]

PROFILE_HAVE = [
    (["LISTENING & TRANSLATION", "Listening & translation",
      "DENGAR & TERJEMAHAN"], "section listen"),
    (["DATA & NOTIFICATIONS", "Data & notifications",
      "DATA & NOTIFIKASI"], "section data"),
    (["App Language", "Bahasa Aplikasi"], "row app language"),
    (["Appearance", "Tampilan"], "row appearance"),
    (["AI Translation Settings", "Pengaturan Terjemahan AI"],
     "row translate settings"),
    (["AI usage statistics", "Statistik penggunaan AI"],
     "row ai usage"),
    (["Sync across devices", "Sinkronkan antarperangkat"], "row sync"),
    (["Storage & Cache", "Penyimpanan & Cache"], "row storage"),
    (["Push notifications", "Notifikasi push"], "row push"),
]
PROFILE_GONE = [
    (["TERMS & POLICIES", "Terms & Policies", "SYARAT & KETENTUAN"],
     "section terms"),
    (["Support & Feedback", "Dukungan & Masukan"], "row support"),
    (["Social Media Links", "Tautan Media Sosial"], "row social"),
    (["Rate Aufi", "Beri nilai Aufi"], "row rate"),
    (["Terms of Service", "Ketentuan Layanan"], "row tos"),
    (["Privacy Policy", "Kebijakan Privasi"], "row privacy"),
    (["Open-source licenses", "Lisensi sumber terbuka"], "row oss"),
    (["Guest", "Tamu"], "guest card"),
    (["Sign in for free", "Masuk gratis"], "sign-in button"),
    (["Manage subscription", "Kelola langganan"], "manage sub"),
    (["Logout", "Keluar"], "sign out"),
    (["Delete account", "Hapus akun"], "delete account"),
    # BANTUAN section header: no standalone EN string in bundle, so the
    # section is proven gone via its 3 rows above; "BANTUAN" itself is
    # still checked (harmless in an EN UI).
    (["BANTUAN"], "section help header (ID only)"),
]
# Substring matches (rendered inside longer strings).
PROFILE_GONE_SUBSTR = [
    (["Watch ad", "Tonton iklan"], "reward button"),
    (["Version 6.6.0", "Versi 6.6.0"], "version footer"),
]
HOME_GONE = [["Upgrade"], ["Premium"], ["Update"], ["Perbarui"],
             ["Sign in", "Masuk"]]
LANG_HAVE = ["Bahasa Indonesia", "English"]
LANG_GONE = ["Ti\u1ebfng Vi\u1ec7t", "Espa\u00f1ol", "Portugu\u00eas",
             "\u0420\u0443\u0441\u0441\u043a\u0438\u0439", "\u4e2d\u6587",
             "\ud55c\uad6d\uc5b4"]
SYNC_BUTTONS = ["Sync Now", "Sync", "Sinkronkan sekarang", "Sinkronkan"]
TRANSLATOR_PICK = ["Free (Google)", "Google / Gratis",
                   "Gratis (Google)", "Google"]
TRANSLATOR_ROW = ["Translator", "Penerjemah"]
ID_STOPWORDS = [" yang ", " dan ", " adalah ", " dengan ", " untuk ",
                " tidak ", " dari ", " ini ", " itu ", " saat ",
                " ketika ", " sebuah ", " mereka ", " akan ", " sudah ",
                " dia ", " kami ", " kita ", " dalam ", " pada ",
                " juga ", " lalu ", " malam ", " mata ", " tangan ",
                " suara ", " dunia ", " anak ", " orang ", " jika ",
                " karena ", " setelah ", " sebelum ", " masih ",
                " hanya ", " bisa ", " harus ", " aku ", " kamu ",
                " tanpa "]

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        with open(f"{OUT}/uitest.log", "a") as f:
            f.write(line + "\n")
    except Exception:
        pass

def budget_left():
    return (time.time() - T0) < BUDGET

def adb(*args, timeout=120):
    try:
        r = subprocess.run(["adb", "-s", DEVICE] + [str(a) for a in args],
                           capture_output=True, text=True, timeout=timeout)
        return r.stdout
    except Exception as e:
        log(f"adb {' '.join(map(str, args))} ERROR: {e}")
        return ""

def shot(name):
    try:
        r = subprocess.run(["adb", "-s", DEVICE, "exec-out", "screencap", "-p"],
                           capture_output=True, timeout=60)
        p = f"{OUT}/{name}.png"
        with open(p, "wb") as f:
            f.write(r.stdout)
        log(f"shot {name}.png ({len(r.stdout)} bytes)")
    except Exception as e:
        log(f"shot {name} FAILED: {e}")

def dump(name, retries=2):
    xml = ""
    for _ in range(retries):
        adb("shell", "uiautomator", "dump", "/sdcard/window_dump.xml")
        subprocess.run(["adb", "-s", DEVICE, "pull", "/sdcard/window_dump.xml",
                        f"{OUT}/{name}.xml"], capture_output=True, text=True, timeout=60)
        try:
            with open(f"{OUT}/{name}.xml", encoding="utf-8", errors="replace") as f:
                xml = f.read()
            if xml.strip():
                break
        except Exception:
            pass
        time.sleep(2)
    log(f"dump {name}.xml ({len(xml)} chars)")
    return xml

def parse_nodes(xml):
    nodes = []
    if not xml:
        return nodes
    try:
        root = ET.fromstring(xml)
    except Exception as e:
        log(f"XML parse error: {e}")
        return nodes
    for n in root.iter("node"):
        t = n.get("text") or ""
        cd = n.get("content-desc") or ""
        b = n.get("bounds") or ""
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", b)
        cx = cy = None
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        nodes.append({"text": t, "cd": cd, "cls": n.get("class") or "",
                      "clickable": n.get("clickable") == "true",
                      "checked": n.get("checked") == "true",
                      "x": cx, "y": cy})
    return nodes

def all_texts(nodes):
    return [n["text"] for n in nodes if n["text"]]

def has_text(nodes, needle, exact=True):
    for n in nodes:
        if exact:
            if n["text"] == needle or n["cd"] == needle:
                return True
        else:
            if needle.lower() in (n["text"] + " " + n["cd"]).lower():
                return True
    return False

def has_any(nodes, candidates, substr=False):
    for c in candidates:
        if has_text(nodes, c, exact=not substr):
            return True, c
    return False, None

def find_tap(nodes, needle, exact=False):
    cands = []
    for n in nodes:
        hay = (n["text"] + " " + n["cd"]).strip()
        if not hay or n["x"] is None:
            continue
        hit = (n["text"] == needle or n["cd"] == needle) if exact else (needle.lower() in hay.lower())
        if hit:
            cands.append(n)
    if not cands:
        return None
    cands.sort(key=lambda n: (not n["clickable"]))
    return cands[0]

def tap_node(n):
    adb("shell", "input", "tap", n["x"], n["y"])
    log(f"TAP node @ ({n['x']},{n['y']}) text={n['text']!r} cd={n['cd']!r}")

def tap_any(nodes, candidates, exact=True):
    """Try each candidate in order; return (ok, matched_label)."""
    for c in candidates:
        n = find_tap(nodes, c, exact=exact)
        if n:
            tap_node(n)
            log(f"TAP matched {c!r}")
            return True, c
    log(f"TAP MISS any of {candidates}")
    return False, None

def tap_text(nodes, needle, exact=False):
    ok, _ = tap_any(nodes, [needle], exact=exact)
    return ok

def keyevent(code):
    adb("shell", "input", "keyevent", code)
    log(f"KEYEVENT {code}")

def swipe_up():
    adb("shell", "input", "swipe", 360, 1000, 360, 400, 300)
    log("SWIPE up")

def swipe_down():
    adb("shell", "input", "swipe", 360, 400, 360, 1000, 300)
    log("SWIPE down")

def scroll_to_text(candidates, max_swipes=6, dump_name="tmp-scroll",
                   substr=False):
    """Swipe up until any candidate label is visible on screen.
    Returns (nodes, hit_label) — hit_label is None if not found after
    max_swipes. The dump file ends up holding the LAST dump (with the
    target visible when found). v3 (run 4: Sync row + translator
    picker are below the fold; v2 dumped once without scrolling)."""
    nodes = []
    for i in range(max_swipes + 1):
        xml = dump(dump_name)
        nodes = parse_nodes(xml)
        ok, hit = has_any(nodes, candidates, substr=substr)
        if ok:
            log(f"scroll_to_text: found {hit!r} after {i} swipe(s)")
            return nodes, hit
        if i < max_swipes:
            swipe_up()
            sleep(1)
    log(f"scroll_to_text: NOT FOUND any of {candidates} after {max_swipes} swipes")
    return nodes, None

def is_reader_open(nodes):
    """Reader open = chapter title + body text + player bar.
    Evidence (run 4 dump 13-card-open.xml): title node
    'Shadow Slave - Chapter 1 - 1: Nightmare Begins', body paragraphs
    (long text nodes), player bar content-descs Close/Options/
    Expand player/Previous chapter/Play/Next chapter/Chapter list.
    v3: v2 wrongly required a node exactly 'Chapter 1'."""
    texts = all_texts(nodes)
    title = any("Chapter" in t for t in texts)
    body = any(len(t) > 80 for t in texts)
    player = all(
        any(n["cd"] == c for n in nodes)
        for c in ["Play", "Chapter list", "Next chapter", "Previous chapter"])
    log(f"is_reader_open: title={title} body={body} player={player}")
    return bool(title and body and player)

def dismiss_tts_dialog(nodes):
    """If the 'No speech voice installed' dialog is showing (Redroid has
    no TTS engine — not a crash), tap Cancel so the reader is usable.
    Evidence (run 4 dump 13): dialog title + 'Open settings'/'Cancel'
    buttons. Returns True if a Cancel tap was made."""
    if not has_text(nodes, "No speech voice installed"):
        return False
    log("TTS dialog present ('No speech voice installed') - tapping Cancel")
    ok, _ = tap_any(nodes, ["Cancel", "Batal"], exact=True)
    if not ok:
        log("TTS dialog Cancel NOT FOUND by text")
    return ok

def find_switch(nodes, cd_label):
    """Find a Switch node by content-desc (e.g. 'Auto translation').
    The label TextView shares the same text but is not clickable —
    only the Switch is. Returns the node or None.
    Evidence (run 5 dump 07-translate-settings.xml): [Switch]
    click=true checked=false cd='Auto translation'."""
    for n in nodes:
        if n["cd"] == cd_label and "Switch" in n["cls"] and n["x"] is not None:
            return n
    return None

def switch_checked(nodes, cd_label):
    """True/False if the Switch with this content-desc exists, else None."""
    sw = find_switch(nodes, cd_label)
    return sw["checked"] if sw is not None else None

def indonesian_body_score(nodes):
    """Count distinct Indonesian stopwords in long body paragraphs.
    The sample chapter is English; Indonesian words in the body mean
    auto-translation (Google) actually rewrote the text. Returns
    (distinct_stopword_count, first_long_paragraph_snippet).
    Threshold used by the caller: >= 4 distinct stopwords."""
    body = []
    for n in nodes:
        t = n["text"] or ""
        if len(t) > 80:
            body.append(t)
    joined = " " + " ".join(body).lower() + " "
    joined = re.sub(r"[^a-z ]", " ", joined)
    found = set()
    for w in ID_STOPWORDS:
        if w in joined:
            found.add(w.strip())
    snippet = body[0][:200] if body else ""
    return len(found), snippet

def pid_alive():
    out = adb("shell", "pidof", PKG)
    alive = bool(out.strip())
    pid = out.strip().split()[0] if out.strip() else ""
    log(f"pid {PKG}: {pid or 'GONE'} alive={alive}")
    return alive, pid

def is_home_screen(nodes):
    """Home = bottom nav present + hero text (EN or ID)."""
    nav = has_text(nodes, "Home") or has_text(nodes, "Beranda")
    hero = (has_text(nodes, "What to listen to today?", exact=False)
            or has_text(nodes, "Paste a chapter link", exact=False)
            or has_text(nodes, "Dengarkan", exact=False))
    return bool(nav and hero)

def dump_shows_app(nodes):
    """Heuristic: the dump shows OUR app (not the launcher/another app).
    Bottom-nav labels cover most screens; the reader has no bottom nav,
    so player-bar content (is_reader_open) counts too."""
    for cand in ["Home", "Library", "Profile", "Beranda", "Pustaka", "Profil"]:
        if has_text(nodes, cand):
            return True
    return is_reader_open(nodes)

def foreground_pkg():
    """Return the foreground package, or '' if unknown.
    v3: v2 only parsed mCurrentFocus from `dumpsys window windows` and
    returned '(unknown)' 6x in run 4. Now: log the RAW evidence lines
    (so the next failure can be diagnosed from uitest.log) and try
    ResumedActivity first (`dumpsys activity activities`), then
    mCurrentFocus / mFocusedApp."""
    out = adb("shell", "dumpsys", "activity", "activities")
    for line in (out or "").splitlines():
        if "ResumedActivity" in line or "mResumedActivity" in line:
            log("dumpsys ResumedActivity RAW: " + line.strip()[:300])
            m = re.search(
                r"(?:ResumedActivity|mResumedActivity):\s*ActivityRecord\{[^}]*\s([\w.]+)/",
                line)
            if m:
                return m.group(1)
    out2 = adb("shell", "dumpsys", "window", "windows")
    for line in (out2 or "").splitlines():
        if "mCurrentFocus" in line or "mFocusedApp" in line:
            log("dumpsys window RAW: " + line.strip()[:300])
    m = re.search(r"mCurrentFocus=Window\{[^}]*\s([\w.]+)/", out2 or "")
    if m:
        return m.group(1)
    m2 = re.search(r"mFocusedApp=.*?([\w.]+)/", out2 or "")
    return m2.group(1) if m2 else ""

def relaunch():
    log(f"relaunch {PKG}")
    adb("shell", "am", "start", "-W", "-n", PKG + "/.MainActivity")
    sleep(3)

def ensure_foreground():
    """Return True if the app is in the foreground (relaunch if not).
    v3: relaunch ONLY when the foreground package is KNOWN and different.
    When dumpsys yields nothing, verify by screen content instead of
    relaunching blindly (v2 relaunched 6x on '(unknown)' in run 4)."""
    fg = foreground_pkg()
    if fg == PKG:
        return True
    if fg:
        log(f"foreground is {fg}, not {PKG} -> relaunch")
        relaunch()
        fg2 = foreground_pkg()
        log(f"foreground after relaunch: {fg2 or '(unknown)'}")
        return fg2 == PKG
    log("foreground UNKNOWN from dumpsys - verifying by screen content")
    xml = dump("tmp-fgcheck")
    nodes = parse_nodes(xml)
    if dump_shows_app(nodes):
        log("dump shows app UI - treating as foreground (no relaunch)")
        return True
    log("dump does not show app UI -> relaunch")
    relaunch()
    fg2 = foreground_pkg()
    log(f"foreground after relaunch: {fg2 or '(unknown)'}")
    return fg2 == PKG

def safe_back():
    """Back, but NEVER on the Home screen (run 3 bug: Back on Home
    exited to the launcher and the script tapped Gallery)."""
    xml = dump("tmp-safeback")
    nodes = parse_nodes(xml)
    if is_home_screen(nodes):
        log("safe_back: on Home screen, Back SKIPPED")
        return False
    keyevent(4)
    sleep(2)
    return True

def check(name, cond, detail=""):
    SUMMARY.append((name, "LOLOS" if cond else "GAGAL", detail))
    log(f"CHECK {name}: {'LOLOS' if cond else 'GAGAL'} {detail}")

def sleep(s):
    log(f"sleep {s}s")
    time.sleep(s)

def clickable_list(nodes):
    return " | ".join(
        [f"{n['text'] or n['cd']}@({n['x']},{n['y']})"
         for n in nodes if n["clickable"] and (n["text"] or n["cd"])])

def go_tab(candidates):
    """Tap a bottom-nav tab by label (EN first); return fresh nodes or None."""
    ensure_foreground()
    xml = dump("tmp-gotab")
    nodes = parse_nodes(xml)
    ok, _ = tap_any(nodes, candidates, exact=True)
    if ok:
        sleep(2)
        return True
    return False

def main():
    log(f"uitest v4 start pkg={PKG}")

    # ---------- Stage 0: home after launch ----------
    ensure_foreground()
    xml0 = dump("00-home")
    shot("00-home")
    n0 = parse_nodes(xml0)
    log("HOME texts: " + " | ".join(all_texts(n0)[:120]))
    locale = "EN" if has_text(n0, "Home") else ("ID" if has_text(n0, "Beranda") else "?")
    log(f"detected UI locale: {locale}")
    for b in ONBOARD_DISMISS:
        if tap_text(n0, b, exact=True):
            sleep(2)
            xml0 = dump("00-home-after-onboard")
            shot("00-home-after-onboard")
            n0 = parse_nodes(xml0)
            break
    nav = {}
    for label, cands in [("Home", NAV_HOME), ("Library", NAV_LIBRARY),
                         ("Profile", NAV_PROFILE)]:
        ok, hit = has_any(n0, cands)
        nav[label] = hit or False
    nav_absent = {}
    for cands in NAV_ABSENT:
        ok, hit = has_any(n0, cands)
        nav_absent[cands[0]] = hit or False
    log(f"NAV home: {nav} absent-check(True=BAD): {nav_absent}")
    check("nav-bawah-tanpa-peringkat-info",
          bool(nav.get("Home") and nav.get("Library") and nav.get("Profile")
               and not any(nav_absent.values())),
          f"locale={locale} {nav} {nav_absent}")
    gone_home = {}
    for cands in HOME_GONE:
        ok, hit = has_any(n0, cands)
        gone_home[cands[0]] = hit or False
    log(f"HOME gone-check (True=BAD): {gone_home}")
    check("home-tanpa-nag-upgrade", not any(gone_home.values()), str(gone_home))
    alive, _ = pid_alive()
    check("boot-tamu-tanpa-crash", alive, "pid alive after launch+wait")

    # ---------- Stage 1: Profil ----------
    if budget_left() and tap_any(n0, NAV_PROFILE, exact=True)[0]:
        sleep(3)
        xml1 = dump("01-profile")
        shot("01-profile")
        n1 = parse_nodes(xml1)
        swipe_up(); sleep(1)
        xml1b = dump("01b-profile-scroll")
        shot("01b-profile-scroll")
        n1b = parse_nodes(xml1b)
        swipe_up(); sleep(1)
        xml1c = dump("01c-profile-scroll2")
        shot("01c-profile-scroll2")
        n1c = parse_nodes(xml1c)
        prof = n1 + n1b + n1c
        log("PROFILE texts: " + " | ".join(all_texts(prof)[:160]))
        have = {}
        for cands, why in PROFILE_HAVE:
            ok, hit = has_any(prof, cands)
            have[why] = hit or False
        gone = {}
        for cands, why in PROFILE_GONE:
            ok, hit = has_any(prof, cands)
            gone[why] = hit or False
        for cands, why in PROFILE_GONE_SUBSTR:
            ok, hit = has_any(prof, cands, substr=True)
            gone[why] = hit or False
        log(f"PROFILE have: {have}")
        log(f"PROFILE gone-check (True=BAD, masih ada): {gone}")
        check("profil-seksi-tetap-ada", all(have.values()), str(have))
        check("profil-pangkas-hilang", not any(gone.values()), str(gone))
    else:
        check("profil-seksi-tetap-ada", False, "tab Profile not found")
        check("profil-pangkas-hilang", False, "tab Profile not found")

    # ---------- Stage 2: Bahasa Aplikasi ----------
    if budget_left():
        ensure_foreground()
        swipe_down(); sleep(1); swipe_down(); sleep(1)
        xml1t = dump("01d-profile-top")
        n1t = parse_nodes(xml1t)
        if tap_any(n1t, ["App Language", "Bahasa Aplikasi"], exact=True)[0]:
            sleep(2)
            xml2 = dump("02-language")
            shot("02-language")
            n2 = parse_nodes(xml2)
            log("LANGUAGE texts: " + " | ".join(all_texts(n2)))
            lang_have = {t: has_text(n2, t) for t in LANG_HAVE}
            lang_gone = {t: has_text(n2, t) for t in LANG_GONE}
            log(f"LANGUAGE have: {lang_have} gone-check(True=BAD): {lang_gone}")
            check("bahasa-aplikasi-2-baris",
                  bool(lang_have.get("Bahasa Indonesia") and lang_have.get("English")
                       and not any(lang_gone.values())),
                  str(lang_have) + " " + str(lang_gone))
            safe_back()
        else:
            check("bahasa-aplikasi-2-baris", False, "row 'App Language' not found")

    # ---------- Stage 3: Sinkronkan modal ----------
    if budget_left():
        ensure_foreground()
        # v3: the Sync row is BELOW the fold on a fresh Profile screen
        # (run 4 dump 01e shows only the top; the row appears in 01b
        # after one swipe up). Scroll until it is visible, then tap.
        n1s, sync_hit = scroll_to_text(
            ["Sync across devices", "Sinkronkan antarperangkat"],
            max_swipes=5, dump_name="01e-profile-sync")
        shot("01e-profile-sync")
        if sync_hit and tap_any(n1s, [sync_hit], exact=False)[0]:
            sleep(2)
            xml3 = dump("03-sync-modal")
            shot("03-sync-modal")
            n3 = parse_nodes(xml3)
            log("SYNC-MODAL texts: " + " | ".join(all_texts(n3)))
            log("SYNC-MODAL clickable: " + clickable_list(n3))
            # v4 (run 5 diagnosis): this modal has NO 'Sync Now' button
            # — only Agree / Not now (dump 03-sync-modal.xml). Tap Agree
            # to actually EXECUTE the sync consent, then check the app
            # stays alive (the sync itself needs Google auth, which is
            # stubbed out — what is proven here is no crash on Agree).
            tapped = False
            agree = find_tap(n3, "Agree", exact=True)
            if agree is not None:
                tap_node(agree)
                tapped = True
                log("TAP Agree in Sync modal")
            else:
                log("Agree button NOT FOUND in Sync modal")
            sleep(3)
            xml4 = dump("04-sync-after")
            shot("04-sync-after")
            n4 = parse_nodes(xml4)
            log("SYNC-AFTER texts: " + " | ".join(all_texts(n4)[:160]))
            alive, _ = pid_alive()
            check("sync-modal-tanpa-crash", alive, f"agree tapped={tapped}")
            safe_back()
        else:
            check("sync-modal-tanpa-crash", False,
                  "row 'Sync across devices' not found after scrolling")

    # ---------- Stage 4: home + nav re-check ----------
    n5 = []
    if budget_left():
        go_tab(NAV_HOME)
        sleep(1)
        xml5 = dump("05-home")
        shot("05-home")
        n5 = parse_nodes(xml5)
        nav2 = {}
        for label, cands in [("Home", NAV_HOME), ("Library", NAV_LIBRARY),
                             ("Profile", NAV_PROFILE)]:
            ok, hit = has_any(n5, cands)
            nav2[label] = hit or False
        nav2_absent = {}
        for cands in NAV_ABSENT:
            ok, hit = has_any(n5, cands)
            nav2_absent[cands[0]] = hit or False
        log(f"NAV re-check: {nav2} absent(True=BAD): {nav2_absent}")
        check("nav-bawah-recheck",
              bool(nav2.get("Home") and nav2.get("Library") and nav2.get("Profile")
                   and not any(nav2_absent.values())),
              str(nav2) + " " + str(nav2_absent))

    # ---------- Stage 5: Library ----------
    if budget_left() and tap_any(n5, NAV_LIBRARY, exact=True)[0]:
        sleep(2)
        xml6 = dump("06-library")
        shot("06-library")
        lib_nodes = parse_nodes(xml6)
        log("LIBRARY texts: " + " | ".join(all_texts(lib_nodes)))
        log("LIBRARY clickable: " + clickable_list(lib_nodes))

    # ---------- Stage 6: Pengaturan Terjemahan AI (pilih Google, tanpa key) ----------
    if budget_left():
        go_tab(NAV_PROFILE)
        sleep(1)
        xml6q = dump("06c-profile2")
        n6q = parse_nodes(xml6q)
        if tap_any(n6q, ["AI Translation Settings", "Pengaturan Terjemahan AI"],
                   exact=True)[0]:
            sleep(2)
            xml7 = dump("07-translate-settings")
            shot("07-translate-settings")
            n7 = parse_nodes(xml7)
            log("TRANSLATE-SETTINGS texts: " + " | ".join(all_texts(n7)))
            # v4 (run 5 diagnosis): the translator picker section is
            # only rendered when Auto translation is ON (run 5 dump:
            # Switch checked=false, 6 swipes found nothing below; the
            # user's 17:31 screenshot shows Google / Gratis visible
            # with auto-translation ON). Turn the Switch ON first —
            # tap the Switch node by content-desc, NOT the label
            # TextView sharing the same text — re-dump, verify
            # checked=true.
            auto_on = switch_checked(n7, "Auto translation")
            log(f"Auto translation switch checked={auto_on}")
            if auto_on is False:
                sw = find_switch(n7, "Auto translation")
                if sw is not None:
                    tap_node(sw)
                    sleep(2)
                    xml7a = dump("07a-auto-on")
                    shot("07a-auto-on")
                    n7a = parse_nodes(xml7a)
                    auto_on = switch_checked(n7a, "Auto translation")
                    log(f"Auto translation after tap checked={auto_on}")
                    log("AUTO-ON texts: " + " | ".join(all_texts(n7a)))
                    n7 = n7a
                else:
                    log("Auto translation Switch node NOT FOUND")
            # The translator picker (Free (Google) vs Gemini) lives
            # below the fold once ON — scroll until an option is
            # visible, then tap it.
            n7s, pick_hit = scroll_to_text(TRANSLATOR_PICK, max_swipes=6,
                                           dump_name="07b-translate-scroll",
                                           substr=True)
            if pick_hit is None:
                # Fallback: the options may sit behind a picker sheet
                # opened from a 'Translator' row. Try that row, then
                # search once more.
                row = find_tap(n7s, "Translator", exact=False)
                if row is None:
                    row = find_tap(n7s, "Penerjemah", exact=False)
                if row is not None:
                    log("translator row found - tapping to open picker sheet")
                    tap_node(row)
                    sleep(2)
                    xml7c = dump("07c-translator-sheet")
                    shot("07c-translator-sheet")
                    n7s, pick_hit = scroll_to_text(
                        TRANSLATOR_PICK, max_swipes=3,
                        dump_name="07c-translator-sheet", substr=True)
            shot("07b-translate-scroll")
            log("TRANSLATE-SCROLL texts: " + " | ".join(all_texts(n7s)))
            sel = False
            hit = None
            if pick_hit:
                sel, hit = tap_any(n7s, [pick_hit], exact=False)
            sleep(2)
            xml8 = dump("08-translate-google")
            shot("08-translate-google")
            n8 = parse_nodes(xml8)
            log("TRANSLATE-GOOGLE texts: " + " | ".join(all_texts(n8)))
            alive, _ = pid_alive()
            still_there, _ = has_any(n8, TRANSLATOR_PICK, substr=True)
            check("pilih-penerjemah-google",
                  bool(sel and alive and still_there),
                  f"auto_on={auto_on} tapped={hit}; Google option still on screen={still_there}")
            # Best effort: open the Story memory screen (button on this
            # screen) and log how many stories are stored. A 2nd story
            # cannot be fabricated on a fresh phone, so story-memory #2
            # itself stays unproven — this only proves the screen opens
            # without crash.
            if budget_left():
                sm = find_tap(n8, "Story memory", exact=False)
                if sm is not None:
                    tap_node(sm)
                    sleep(2)
                    xml8b = dump("08b-story-memory")
                    shot("08b-story-memory")
                    n8b2 = parse_nodes(xml8b)
                    log("STORY-MEMORY texts: " + " | ".join(all_texts(n8b2)))
                    alive2, _ = pid_alive()
                    check("story-memory-layar-terbuka", bool(alive2),
                          "screen opened; stored-story count in dump text above")
                    safe_back()
                    sleep(1)
                else:
                    check("story-memory-layar-terbuka", False,
                          "Story memory button not found on Translate screen")
            safe_back()
        else:
            check("pilih-penerjemah-google", False,
                  "row 'AI Translation Settings' not found")
            check("story-memory-layar-terbuka", False,
                  "Translate settings never opened")
        safe_back()

    # ---------- Stage 7: buka bab via kartu contoh di Beranda ----------
    chapter_opened = False
    if budget_left():
        go_tab(NAV_HOME)
        sleep(1)
        xml9 = dump("09-home-explore")
        shot("09-home-explore")
        n9 = parse_nodes(xml9)
        log("HOME-EXPLORE texts: " + " | ".join(all_texts(n9)))
        log("HOME-EXPLORE clickable: " + clickable_list(n9))
        # Tap the Shadow Slave sample card (title is locale-independent).
        card = find_tap(n9, "Shadow Slave", exact=False)
        if card is None:
            card = find_tap(n9, "Lord of the Mysteries", exact=False)
        if card is not None:
            tap_node(card)
            sleep(4)
            xml13 = dump("13-card-open")
            shot("13-card-open")
            n13 = parse_nodes(xml13)
            log("CARD-OPEN texts: " + " | ".join(all_texts(n13)))
            log("CARD-OPEN clickable: " + clickable_list(n13))
            # v3: tapping the sample card opens the reader DIRECTLY (no
            # chapter-list screen in between — run 4 dump 13 proves it:
            # chapter title + body text + player bar). v2 Branch A
            # wrongly required a node exactly "Chapter 1".
            chapter_opened = is_reader_open(n13)
            if chapter_opened:
                # v3: dismiss the "No speech voice installed" dialog
                # (Redroid has no TTS engine — not a crash) before the
                # play/translate/picker steps, or it covers the screen.
                if dismiss_tts_dialog(n13):
                    sleep(2)
                    xml13b = dump("13b-reader")
                    shot("13b-reader")
                    n13b = parse_nodes(xml13b)
                    log("READER texts: " + " | ".join(all_texts(n13b)[:160]))
                    chapter_opened = is_reader_open(n13b)
            alive, _ = pid_alive()
            chapter_opened = bool(chapter_opened and alive)
            check("buka-bab-tanpa-crash", chapter_opened,
                  "reader open (title + body + player bar)"
                  if chapter_opened else
                  "card tap did not reach the reader; see 13-card-open dump")
        else:
            check("buka-bab-tanpa-crash", False,
                  "sample card not found on Home (no Shadow Slave / LotM card)")

    # ---------- Stage 7b: terjemah (observasi) + putar + rewrite + voice picker ----------
    if chapter_opened and budget_left():
        ensure_foreground()
        # (a) TRANSLATE OBSERVATION: there is NO Translate button in the
        # reader (run 5 diagnosis) — translation flows through
        # auto-translation, which stage 6 turned ON with Google as the
        # translator. Dismiss the TTS dialog first so it does not cover
        # the reader, then wait for the network translation and score
        # Indonesian stopwords in the long body paragraphs (the sample
        # chapter is English — Indonesian words in the body mean Google
        # translated it). Two attempts, 15s each.
        xmlc0 = dump("15-translate-wait")
        nc0 = parse_nodes(xmlc0)
        dismiss_tts_dialog(nc0)
        translated = False
        score = 0
        snippet = ""
        for attempt in range(2):
            sleep(15)
            xmlt = dump(f"15a-translate-check{attempt}")
            shot(f"15a-translate-check{attempt}")
            nt = parse_nodes(xmlt)
            dismiss_tts_dialog(nt)
            score, snippet = indonesian_body_score(nt)
            log(f"translate check attempt {attempt}: id_score={score} "
                f"snippet={snippet[:200]!r}")
            if score >= 4:
                translated = True
                break
        alive, _ = pid_alive()
        check("bab-terjemah-google", bool(translated and alive),
              f"id_score={score} snippet={snippet[:120]!r}")
        # (b) PLAY: tap the exact "Play" control, then wait.
        # v3: "Expand player" also contains "play" and sorts BEFORE the
        # Play button in document order — substring matching would tap
        # the wrong control. Exact match first, substring fallback.
        ensure_foreground()
        xmlc = dump("15-player")
        shot("15-player")
        nc = parse_nodes(xmlc)
        log("PLAYER texts: " + " | ".join(all_texts(nc)[:160]))
        log("PLAYER clickable: " + clickable_list(nc))
        played = False
        for n in nc:
            if n["x"] is not None and (n["text"] == "Play" or n["cd"] == "Play"):
                tap_node(n)
                played = True
                break
        if not played:
            for n in nc:
                hay = (n["text"] + " " + n["cd"]).lower()
                if n["x"] is not None and ("play" in hay or "putar" in hay):
                    tap_node(n)
                    played = True
                    break
        sleep(5)
        xmlp = dump("15b-player-after-play")
        shot("15b-player-after-play")
        np_ = parse_nodes(xmlp)
        log("PLAYER-AFTER-PLAY texts: " + " | ".join(all_texts(np_)[:160]))
        dismiss_tts_dialog(np_)
        alive, _ = pid_alive()
        check("bab-putar-tanpa-crash", bool(alive),
              f"play tapped={played}; app alive after play")
        # (c) REWRITE PROMO (best effort): the reader shows a
        # "New: Smooth rewrite with AI" promo button. Tap it and check
        # the app stays alive with no Premium/Upgrade banner (premium
        # is patched open, so the rewrite flow should not paywall).
        ensure_foreground()
        xmlr = dump("15c-rewrite-check")
        nr = parse_nodes(xmlr)
        promo = find_tap(nr, "Smooth rewrite", exact=False)
        if promo is not None:
            tap_node(promo)
            sleep(3)
            xmlr2 = dump("15c-rewrite-open")
            shot("15c-rewrite-open")
            nr2 = parse_nodes(xmlr2)
            log("REWRITE-OPEN texts: " + " | ".join(all_texts(nr2)[:160]))
            banner = any(has_text(nr2, b) for b in
                         ["Premium", "Upgrade", "Go Premium"])
            alive, _ = pid_alive()
            check("rewrite-promo-tanpa-paywall", bool(alive and not banner),
                  f"banner={banner}; app alive={alive}")
            safe_back()
            sleep(1)
        else:
            check("rewrite-promo-tanpa-paywall", False,
                  "Smooth rewrite promo button not found in reader")
        # (d) VOICE PICKER via Options: the reader dump has no voice
        # nodes (run 5 diagnosis) — the entry point is most likely
        # behind the Options button (or the expanded player). Open
        # Options, log every clickable entry (evidence for next runs),
        # then tap a voice entry if one appears. Redroid has no TTS
        # engine, so proof = picker opens + a voice is selectable
        # without a Premium banner (no audio).
        ensure_foreground()
        xmlo = dump("15d-options-check")
        no = parse_nodes(xmlo)
        dismiss_tts_dialog(no)
        opt = find_tap(no, "Options", exact=True)
        if opt is not None:
            tap_node(opt)
            sleep(2)
            xmlm = dump("15d-options-menu")
            shot("15d-options-menu")
            nm = parse_nodes(xmlm)
            log("OPTIONS-MENU texts: " + " | ".join(all_texts(nm)))
            log("OPTIONS-MENU clickable: " + clickable_list(nm))
            voice_opened = False
            for cand in ["Voice", "Suara", "Gadis", "Ardi"]:
                n_voice = find_tap(nm, cand, exact=False)
                if n_voice is not None:
                    tap_node(n_voice)
                    voice_opened = True
                    log(f"voice entry tapped via {cand!r}")
                    break
            if voice_opened:
                sleep(2)
                xmlv = dump("15e-voice-picker")
                shot("15e-voice-picker")
                nv = parse_nodes(xmlv)
                log("VOICE-PICKER texts: " + " | ".join(all_texts(nv)[:160]))
                dismiss_tts_dialog(nv)
                has_voice = any(has_text(nv, v) for v in
                                ["Gadis", "Ardi", "Google", "Device", "TikTok"])
                banner = any(has_text(nv, b) for b in
                             ["Premium", "Upgrade", "Go Premium"])
                alive, _ = pid_alive()
                check("voice-picker-tanpa-banner",
                      bool(has_voice and not banner and alive),
                      f"voices shown={has_voice} banner={banner}")
            else:
                check("voice-picker-tanpa-banner", False,
                      "no voice entry in Options menu; clickable: "
                      + clickable_list(nm))
        else:
            check("voice-picker-tanpa-banner", False,
                  "Options button not found in reader")
    elif budget_left():
        check("bab-terjemah-google", False, "chapter never opened")
        check("bab-putar-tanpa-crash", False, "chapter never opened")
        check("rewrite-promo-tanpa-paywall", False, "chapter never opened")
        check("voice-picker-tanpa-banner", False, "chapter never opened")

    # ---------- Stage 8: final logcat + summary ----------
    alive, pid = pid_alive()
    if pid:
        out = adb("shell", "logcat", "-d", "--pid", pid)
        with open(f"{OUT}/logcat-app.txt", "w") as f:
            f.write(out)
        log(f"logcat-app.txt ({len(out)} chars, pid {pid})")
        fatal = "FATAL EXCEPTION" in out
        sig = "Fatal signal" in out
        log(f"app logcat: FATAL EXCEPTION={fatal} Fatal signal={sig}")
        check("logcat-tanpa-crash-app", not fatal and not sig, f"fatal={fatal} sig={sig}")
    full = adb("logcat", "-d")
    with open("logcat-full.txt", "w") as f:
        f.write(full)
    log(f"logcat-full.txt ({len(full)} chars)")
    shot("99-final")
    with open("uitest-summary.txt", "w") as f:
        for name, res, detail in SUMMARY:
            f.write(f"{res} | {name} | {detail}\n")
    log("uitest done")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"uitest TOP-LEVEL ERROR: {e!r}")
        try:
            with open("uitest-summary.txt", "w") as f:
                for name, res, detail in SUMMARY:
                    f.write(f"{res} | {name} | {detail}\n")
                f.write(f"GAGAL | uitest-top-level-error | {e!r}\n")
        except Exception:
            pass
        sys.exit(0)
