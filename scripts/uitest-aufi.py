#!/usr/bin/env python3
"""Scripted UI test for Muse Aufi trim build (id.aufi.bersih) on Redroid. v2 (run 4).

Reads pkg.txt (package written by the verdict step). Writes:
  uitest/<stage>.png, uitest/<stage>.xml, uitest/uitest.log
  uitest-summary.txt (CHECK lines), logcat-full.txt, uitest/logcat-app.txt
Every stage is best-effort: failures are logged, never abort the run.
Time budget: 40 minutes from script start, then go to final logcat.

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
TRANSLATOR_PICK = ["Free (Google)", "Google", "Gratis (Google)"]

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

def foreground_pkg():
    out = adb("shell", "dumpsys", "window", "windows")
    m = re.search(r"mCurrentFocus=Window\{[^}]*\s(\S+)/", out or "")
    if m:
        return m.group(1)
    # fallback: focused app line
    m2 = re.search(r"mFocusedApp=.*?(\S+)/", out or "")
    return m2.group(1) if m2 else ""

def relaunch():
    log(f"relaunch {PKG}")
    adb("shell", "am", "start", "-W", "-n", PKG + "/.MainActivity")
    sleep(3)

def ensure_foreground():
    """Return True if the app is in the foreground (relaunch if not)."""
    fg = foreground_pkg()
    if fg == PKG:
        return True
    log(f"foreground is {fg or '(unknown)'}, not {PKG} -> relaunch")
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
    log(f"uitest v2 start pkg={PKG}")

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
        xml1s = dump("01e-profile-sync")
        n1s = parse_nodes(xml1s)
        if tap_any(n1s, ["Sync across devices", "Sinkronkan antarperangkat"],
                   exact=True)[0]:
            sleep(2)
            xml3 = dump("03-sync-modal")
            shot("03-sync-modal")
            n3 = parse_nodes(xml3)
            log("SYNC-MODAL texts: " + " | ".join(all_texts(n3)))
            log("SYNC-MODAL clickable: " + clickable_list(n3))
            tapped = False
            for cand in SYNC_BUTTONS:
                if tap_text(n3, cand, exact=True):
                    tapped = True
                    break
            if not tapped:
                log("SYNC button not found by text; modal left open")
            sleep(3)
            xml4 = dump("04-sync-after")
            shot("04-sync-after")
            alive, _ = pid_alive()
            check("sync-modal-tanpa-crash", alive, f"sync tapped={tapped}")
            safe_back()
        else:
            check("sync-modal-tanpa-crash", False,
                  "row 'Sync across devices' not found")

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
            sel, hit = tap_any(n7, TRANSLATOR_PICK, exact=True)
            sleep(2)
            xml8 = dump("08-translate-google")
            shot("08-translate-google")
            n8 = parse_nodes(xml8)
            log("TRANSLATE-GOOGLE texts: " + " | ".join(all_texts(n8)))
            alive, _ = pid_alive()
            check("pilih-penerjemah-google",
                  bool(sel and alive and has_text(n8, "Google")),
                  f"tapped={hit}; screen still shows Google option")
            safe_back()
        else:
            check("pilih-penerjemah-google", False,
                  "row 'AI Translation Settings' not found")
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
            # Branch A: story screen with a chapter list -> tap Chapter 1.
            if tap_any(n13, ["Chapter 1", "Bab 1"], exact=True)[0]:
                sleep(4)
                xml14 = dump("14-chapter")
                shot("14-chapter")
                n14 = parse_nodes(xml14)
                log("CHAPTER texts: " + " | ".join(all_texts(n14)[:160]))
                log("CHAPTER clickable: " + clickable_list(n14))
                alive, _ = pid_alive()
                chapter_opened = alive
                check("buka-bab-tanpa-crash", alive,
                      "chapter screen reached via sample card")
            # Branch B: card tap filled the paste box -> look for an
            # open/listen button and proceed; else record what happened.
            elif has_text(n13, "novelphoenix.com", exact=False):
                log("CARD-OPEN: link pasted into box, looking for open button")
                opened = False
                for cand in ["Listen", "Open", "Play", "Dengarkan", "Buka"]:
                    if tap_text(n13, cand, exact=True):
                        opened = True
                        break
                sleep(4)
                xml14 = dump("14-chapter")
                shot("14-chapter")
                n14 = parse_nodes(xml14)
                log("CHAPTER texts: " + " | ".join(all_texts(n14)[:160]))
                alive, _ = pid_alive()
                chapter_opened = bool(opened and alive)
                check("buka-bab-tanpa-crash", chapter_opened,
                      f"via paste-box open button, tapped={opened}")
            else:
                alive, _ = pid_alive()
                check("buka-bab-tanpa-crash", False,
                      "card tap did not reach a chapter screen; see 13-card-open dump")
        else:
            check("buka-bab-tanpa-crash", False,
                  "sample card not found on Home (no Shadow Slave / LotM card)")

    # ---------- Stage 7b: putar + terjemah + voice picker (best effort) ----------
    if chapter_opened and budget_left():
        ensure_foreground()
        xmlc = dump("15-player")
        shot("15-player")
        nc = parse_nodes(xmlc)
        log("PLAYER texts: " + " | ".join(all_texts(nc)[:160]))
        log("PLAYER clickable: " + clickable_list(nc))
        # Play: look for a Play control (content-desc/text), then wait.
        played = False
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
        alive, _ = pid_alive()
        check("bab-putar-tanpa-crash", bool(alive),
              f"play tapped={played}; app alive after play")
        # Translate: look for a translate control on the chapter screen.
        translated = False
        for cand in ["Translate", "Terjemahkan"]:
            if tap_text(np_, cand, exact=True):
                translated = True
                break
        if translated:
            sleep(10)
            xmlt = dump("15c-translate")
            shot("15c-translate")
            nt = parse_nodes(xmlt)
            log("TRANSLATE texts: " + " | ".join(all_texts(nt)[:160]))
        alive, _ = pid_alive()
        check("bab-terjemah-google", bool(translated and alive),
              f"translate tapped={translated}; app alive after")
        # Voice picker: look for a voice selector (voice name / Voice row).
        voice_opened = False
        for n in np_:
            hay = (n["text"] + " " + n["cd"])
            if n["x"] is not None and n["clickable"] and any(
                    v in hay for v in ["Gadis", "Ardi", "Voice", "Suara"]):
                tap_node(n)
                voice_opened = True
                break
        if voice_opened:
            sleep(2)
            xmlv = dump("15d-voice-picker")
            shot("15d-voice-picker")
            nv = parse_nodes(xmlv)
            log("VOICE-PICKER texts: " + " | ".join(all_texts(nv)[:160]))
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
                  "no voice selector found on player screen (best effort)")
    elif budget_left():
        check("bab-putar-tanpa-crash", False, "chapter never opened")
        check("bab-terjemah-google", False, "chapter never opened")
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
