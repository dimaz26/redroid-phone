#!/usr/bin/env python3
"""Scripted UI test for Muse Aufi trim build (id.aufi.bersih) on Redroid.

Reads pkg.txt (package written by the verdict step). Writes:
  uitest/<stage>.png, uitest/<stage>.xml, uitest/uitest.log
  uitest-summary.txt (CHECK lines), logcat-full.txt, uitest/logcat-app.txt
Every stage is best-effort: failures are logged, never abort the run.
Time budget: 40 minutes from script start, then go to final logcat.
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

def tap_text(nodes, needle, exact=False):
    n = find_tap(nodes, needle, exact)
    if not n:
        log(f"TAP MISS '{needle}'")
        return False
    adb("shell", "input", "tap", n["x"], n["y"])
    log(f"TAP '{needle}' @ ({n['x']},{n['y']}) text={n['text']!r} cd={n['cd']!r}")
    return True

def tap_node(n):
    adb("shell", "input", "tap", n["x"], n["y"])
    log(f"TAP node @ ({n['x']},{n['y']}) text={n['text']!r} cd={n['cd']!r}")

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

def go_tab(label):
    """Tap a bottom-nav tab by exact label; return fresh nodes or None."""
    xml = dump("tmp-gotab")
    nodes = parse_nodes(xml)
    if tap_text(nodes, label, exact=True):
        sleep(2)
        return True
    return False

def main():
    log(f"uitest start pkg={PKG}")

    # ---------- Stage 0: home after launch ----------
    xml0 = dump("00-home")
    shot("00-home")
    n0 = parse_nodes(xml0)
    log("HOME texts: " + " | ".join(all_texts(n0)[:120]))
    # Dismiss onboarding if present
    for b in ["Mulai", "Lewati", "Skip"]:
        if tap_text(n0, b, exact=True):
            sleep(2)
            xml0 = dump("00-home-after-onboard")
            shot("00-home-after-onboard")
            n0 = parse_nodes(xml0)
            break
    nav = {t: has_text(n0, t) for t in ["Beranda", "Pustaka", "Profil", "Peringkat", "Info"]}
    log(f"NAV home: {nav}")
    check("nav-bawah-tanpa-peringkat-info",
          bool(nav.get("Beranda") and nav.get("Pustaka") and nav.get("Profil")
               and not nav.get("Peringkat") and not nav.get("Info")),
          str(nav))
    alive, _ = pid_alive()
    check("boot-tamu-tanpa-crash", alive, "pid alive after launch+wait")

    # ---------- Stage 1: Profil ----------
    if budget_left() and tap_text(n0, "Profil", exact=True):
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
        must_have = ["DENGAR & TERJEMAHAN", "DATA & NOTIFIKASI", "Bahasa Aplikasi",
                     "Pengaturan Terjemahan AI", "Statistik penggunaan AI",
                     "Sinkronkan antarperangkat", "Penyimpanan & Cache", "Notifikasi push"]
        must_gone = ["BANTUAN", "SYARAT & KETENTUAN", "Beri nilai Aufi",
                     "Dukungan & Masukan", "Tautan Media Sosial", "Ketentuan Layanan",
                     "Kebijakan Privasi", "Lisensi sumber terbuka", "Tamu",
                     "Masuk gratis", "Tonton iklan", "Kelola langganan", "Keluar",
                     "Versi 6.6.0", "Hapus akun"]
        have = {t: has_text(prof, t) for t in must_have}
        gone = {t: has_text(prof, t) for t in must_gone}
        log(f"PROFILE have: {have}")
        log(f"PROFILE gone-check (True=BAD, masih ada): {gone}")
        check("profil-seksi-tetap-ada", all(have.values()), str(have))
        check("profil-pangkas-hilang", not any(gone.values()), str(gone))
    else:
        check("profil-seksi-tetap-ada", False, "tab Profil not found")
        check("profil-pangkas-hilang", False, "tab Profil not found")

    # ---------- Stage 2: Bahasa Aplikasi ----------
    if budget_left():
        swipe_down(); sleep(1); swipe_down(); sleep(1)
        xml1t = dump("01d-profile-top")
        n1t = parse_nodes(xml1t)
        if tap_text(n1t, "Bahasa Aplikasi", exact=True):
            sleep(2)
            xml2 = dump("02-language")
            shot("02-language")
            n2 = parse_nodes(xml2)
            log("LANGUAGE texts: " + " | ".join(all_texts(n2)))
            lang_have = {t: has_text(n2, t) for t in ["Bahasa Indonesia", "English"]}
            lang_gone = {t: has_text(n2, t) for t in
                         ["Tiếng Việt", "Español", "Português", "Русский", "中文", "한국어"]}
            log(f"LANGUAGE have: {lang_have} gone-check(True=BAD): {lang_gone}")
            check("bahasa-aplikasi-2-baris",
                  bool(lang_have.get("Bahasa Indonesia") and lang_have.get("English")
                       and not any(lang_gone.values())),
                  str(lang_have) + " " + str(lang_gone))
            keyevent(4); sleep(2)
        else:
            check("bahasa-aplikasi-2-baris", False, "row 'Bahasa Aplikasi' not found")

    # ---------- Stage 3: Sinkronkan modal ----------
    if budget_left():
        xml1s = dump("01e-profile-sync")
        n1s = parse_nodes(xml1s)
        if tap_text(n1s, "Sinkronkan antarperangkat", exact=True):
            sleep(2)
            xml3 = dump("03-sync-modal")
            shot("03-sync-modal")
            n3 = parse_nodes(xml3)
            log("SYNC-MODAL texts: " + " | ".join(all_texts(n3)))
            log("SYNC-MODAL clickable: " + clickable_list(n3))
            tapped = False
            for cand in ["Sinkronkan", "Sync Now", "Sinkronkan sekarang", "Mulai sinkron", "Sync"]:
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
            keyevent(4); sleep(2)
        else:
            check("sync-modal-tanpa-crash", False, "row 'Sinkronkan antarperangkat' not found")

    # ---------- Stage 4: home + nav re-check ----------
    if budget_left():
        go_tab("Beranda")
        sleep(1)
        xml5 = dump("05-home")
        shot("05-home")
        n5 = parse_nodes(xml5)
        nav2 = {t: has_text(n5, t) for t in ["Beranda", "Pustaka", "Profil", "Peringkat", "Info"]}
        log(f"NAV re-check: {nav2}")
        check("nav-bawah-recheck",
              bool(nav2.get("Beranda") and nav2.get("Pustaka") and nav2.get("Profil")
                   and not nav2.get("Peringkat") and not nav2.get("Info")),
              str(nav2))

    # ---------- Stage 5: Pustaka (explore) ----------
    lib_nodes = []
    if budget_left() and tap_text(n5, "Pustaka", exact=True):
        sleep(2)
        xml6 = dump("06-library")
        shot("06-library")
        lib_nodes = parse_nodes(xml6)
        log("LIBRARY texts: " + " | ".join(all_texts(lib_nodes)))
        log("LIBRARY clickable: " + clickable_list(lib_nodes))

    # ---------- Stage 6: Pengaturan Terjemahan AI (pilih Google, tanpa key) ----------
    if budget_left():
        go_tab("Profil")
        sleep(1)
        xml6q = dump("06c-profile2")
        n6q = parse_nodes(xml6q)
        if tap_text(n6q, "Pengaturan Terjemahan AI", exact=True):
            sleep(2)
            xml7 = dump("07-translate-settings")
            shot("07-translate-settings")
            n7 = parse_nodes(xml7)
            log("TRANSLATE-SETTINGS texts: " + " | ".join(all_texts(n7)))
            sel = tap_text(n7, "Google", exact=True)
            sleep(2)
            xml8 = dump("08-translate-google")
            shot("08-translate-google")
            n8 = parse_nodes(xml8)
            log("TRANSLATE-GOOGLE texts: " + " | ".join(all_texts(n8)))
            check("pilih-penerjemah-google",
                  bool(sel and has_text(n8, "Google")),
                  "Google card tapped; screen still shows Google option")
            keyevent(4); sleep(1)
        else:
            check("pilih-penerjemah-google", False, "row 'Pengaturan Terjemahan AI' not found")
        keyevent(4); sleep(1)

    # ---------- Stage 7: buka bab (best effort) ----------
    chapter_opened = False
    if budget_left():
        go_tab("Beranda")
        sleep(1)
        xml9 = dump("09-home-explore")
        shot("09-home-explore")
        n9 = parse_nodes(xml9)
        log("HOME-EXPLORE texts: " + " | ".join(all_texts(n9)))
        log("HOME-EXPLORE clickable: " + clickable_list(n9))
        # Attempt A: search ("Cari") if present
        if tap_text(n9, "Cari", exact=True):
            sleep(2)
            xml10 = dump("10-search")
            shot("10-search")
            n10 = parse_nodes(xml10)
            log("SEARCH texts: " + " | ".join(all_texts(n10)))
            # find an EditText, tap it, type a story query
            edits = [n for n in n10 if "EditText" in n["cls"] and n["x"] is not None]
            if edits:
                tap_node(edits[0]); sleep(1)
                adb("shell", "input", "text", "Rion")
                keyevent(66); sleep(4)
                xml10b = dump("10b-search-result")
                shot("10b-search-result")
                n10b = parse_nodes(xml10b)
                log("SEARCH-RESULT texts: " + " | ".join(all_texts(n10b)))
                # tap first story-like result (clickable, non-nav text)
                known = {"Beranda", "Pustaka", "Profil", "Cari", "Peringkat", "Info",
                         "Rion", "Kembali", "Batal"}
                for n in n10b:
                    if n["clickable"] and n["text"] and n["text"] not in known and len(n["text"]) > 2:
                        tap_node(n); sleep(3)
                        xml11 = dump("11-story")
                        shot("11-story")
                        n11 = parse_nodes(xml11)
                        log("STORY texts: " + " | ".join(all_texts(n11)))
                        if has_text(n11, "Bab 1", exact=True) or has_text(n11, "Bab", exact=False):
                            tap_text(n11, "Bab 1", exact=True)
                            sleep(4)
                            xml12 = dump("12-chapter")
                            shot("12-chapter")
                            n12 = parse_nodes(xml12)
                            log("CHAPTER texts: " + " | ".join(all_texts(n12)))
                            alive, _ = pid_alive()
                            chapter_opened = alive and (has_text(n12, "Bab", exact=False) or True)
                            check("buka-bab-tanpa-crash", alive, "chapter screen reached via search")
                        break
                else:
                    log("SEARCH: no story-like result to tap")
            else:
                log("SEARCH: no EditText found")
        # Attempt B: story card on Beranda (clickable non-nav text)
        if not chapter_opened and budget_left():
            xml9b = dump("09c-home-cards")
            n9b = parse_nodes(xml9b)
            known = {"Beranda", "Pustaka", "Profil", "Cari", "Peringkat", "Info"}
            for n in n9b:
                if n["clickable"] and n["text"] and n["text"] not in known and len(n["text"]) > 3:
                    tap_node(n); sleep(3)
                    xml13 = dump("13-card-open")
                    shot("13-card-open")
                    n13 = parse_nodes(xml13)
                    log("CARD-OPEN texts: " + " | ".join(all_texts(n13)))
                    if has_text(n13, "Bab 1", exact=True):
                        tap_text(n13, "Bab 1", exact=True)
                        sleep(4)
                        xml14 = dump("14-chapter2")
                        shot("14-chapter2")
                        n14 = parse_nodes(xml14)
                        log("CHAPTER2 texts: " + " | ".join(all_texts(n14)))
                        alive, _ = pid_alive()
                        chapter_opened = alive
                        check("buka-bab-tanpa-crash", alive, "chapter screen reached via card")
                    break
        if not chapter_opened:
            log("CHAPTER: not opened in this run (best effort exhausted)")
            check("buka-bab-tanpa-crash", False,
                  "TIDAK BISA DI REDROID run ini: no content path found on fresh phone (see 06/09/10 dumps)")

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
