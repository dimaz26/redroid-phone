#!/usr/bin/env python3
"""Scripted UI test for Muse Aufi trim build (id.aufi.bersih) on Redroid. v8 (run 10).

v8 fixes (from run 9 / RUN9-VERDICT.md):
  (1) EPUB CHECK: `opened` = player bar present + long story text
      present + NO Library tab labels ('Stories'/'History') — the
      BOOK TITLE requirement is REMOVED. Run 9 Diagnosis 1: the v7
      check demanded the title 'The Happy Prince' in the dump, but
      the reader shows CHAPTER content, never the book title (run 9
      dump 06b: 'The Selfish Giant' chapter text + player bar +
      'Completed' dialog) — the book WAS open and v7 wrongly failed
      it.
  (2) EPUB RETURN + open_translate_settings(): return from the EPUB
      reader is a loop (max 3x): if the 'Completed' dialog is up,
      tap its OK button first (centre (360,730), safe zone); else
      safe_back(); re-dump + verify on_tab_screen after EACH step;
      continue only on a tab screen. Run 9 Diagnosis 2: the EPUB
      reader has NO header back button and NO Close button — the only
      way out is KEYEVENT 4, TWICE (close dialog + exit reader);
      v7 sent ONE Back, then go_tab TAP-MISSed (no tab bar in the
      reader) and stage 6 never ran. open_translate_settings() is
      hardened the same way: verify on_tab_screen after go_tab — if
      not, Back up to 2x then go_tab again (the stage-7 recovery
      pattern that saved run 9).
  (3) VOICE ORACLE = the Voice button LABEL in the expanded player,
      NOT the picker's RadioButton `selected` attribute. Run 9
      Diagnosis 3: Aria WAS selected (label Device -> Aria +
      MediaCodec audio/mpeg preview decode) while the re-dumped
      picker stayed byte-identical with selected=false. So: tap one
      voice, wait ~5s for the preview, leave the picker, open the
      expanded player, and read the Voice button label. Picker-open
      + voices-listed + no-blocking-CTA checks are kept.
  (4) dismiss_tts_dialog() handles BOTH dialogs: 'No speech voice
      installed' -> Cancel; "Couldn't start the speech voice" ->
      Close (the node with the LARGEST y — dialog Close @ (360,1062),
      NOT the player-bar Close @ (60,128)). Run 9 Diagnosis 4: the
      second dialog appears AFTER Play is tapped; v7 only handled
      the first, so it covered the rewrite and Options steps. Called
      before rewrite, Options, and every reader step.
  (5) AI TRANSLATION PROBE: after tapping 'Expand player', dump
      TWICE (2s apart) before concluding the button is absent — the
      renderer lags one dump behind the tap (run 9 Diagnosis 5: the
      button WAS in the next dump).
  (6) SAVE URL PROBE: the expanded player IS a valid reader state
      (is_reader_open rejects it — no body text, no bottom player
      bar). If expanded, collapse once with Back, then look for
      Options — or record an honest skip. NEVER hardcode expanded
      player button coordinates (they shift between runs: AI
      Translation (78,1098) run 9 vs (139,1098) run 8; Voice
      (360,1098) vs (421,1098)) — find_tap by content-desc.
  (7) TARGET BAHASA INDONESIA is still the main goal — the v7 step
      logic was correct (self-test 30/30) and is NOT changed; only
      the road TO stage 6 is fixed (item 2).
  (8) NEW — WEB PAGE TRANSLATE (fix4 main test, stage 6b): open an
      English community site from the Home grid in the in-app
      browser, find the PageTranslateButton (文A bubble — fix4
      restored it), tap it, pick Bahasa Indonesia in the language
      sheet, and verify the page translates via Google (Indonesian
      text in the dump and/or gtxTranslate lines in logcat). Fresh
      Redroid install = empty PAGE_TRANSLATE_HOSTS store, so NO
      auto-translate is expected on the FIRST visit — the button +
      sheet + translate-after-pick is what is tested. Bonus: revisit
      the same host and check it auto-translates (remembered host).
      If a site 403s / does not load (novelphoenix did in run 4),
      record honestly and try the next English site.

v7 fixes (from run 8 / RUN8-VERDICT.md):
  (1) ENFORCE translate TARGET = Bahasa Indonesia BEFORE Apply (the
      key fix for run 9). Run 8 proved the target defaults to English
      on the en-US Redroid (dump 08e: Button cd 'English' in the
      'Translate to' row, bounds [66,514][654,610], centre (360,562))
      — so translating the English sample chapter was a no-op
      (id_score=0, 0 translate lines in logcat, dumps byte-identical
      md5 b0e43a0e...). After Auto ON + Google selected, v7 taps that
      Button, picks 'Bahasa Indonesia' / 'Indonesian' in the language
      picker that opens, verifies the row value changed English ->
      Indonesian, and ONLY THEN taps Apply; the re-open verification
      now requires target=Indonesian too (target + Auto ON + Google
      selected). If the picker never opens or has no Bahasa Indonesia
      entry, that is an APP finding (recorded with the dump as
      evidence), not a script artefact.
  (2) TRANSLATE 1 CHAPTER via Google (TARGET UTAMA run 9): after (1)
      is saved, open the chapter and watch the text turn Indonesian
      (stopword score >= 4, 2x 15s checks as before). If still
      English, v7 reads the app logcat FIRST (translate/gtx lines +
      error lines) before concluding — run 8 showed 0 translate
      lines means no-op, not a network failure.
  (3) INDONESIAN VOICE PICKER: after (1), open the expanded player
      -> Voice -> the list should hold Indonesian voices (Gadis /
      Ardi / Google Indonesia / Device / TikTok — the picker is
      filtered by language context; run 8 with English context
      listed 6 Edge English voices, no blocking CTA). v7 taps ONE
      voice and proves it is selected (RadioButton selected=true)
      without a paywall. Check redefined: picker open + voices
      listed + no blocking CTA + one voice selected — the Indonesian
      NAME is NOT required when the picker context is still English
      (the context is recorded from the dump). Bonus: if the picker
      header is still English while the target is Indonesian, v7
      tries the picker's own 'Change language' button once.
  (4) Try the 'AI Translation' Button in the expanded player
      @ (139,1098) (run 8 dump 15f: clickable, never tried) — a
      possible per-chapter translate trigger. Tapped AFTER the voice
      picker check is banked, so a navigation surprise cannot
      cascade into the voice result; the outcome (screen / sheet /
      direct translation / nothing) is logged.
  (5) BONUS when navigation allows: open the EPUB "The Happy Prince
      and Other Tales" in the Library (3 chapters); 'Save URL' from
      the reader Options menu. 'Buat Audio' / 'Create Audio' location
      is unknown (no such text in ANY run-8 dump) — logged search
      only, never forced. Anything NOT TESTED is recorded honestly
      with its reason.
  Kept from v3-v6: EN-first + ID fallback labels (user decision
  19:01 — do NOT change the device locale); safe_back();
  scroll_to_text(); tap_node_safe (refuses taps in the nav-bar zone
  y >= 1184, swipes up first); is_reader_open();
  dismiss_tts_dialog(); foreground via ResumedActivity; tap Play
  exact; stage 6 order (Apply FIRST while on the Translate screen,
  Story memory LAST as content); blocking_paywall rule (a 'Premium'
  tag next to a feature label is NOT a paywall — only a blocking
  sheet/dialog CTA counts); persist_how measured values.

v6 fixes (from run 7 / RUN7-VERDICT.md):
  (1) APPLY FIRST, STORY MEMORY LAST (stage 6 reorder). Run 7 biang:
      Story memory was tapped first, then header back left the
      Translate screen BEFORE Apply was looked for — Auto ON + Google
      were discarded on exit (re-open: auto=False, Google
      selected=None). Apply has NEVER been tapped in any run. v6 taps
      Apply NOW, while still on the Translate screen (the Button is
      at [32,1056][688,1160], cd 'Apply', centre (360,1108) — above
      the nav-bar zone; evidence run 7 dump 08), verifies
      persistence, and only THEN Story memory.
  (2) STORY MEMORY REDEFINED AS CONTENT, not a screen: the check is
      now `story-memory-konten-terbuka`, proven by the POSITIVE line
      'No stories yet. Memory is created when you translate a chapter
      with Gemini.' (evidence run 7 dump 08b — present after the tap,
      absent in 08b-scroll before it). Tapping Story memory EXPANDS
      the section inline on the SAME Translate screen (header stays
      'Translate & rewrite') — the v5 check wrongly required 'Auto
      translation' to be ABSENT, an absence caused by the scroll, not
      a screen change. Bonus behaviour: memory is created by
      translating with Gemini, not Google — so story #2 cannot be
      fabricated on a fresh phone without the Gemini-with-key path;
      do not force it.
  (3) REWRITE BANNER RULE: a bare 'Premium' TextView TAG next to a
      feature label ('Smooth rewrite') is NOT a paywall — only a
      blocking sheet/dialog CTA counts (Upgrade/Subscribe/Buy/
      Go Premium). Run 7 false positive: the promo opened the
      settings screen; the only 'Premium' node was the tag at
      [323,532][419,560] (dump 15c-rewrite-open), zero
      Upgrade/Subscribe nodes. blocking_paywall() implements this
      and is used for the rewrite AND voice-picker banner checks.
  (4) persist_how reports MEASURED VALUES (auto=X, Google
      selected=Y), not a static method label; the 'screen closed'
      branch is only used when Apply was REALLY tapped — otherwise
      the record says 'left without Apply'.
  (5) VOICE PICKER: try 'Reading Settings' inside the Options menu
      (Button [40,874][680,978] in run 7 dump 15d-options-menu —
      never tried), then the expanded player ('Expand player' @
      (83,1120) in the player bar). Log every entry found on each
      screen. Note: the Options menu itself has no voice entry
      (full list: close, Auto-advance, Auto-play, View web page,
      Reading Settings, Text Replacement, Save URL, Save offline).
      Redroid has no TTS engine — proof max = picker opens + a voice
      is selectable without a blocking paywall (no audio).

Reads pkg.txt (package written by the verdict step). Writes:
  uitest/<stage>.png, uitest/<stage>.xml, uitest/uitest.log
  uitest-summary.txt (CHECK lines), logcat-full.txt, uitest/logcat-app.txt
Every stage is best-effort: failures are logged, never abort the run.
Time budget: 40 minutes from script start, then go to final logcat.

v5 fixes (from run 6 / RUN6-VERDICT.md):
  (1) NAV-BAR-SAFE TAPS: NEVER tap a node whose centre falls in the
      Redroid system nav-bar zone [0,1184][720,1280] on the 720x1280
      screen. Run 6 biang: the Story memory Button sat at bounds
      [66,1176][654,1280], centre (360,1228) — on top of the system
      Home button — so the tap kicked the app to the launcher.
      tap_node() now REFUSES such taps (logs + returns False);
      tap_node_safe() swipes up until the node's centre rises above
      y=1184, then taps (max 5 swipes, then gives up honestly).
      Bottom-nav tabs are safe (centre y=1121 < 1184 — verified in
      run 6 dump 00-home-after-onboard.xml).
  (2) SCREEN CHECKS VERIFY DUMP CONTENT, never pid-only. Run 6
      correction: check `story-memory-layar-terbuka` passed while
      dump 08b was the launcher — the v4 check only verified pid
      alive. v5 is_story_memory_screen() requires the "Story memory"
      header in the dump AND no launcher markers ("Gallery" /
      "WebView Browser Tester"). Same rule applies to every new
      screen check from now on.
  (3) STAGE 7 MUST VERIFY HOME IS SHOWING after go_tab (is_home_screen
      on a fresh dump). Run 6: go_tab(Home) TAP-MISSed on the
      Translate screen (no bottom nav there) and stage 7 ignored the
      return value, dumping the wrong screen and cascading into 5
      misleading GAGALs. v5: if Home is not showing, back out via the
      header back button (Translate -> Profile, up to 2 backs) then
      go_tab again; if it still fails, record ONE honest GAGAL
      "could not return to Home" and SKIP stage 7b entirely (no
      cascade of "chapter never opened").
  (4) TAP APPLY after choosing Google, then verify the choice
      PERSISTED (run 6: Apply never tapped, persistence unproven).
      After Apply the screen either closes to Profile (then re-open
      the settings and re-verify Auto ON + Google selected) or stays
      (then Apply must be gone and Google still selected=true).
  (5) Verify the translator choice via the RadioButton `selected`
      attribute (parse_nodes now captures `selected`), not just
      "option still on screen". Run 6: Google was already
      selected=true by default when Auto turned ON.
  Kept from v3-v4: EN-first + ID fallback labels (user decision
  19:01 — do NOT change the device locale); safe_back();
  scroll_to_text(); is_reader_open(); dismiss_tts_dialog();
  foreground via ResumedActivity; tap Play exact; turn the Auto
  translation Switch ON first before looking for the Google picker
  (proven run 6: OFF -> ON reveals the picker section).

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
# Redroid screen is 720x1280; the system navigation bar occupies the
# strip y in [1184, 1280] (a [View] node with bounds [0,1184][720,1280]
# in every dump). A tap whose centre falls in that strip hits a SYSTEM
# button (Home in the middle, x~360) instead of the app — run 6 biang.
# tap_node() refuses such taps; tap_node_safe() swipes first.
NAV_BAR_TOP = 1184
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
# v7 (run 8): the 'Translate to' row value is a Button whose
# content-desc IS the current target language ('English' in run 8
# dump 08e, [66,514][654,610]). Language names the pickers can show.
TARGET_LANG_PICK = ["Bahasa Indonesia", "Indonesian"]
LANG_NAMES = ["English", "Bahasa Indonesia", "Indonesian",
              "Bahasa Inggris"]
# Indonesian voice names (the picker is language-filtered; run 8 with
# English context listed only Edge English voices).
ID_VOICE_NAMES = ["Gadis", "Ardi"]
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
        x1 = y1 = x2 = y2 = None
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        nodes.append({"text": t, "cd": cd, "cls": n.get("class") or "",
                      "clickable": n.get("clickable") == "true",
                      "checked": n.get("checked") == "true",
                      "selected": n.get("selected") == "true",
                      "x": cx, "y": cy, "x1": x1, "y1": y1,
                      "x2": x2, "y2": y2})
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

# Blocking-paywall CTA labels (buttons on a sheet/dialog that stop
# the user). A bare 'Premium' tag is deliberately NOT in this list.
PAYWALL_CTA = ["Upgrade", "Subscribe", "Berlangganan", "Beli",
               "Go Premium", "Subscribe now"]

def blocking_paywall(nodes):
    """(is_blocked, cta) — True only when a BLOCKING paywall CTA is on
    screen (a sheet/dialog button: Upgrade / Subscribe / Buy /
    Go Premium).
    v6 (run 7 correction 2): a bare 'Premium' TextView TAG next to a
    feature label ('Smooth rewrite') is NOT a paywall — the promo
    opens the settings screen, not a blocking sheet. Run 7 dump
    15c-rewrite-open.xml has exactly one 'Premium' node (the tag at
    [323,532][419,560]) and zero Upgrade/Subscribe nodes, yet the v5
    rule ('Premium' anywhere = banner) flagged it. Used for the
    rewrite AND voice-picker banner checks."""
    for n in nodes:
        hay = (n["text"] + " " + n["cd"])
        for cta in PAYWALL_CTA:
            if cta.lower() in hay.lower():
                return True, cta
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
    """Tap a node centre. REFUSES (returns False) when the centre
    falls in the system nav-bar zone (y >= NAV_BAR_TOP) — run 6 biang:
    such a tap hits the system Home button and kicks the app to the
    launcher. Callers that must tap a low node use tap_node_safe(),
    which swipes up first. Returns True when the tap was sent."""
    if n["y"] is not None and n["y"] >= NAV_BAR_TOP:
        log(f"REFUSE tap @ ({n['x']},{n['y']}) text={n['text']!r} "
            f"cd={n['cd']!r} — centre in system nav-bar zone "
            f"(y >= {NAV_BAR_TOP}); swipe up first (tap_node_safe)")
        return False
    adb("shell", "input", "tap", n["x"], n["y"])
    log(f"TAP node @ ({n['x']},{n['y']}) text={n['text']!r} cd={n['cd']!r}")
    return True

def tap_point(x, y, label=""):
    """Tap raw coordinates — for targets whose node CENTRE is unsafe
    even though the node itself is fine (v7: the Library EPUB card
    ViewGroup [34,258][686,444] has nested 'Chapters' [350,258] and
    'Delete' [518,258] buttons, so the card centre (360,351) would
    hit 'Chapters'; tap the card's left part instead). Same
    nav-bar-zone refusal as tap_node()."""
    if y is not None and y >= NAV_BAR_TOP:
        log(f"REFUSE tap_point @ ({x},{y}) {label!r} — in nav-bar zone")
        return False
    adb("shell", "input", "tap", x, y)
    log(f"TAP point @ ({x},{y}) {label!r}")
    return True

def tap_any(nodes, candidates, exact=True):
    """Try each candidate in order; return (ok, matched_label).
    A tap REFUSED by tap_node (centre in the nav-bar zone) counts as
    NOT ok — the caller must swipe first (tap_node_safe) instead of
    assuming the tap landed."""
    for c in candidates:
        n = find_tap(nodes, c, exact=exact)
        if n:
            if tap_node(n):
                log(f"TAP matched {c!r}")
                return True, c
            log(f"TAP REFUSED for {c!r} (nav-bar zone) — not counted as ok")
            return False, c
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

def tap_node_safe(n, refind, dump_name, max_swipes=5):
    """Tap a node that may sit in the system nav-bar zone: swipe up
    until its centre rises above NAV_BAR_TOP, then tap. refind(nodes)
    must re-locate the same node after each swipe (e.g. a find_tap
    closure). Returns True only when the tap was actually sent.
    Evidence (run 6 dump 08): Story memory Button bounds
    [66,1176][654,1280], centre (360,1228) — a plain tap hit the
    system Home button and kicked the app to the launcher."""
    cur = n
    for i in range(max_swipes + 1):
        if cur is not None and cur["y"] is not None and cur["y"] < NAV_BAR_TOP:
            return tap_node(cur)
        if i < max_swipes:
            log(f"tap_node_safe: centre y={cur['y'] if cur else None} "
                f"in nav-bar zone — swipe up ({i + 1}/{max_swipes})")
            swipe_up()
            sleep(1)
            xml = dump(dump_name)
            nodes = parse_nodes(xml)
            cur = refind(nodes)
            if cur is None:
                log("tap_node_safe: node vanished after swipe — NOT tapping")
                return False
        else:
            log("tap_node_safe: node never rose above nav-bar zone "
                "after max swipes — NOT tapping")
            return False
    return False

def radio_selected(nodes, name):
    """Selected state of the RadioButton whose content-desc starts
    with `name` (e.g. 'Google' matches cd 'Google, Free').
    Returns True/False, or None if no such RadioButton is on screen.
    Evidence (run 6 dump 08): RadioButton cd 'Google, Free'
    selected=true, cd 'Gemini, Better ...' selected=false."""
    for n in nodes:
        if "RadioButton" in n["cls"] and (n["cd"] or "").startswith(name):
            return n["selected"]
    return None

def find_translate_to_button(nodes):
    """The 'Translate to' row value: a Button whose content-desc IS
    the current target language ('English' in run 8 dump 08e, bounds
    [66,514][654,610], centre (360,562)). Located via the 'Translate
    to' label above it, so it works whatever the current value is.
    Returns the Button node or None. v7 (run 8 Diagnosis 1)."""
    label = None
    for n in nodes:
        if n["text"] in ("Translate to", "Terjemahkan ke"):
            label = n
            break
    if label is not None and label["y"] is not None:
        cands = [n for n in nodes
                 if n["cls"] == "android.widget.Button" and n["clickable"]
                 and n["y"] is not None
                 and label["y"] < n["y"] < label["y"] + 200]
        if cands:
            cands.sort(key=lambda n: n["y"])
            return cands[0]
    # Fallback: a clickable Button whose cd is a known language name.
    for n in nodes:
        if (n["cls"] == "android.widget.Button" and n["clickable"]
                and n["cd"] in LANG_NAMES):
            return n
    return None

def translate_target_value(nodes):
    """Current 'Translate to' value (the Button's content-desc), or
    None when the row is not on screen. v7."""
    b = find_translate_to_button(nodes)
    return b["cd"] if b is not None else None

def voice_radio_buttons(nodes):
    """Voice entries in the voice picker: RadioButtons whose
    content-desc looks like 'Name, Female · US'. Returns a list of
    (name, node). Evidence run 8 dump 15g: 6 such RadioButtons."""
    out = []
    for n in nodes:
        if "RadioButton" in n["cls"] and n["cd"] and "," in n["cd"]:
            out.append((n["cd"].split(",")[0].strip(), n))
    return out

def first_voice_node(nodes):
    """First voice RadioButton node in the picker, or None (refind
    closure for tap_node_safe)."""
    v = voice_radio_buttons(nodes)
    return v[0][1] if v else None

def picker_language(nodes):
    """Language label inside the voice picker (the TextView next to
    the 'Change language' button). Evidence run 8 dump 15g: TextView
    'English' at [540,332][632,368]. Returns the label or '?'."""
    for n in nodes:
        if (n["text"] in LANG_NAMES
                and n["cls"] == "android.widget.TextView"):
            return n["text"]
    return "?"

def logcat_app_lines(keywords, max_lines=20):
    """Logcat lines from OUR pid containing any keyword
    (case-insensitive), truncated. Used to diagnose a translate
    no-op BEFORE concluding (run 8: 0 translate lines = no-op, not a
    network failure). v7."""
    alive, pid = pid_alive()
    if not pid:
        return []
    out = adb("shell", "logcat", "-d", "--pid", pid)
    hits = []
    for line in (out or "").splitlines():
        low = line.lower()
        if any(k.lower() in low for k in keywords):
            hits.append(line.strip()[:300])
    return hits[:max_lines]

def is_launcher_dump(nodes):
    """True when the dump shows the system launcher, not our app.
    Evidence (run 6 dump 08b): launcher icons 'Gallery', 'WebView
    Browser Tester', 'Camera' as app labels."""
    return (has_text(nodes, "WebView Browser Tester")
            or has_text(nodes, "Gallery", exact=True))

def on_tab_screen(nodes):
    """True when the dump shows one of our tab screens (bottom nav
    present). The launcher also has a 'Home' label, so launcher dumps
    are excluded first."""
    if is_launcher_dump(nodes):
        return False
    return any(has_text(nodes, t) for t in
               ["Home", "Library", "Profile", "Beranda", "Pustaka", "Profil"])

def story_memory_content_open(nodes):
    """True only when the dump CONTENT proves the Story memory section
    is expanded inline: the POSITIVE line 'No stories yet...' present
    and no launcher markers.
    v6 (run 7 correction 1): tapping Story memory EXPANDS the section
    inline on the SAME Translate screen (header stays 'Translate &
    rewrite') — it does NOT open a separate screen. The v5 check
    wrongly required 'Auto translation' to be ABSENT; that absence
    was caused by the scroll, not a screen change. A 'new screen'
    discriminator must be POSITIVE content that only exists on the
    target screen — here the 'No stories yet' line itself.
    Evidence (run 7): dump 08b-story-memory.xml contains
    'No stories yet. Memory is created when you translate a chapter
    with Gemini.'; dump 08b-story-memory-scroll.xml (before the tap)
    does not. Note: memory is created by translating with Gemini —
    a 2nd story cannot be fabricated on a fresh phone without the
    Gemini-with-key path, so #2 stays unproven."""
    return (has_text(nodes, "No stories yet", exact=False)
            and not is_launcher_dump(nodes))

def story_count(nodes):
    """Stored-story count string from the dump ('0 stories', '3
    stories', ...) or '?' when not visible. Evidence (run 6 dump
    07): the Story memory button cd ends with ', 0 stories'."""
    joined = " ".join(all_texts(nodes)) + " " + " ".join(
        n["cd"] for n in nodes if n["cd"])
    m = re.search(r"(\d+)\s*stor", joined)
    return f"{m.group(1)} stories" if m else "?"

def tap_header_back(nodes):
    """Go back via the top-left header back Button (its content-desc
    is the screen title, e.g. 'Translate & rewrite' — evidence run 6
    dump 07: Button cd 'Translate & rewrite' bounds [8,60][96,148]).
    Falls back to safe_back() (KEYEVENT 4) when no such button is
    found. Returns True when a back action was sent."""
    for n in nodes:
        if (n["cls"] == "android.widget.Button" and n["clickable"]
                and n["x"] is not None and n["x"] < 120
                and n["y"] is not None and n["y"] < 200):
            if tap_node(n):
                log(f"header back tapped @ ({n['x']},{n['y']}) "
                    f"cd={n['cd']!r}")
                return True
            return False
    log("no header back button found — falling back to safe_back")
    return safe_back()

def open_translate_settings():
    """From anywhere: go to the Profile tab and open AI Translation
    Settings. Returns True when the screen opened (fresh dump taken
    by the caller afterwards).
    v8 (run 9 Diagnosis 2): VERIFY we are on a tab screen after
    go_tab — if not (e.g. still stuck in the EPUB reader), Back up
    to 2x then go_tab again (the stage-7 recovery pattern that saved
    run 9). v7 trusted go_tab blindly and TAP-MISSed the row, so
    stage 6 never ran."""
    nodes = None
    for _attempt in range(3):
        go_tab(NAV_PROFILE)
        sleep(1)
        xml = dump("tmp-open-translate")
        nodes = parse_nodes(xml)
        if on_tab_screen(nodes):
            break
        log("open_translate_settings: not on a tab screen after "
            "go_tab — backing out and retrying")
        tap_header_back(nodes)
        sleep(1)
    if nodes is None or not on_tab_screen(nodes):
        log("open_translate_settings FAILED: never reached a tab screen")
        return False
    ok, _ = tap_any(nodes, ["AI Translation Settings",
                            "Pengaturan Terjemahan AI"], exact=True)
    if not ok:
        nodes2, hit = scroll_to_text(
            ["AI Translation Settings", "Pengaturan Terjemahan AI"],
            max_swipes=5, dump_name="tmp-open-translate")
        if hit:
            ok, _ = tap_any(nodes2, [hit], exact=False)
    if ok:
        sleep(2)
        return True
    log("open_translate_settings FAILED")
    return False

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

def epub_opened(nodes):
    """EPUB book open = player bar + long story text + NO Library
    tab labels ('Stories'/'History'). v8 (run 9 Diagnosis 1): the
    v7 check wrongly demanded the BOOK TITLE ('The Happy Prince') in
    the dump — the reader shows CHAPTER content, never the book
    title (run 9 dump 06b: 'The Selfish Giant' chapter text + player
    bar + 'Completed' dialog). The title requirement is removed."""
    player = all(
        any(n["cd"] == c for n in nodes)
        for c in ["Play", "Chapter list", "Next chapter", "Previous chapter"])
    body = any(len(n["text"]) > 80 for n in nodes)
    tabs = (has_text(nodes, "Stories", exact=True)
            or has_text(nodes, "History", exact=True))
    log(f"epub_opened: player={player} body={body} lib_tabs={tabs}")
    return bool(player and body and not tabs)

def is_expanded_player(nodes):
    """True when the EXPANDED player sheet is showing (Voice / AI
    Translation buttons in the bottom sheet + a chapter title).
    v8 (run 9 Diagnosis 5): the expanded player IS a valid reader
    state — is_reader_open() rejects it (no body text, no bottom
    player bar), so gates that demand the reader must accept it."""
    title = any("Chapter" in t for t in all_texts(nodes))
    sheet = (has_text(nodes, "AI Translation", exact=True)
             or has_text(nodes, "Voice", exact=True))
    return bool(title and sheet)

def voice_button_label(nodes):
    """Label of the Voice button in the expanded player (the TextView
    inside the Button cd 'Voice'). v8 (run 9 Diagnosis 3): tapping a
    voice in the picker does NOT flip the picker's RadioButton
    `selected` attribute (re-dump byte-identical) — the selection IS
    reflected in this label (run 9: 'Device' -> 'Aria' + MediaCodec
    audio/mpeg preview decode). Returns the label or None."""
    btn = None
    for n in nodes:
        if n["cd"] == "Voice" and "Button" in n["cls"]:
            btn = n
            break
    if btn is None or btn["x1"] is None:
        return None
    for n in nodes:
        if (n["cls"] == "android.widget.TextView" and n["text"]
                and n["x"] is not None
                and btn["x1"] <= n["x"] <= btn["x2"]
                and btn["y1"] <= n["y"] <= btn["y2"]):
            return n["text"]
    return None

def read_voice_label_after_pick():
    """After a voice was tapped in the picker and we left the picker:
    get to the EXPANDED player and read the Voice button label.
    Returns the label or None. v8 (run 9 Diagnosis 3+5): the label
    is the true selection oracle; the expanded player may need one
    tap + a double dump (the renderer lags one dump behind)."""
    for _attempt in range(2):
        nodes = parse_nodes(dump("15i-voice-player"))
        lab = voice_button_label(nodes)
        if lab is not None:
            return lab
        exp = find_tap(nodes, "Expand player", exact=True)
        if exp is not None:
            tap_node(exp)
            sleep(2)
            parse_nodes(dump("15i-voice-expanded"))
            sleep(2)
            nodes = parse_nodes(dump("15i-voice-expanded2"))
            return voice_button_label(nodes)
        # Neither expanded nor expandable — back out once (e.g. out
        # of Reading Settings) and retry.
        tap_header_back(nodes)
        sleep(2)
    return voice_button_label(parse_nodes(dump("15i-voice-player")))

def find_close_dialog_button(nodes):
    """The 'Close' button of the "Couldn't start the speech voice"
    dialog: among ALL nodes with text/cd 'Close', the one with the
    LARGEST y. Evidence run 9 dump 15b: dialog Close @ (360,1062)
    vs player-bar Close @ (60,128)."""
    cands = [n for n in nodes
             if (n["text"] == "Close" or n["cd"] == "Close")
             and n["y"] is not None]
    if not cands:
        return None
    cands.sort(key=lambda n: (n["y"], n["clickable"]))
    return cands[-1]

def web_page_loaded(nodes):
    """Heuristic: the in-app browser actually rendered a page — some
    long text, the site domain visible (address bar), or a WebView
    node present. An error page shows only short text; web_page_error
    covers the 403/unreachable case."""
    if any(len(n["text"]) > 60 for n in nodes):
        return True
    joined = " ".join(all_texts(nodes))
    if any(d in joined for d in [".com", ".id", ".mobi", ".net", ".org"]):
        return True
    return any("WebView" in n["cls"] for n in nodes)

def web_page_error(nodes):
    """True when the dump shows a load error (403/404/ERR_/unreachable)."""
    joined = " ".join(all_texts(nodes)).lower()
    return any(s in joined for s in ["403", "404", "err_",
                                      "can't be reached",
                                      "cannot be reached",
                                      "tidak dapat dijangkau",
                                      "tidak dapat memuat",
                                      "connection"])

def find_web_translate_button(nodes):
    """The PageTranslateButton (文A bubble) in the in-app browser.
    v8: fix4 restored it (run 10 main test). Its exact label is NOT
    in any run-9 dump — no browser screen was ever visited — so
    match broadly on text/cd ('文A' / 'translate' / 'terjemah'),
    preferring a clickable Button. Returns the node or None."""
    cands = []
    for n in nodes:
        hay = (n["text"] + " " + n["cd"])
        if ("文A" in hay or "translate" in hay.lower()
                or "terjemah" in hay.lower()) and n["x"] is not None:
            cands.append(n)
    if not cands:
        return None
    cands.sort(key=lambda n: (not n["clickable"],
                              "Button" not in n["cls"]))
    return cands[0]

def dismiss_tts_dialog(nodes):
    """Dismiss EITHER TTS dialog Redroid can show (it has no TTS
    engine — neither is a crash):
      (1) 'No speech voice installed' -> tap Cancel.
      (2) "Couldn't start the speech voice" -> tap Close (the node
          with the LARGEST y — the dialog Close @ (360,1062), NOT
          the player-bar Close @ (60,128)).
    Evidence: dialog (1) run 4 dump 13; dialog (2) run 9 dump 15b
    (appears AFTER Play is tapped). v8 (run 9 Diagnosis 4): v7 only
    handled (1), so (2) covered the screen during the rewrite and
    Options steps. Returns True if a dismiss tap was made."""
    if has_text(nodes, "No speech voice installed"):
        log("TTS dialog present ('No speech voice installed') - tapping Cancel")
        ok, _ = tap_any(nodes, ["Cancel", "Batal"], exact=True)
        if not ok:
            log("TTS dialog Cancel NOT FOUND by text")
        return ok
    if has_text(nodes, "Couldn't start the speech voice"):
        log("TTS dialog present (\"Couldn't start the speech voice\") - "
            "tapping Close (max y)")
        n = find_close_dialog_button(nodes)
        if n is not None:
            return tap_node(n)
        log("TTS dialog Close NOT FOUND")
        return False
    return False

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
    log(f"uitest v8 start pkg={PKG}")
    # v7: translate target, set in stage 6 (None = stage 6 never ran).
    translate_target = None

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
        # v7 (run 8): the Library holds a sample EPUB "The Happy
        # Prince and Other Tales" (3 chapters). Tap the CARD body —
        # the nested 'Chapters' [350,258][518,444] and 'Delete'
        # [518,258][686,444] buttons occupy x>=350 of the card, so
        # the card centre (360,351) would hit 'Chapters'; tap the
        # card's left part (x1+90) instead. Bounded: return to a tab
        # screen afterwards so stage 6 navigation is not derailed.
        epub = find_tap(lib_nodes, "The Happy Prince and Other Tales",
                        exact=False)
        if epub is not None and epub["x1"] is not None:
            tap_point(epub["x1"] + 90, epub["y"], "EPUB card left")
            sleep(3)
            xml6b = dump("06b-epub")
            shot("06b-epub")
            n6b = parse_nodes(xml6b)
            log("EPUB texts: " + " | ".join(all_texts(n6b)[:160]))
            # 'Buat Audio' / 'Create Audio' location is unknown (no
            # such text in ANY run-8 dump) — logged search only.
            for cand in ["Buat Audio", "Create Audio", "Create audio"]:
                if has_text(n6b, cand, exact=False):
                    log(f"Buat Audio FOUND on EPUB screen: {cand!r}")
            # v8 (run 9 Diagnosis 1): the book TITLE never appears on
            # the chapter-content screen — v7 demanded it and wrongly
            # failed an OPEN book (run 9 dump 06b: 'The Selfish
            # Giant' text + player bar + 'Completed' dialog).
            opened = epub_opened(n6b)
            alive6, _ = pid_alive()
            check("epub-happy-prince", bool(opened and alive6),
                  "book opened (reader: player bar + story text)" if opened else
                  "tap did not open the book; dump still shows Library")
            # v8 (run 9 Diagnosis 2): the EPUB reader has NO header
            # back button and NO Close button — the only way out is
            # KEYEVENT 4, TWICE when the 'Completed' dialog is up
            # (once closes the dialog, once exits the reader). v7
            # sent a single Back and then go_tab TAP-MISSed (no tab
            # bar in the reader) — the cascade killed stage 6.
            # Loop: tap the dialog's OK first if it is showing,
            # else safe_back(); verify on_tab_screen after each step.
            n6r = parse_nodes(dump("06c-epub-back"))
            for _rb in range(3):
                if on_tab_screen(n6r):
                    break
                if has_text(n6r, "Completed"):
                    okb = find_tap(n6r, "OK", exact=True)
                    if okb is not None and tap_node(okb):
                        log("EPUB return: tapped OK on 'Completed' dialog")
                    else:
                        safe_back()
                else:
                    safe_back()
                sleep(2)
                n6r = parse_nodes(dump("06c-epub-back"))
            log(f"EPUB return: on_tab_screen={on_tab_screen(n6r)} "
                f"home={is_home_screen(n6r)}")
        else:
            check("epub-happy-prince", False,
                  "EPUB entry not found in Library")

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
            # v5 (run 6 lesson): verify the choice via the RadioButton
            # `selected` attribute — NOT just "option still on screen".
            # Run 6 proved Google is already selected=true by default
            # when Auto turns ON (the tap itself is a no-op), so the
            # attribute is the real evidence. The tap itself goes
            # through tap_node_safe (the option could sit low on the
            # screen after scrolling).
            sel = False
            hit = None
            google_selected = None
            if pick_hit:
                gn = find_tap(n7s, pick_hit, exact=False)
                if gn is not None:
                    sel = tap_node_safe(
                        gn,
                        lambda ns: find_tap(ns, pick_hit, exact=False),
                        "08-translate-google-scroll")
                    hit = pick_hit if sel else None
            sleep(2)
            xml8 = dump("08-translate-google")
            shot("08-translate-google")
            n8 = parse_nodes(xml8)
            log("TRANSLATE-GOOGLE texts: " + " | ".join(all_texts(n8)))
            google_selected = radio_selected(n8, "Google")
            gemini_selected = radio_selected(n8, "Gemini")
            log(f"RadioButton selected: Google={google_selected} "
                f"Gemini={gemini_selected}")
            alive, _ = pid_alive()
            # v7 (run 8 Diagnosis 1): ENFORCE the translate TARGET =
            # Bahasa Indonesia BEFORE Apply. Run 8 proved the target
            # defaults to English on the en-US Redroid (dump 08e:
            # Button cd 'English' @ (360,562)), so translating the
            # English sample chapter was a no-op (id_score=0, 0
            # translate lines in logcat, dumps byte-identical). Tap
            # the 'Translate to' Button -> pick Bahasa Indonesia /
            # Indonesian in the picker that opens -> verify the row
            # value changed -> only THEN Apply. If the picker never
            # opens or has no Bahasa Indonesia entry, that is an APP
            # finding (recorded with the dump as evidence), not a
            # script artefact — and the run continues with the target
            # still English (the translate check will then honestly
            # be a no-op).
            target_before = translate_target_value(n8)
            target_after = target_before
            target_note = ""
            target_ok = False
            tb = find_translate_to_button(n8)
            if tb is None:
                # The row may be scrolled off-screen after the picker
                # scroll — swipe back to the top and retry once.
                swipe_down()
                sleep(1)
                xml8t = dump("08t-top")
                n8t = parse_nodes(xml8t)
                tb = find_translate_to_button(n8t)
                if tb is not None:
                    n8 = n8t
            if tb is not None:
                log(f"Translate to button: cd={tb['cd']!r} "
                    f"@ ({tb['x']},{tb['y']})")
                if tap_node(tb):
                    sleep(2)
                    xml8p = dump("08t-lang-picker")
                    shot("08t-lang-picker")
                    n8p = parse_nodes(xml8p)
                    log("LANG-PICKER texts: "
                        + " | ".join(all_texts(n8p)[:120]))
                    n8p2, lang_hit = scroll_to_text(
                        TARGET_LANG_PICK, max_swipes=6,
                        dump_name="08t-lang-picker-scroll", substr=False)
                    if lang_hit:
                        ln = find_tap(n8p2, lang_hit, exact=False)
                        if ln is not None:
                            picked = tap_node_safe(
                                ln,
                                lambda ns: find_tap(ns, lang_hit,
                                                    exact=False),
                                "08t-lang-picker-scroll")
                            sleep(2)
                            xml8q = dump("08t-after-target")
                            shot("08t-after-target")
                            n8q = parse_nodes(xml8q)
                            # The pick may have opened a full-screen
                            # list — if we are no longer on the
                            # Translate screen, back out once.
                            if not (has_text(n8q, "Auto translation",
                                            exact=False)
                                    or has_text(n8q, "Translate to",
                                                exact=False)):
                                tap_header_back(n8q)
                                sleep(2)
                                xml8q = dump("08t-after-target2")
                                n8q = parse_nodes(xml8q)
                            target_after = translate_target_value(n8q)
                            if target_after is None:
                                swipe_down()
                                sleep(1)
                                xml8q = dump("08t-after-target3")
                                n8q = parse_nodes(xml8q)
                                target_after = translate_target_value(n8q)
                            log(f"target after pick: {target_after!r} "
                                f"(was {target_before!r})")
                            target_ok = target_after in (
                                "Bahasa Indonesia", "Indonesian")
                            target_note = (f"picked {lang_hit!r} -> "
                                           f"target={target_after!r}")
                            n8 = n8q
                        else:
                            target_note = (f"language row {lang_hit!r} "
                                           "found but tap node missing")
                    else:
                        target_note = ("language picker opened but no "
                                       "'Bahasa Indonesia'/'Indonesian' "
                                       "entry after scrolling — APP "
                                       "FINDING; see 08t-lang-picker dumps")
                        log(target_note)
                else:
                    target_note = ("Translate to button tap REFUSED "
                                   "(nav-bar zone)")
            else:
                target_note = ("'Translate to' button NOT FOUND on "
                               "Translate screen — APP FINDING; see dump 08")
                log(target_note)
            translate_target = target_after
            check("target-bahasa-indonesia", bool(target_ok),
                  f"before={target_before!r} after={target_after!r} "
                  f"({target_note})")
            # v6 (run 7 lesson): APPLY FIRST, STORY MEMORY LAST.
            # Run 7 biang: Story memory was tapped first, then header
            # back left the Translate screen BEFORE Apply was looked
            # for — Auto ON + Google were discarded on exit (re-open:
            # auto=False, Google selected=None). Apply has NEVER been
            # tapped in any run. Tap it NOW, while still on the
            # Translate screen (the Button is at [32,1056][688,1160],
            # cd 'Apply', centre (360,1108) — above the nav-bar zone;
            # evidence run 7 dump 08), verify persistence, and only
            # THEN Story memory.
            apply_tapped = False
            persisted = False
            persist_how = ""
            cur_nodes = n8  # Translate screen nodes after the Google tap
            if budget_left():
                xml8p = dump("08c-before-apply")
                n8p = parse_nodes(xml8p)
                ap = find_tap(n8p, "Apply", exact=True)
                if ap is None:
                    ap = find_tap(n8p, "Terapkan", exact=True)
                if ap is not None:
                    if tap_node(ap):
                        apply_tapped = True
                        log("TAP Apply on Translate screen")
                    else:
                        log("Apply tap REFUSED (nav-bar zone) — see tap_node log")
                else:
                    log("Apply button NOT FOUND (maybe already saved?)")
                sleep(2)
                xml8d = dump("08d-after-apply")
                shot("08d-after-apply")
                n8d = parse_nodes(xml8d)
                log("AFTER-APPLY texts: " + " | ".join(all_texts(n8d)[:160]))
                # v6: the "screen closed" branch is only used when
                # Apply was REALLY tapped. If we left the screen
                # without Apply, record "left without Apply" — never
                # attribute a Back-exit to Apply (run 7
                # mis-attribution). persist_how reports MEASURED
                # VALUES (auto=X, Google selected=Y), not a static
                # method label (run 7: the label said "auto ON +
                # Google selected" while the values were False/None).
                if on_tab_screen(n8d) and apply_tapped:
                    # Screen closed to a tab screen — re-open the
                    # settings and re-verify the saved state.
                    if open_translate_settings():
                        xml8e = dump("08e-reopen-translate")
                        shot("08e-reopen-translate")
                        n8e = parse_nodes(xml8e)
                        auto2 = switch_checked(n8e, "Auto translation")
                        goog2 = radio_selected(n8e, "Google")
                        # v7: the re-open must ALSO show the target
                        # still Indonesian (persisted via Apply).
                        target2 = translate_target_value(n8e)
                        log(f"re-opened settings: auto={auto2} "
                            f"Google selected={goog2} target={target2!r}")
                        persisted = bool(auto2 and goog2 and target2 in (
                            "Bahasa Indonesia", "Indonesian"))
                        persist_how = (f"screen closed by Apply + "
                                       f"re-opened: auto={auto2} "
                                       f"Google selected={goog2} "
                                       f"target={target2!r}")
                        translate_target = target2
                        cur_nodes = n8e
                    else:
                        persist_how = ("screen closed by Apply but "
                                       "settings could not be re-opened")
                        # cur_nodes is stale (pre-Apply Translate dump)
                        # — force the Story memory step to re-open.
                        cur_nodes = []
                elif on_tab_screen(n8d):
                    auto_l = switch_checked(n8d, "Auto translation")
                    goog_l = radio_selected(n8d, "Google")
                    persist_how = (f"left without Apply (screen on tab "
                                   f"screen): auto={auto_l} "
                                   f"Google selected={goog_l} "
                                   f"target={target_after!r}")
                    persisted = False
                    # Not on the Translate screen anymore and Apply was
                    # never tapped — do not trust the stale n8 dump.
                    cur_nodes = []
                else:
                    apply_gone = not has_text(n8d, "Apply", exact=True)
                    goog3 = radio_selected(n8d, "Google")
                    # v7: target must still be Indonesian here too.
                    target3 = translate_target_value(n8d)
                    persisted = bool(apply_tapped and apply_gone and goog3
                                     and target3 in ("Bahasa Indonesia",
                                                     "Indonesian"))
                    persist_how = (f"still on Translate screen: "
                                   f"Apply tapped={apply_tapped} "
                                   f"Apply gone={apply_gone} "
                                   f"Google selected={goog3} "
                                   f"target={target3!r}")
                    translate_target = target3
                    cur_nodes = n8d
                log(f"persist check: persisted={persisted} ({persist_how})")
            check("pilih-penerjemah-google",
                  bool(auto_on and google_selected and apply_tapped
                       and persisted and alive),
                  f"auto_on={auto_on} Google selected={google_selected} "
                  f"Apply tapped={apply_tapped} persisted={persisted} "
                  f"target={translate_target!r} ({persist_how})")
            # v6: STORY MEMORY LAST (it lives on this screen), with a
            # nav-bar-safe tap — run 6 biang: after Auto ON the content
            # grows and the button drops to bounds [66,1176][654,1280],
            # centre (360,1228) inside the system nav-bar zone, so a
            # plain tap hit the system Home button and kicked the app
            # to the launcher. tap_node_safe swipes up until the
            # button's centre is above y=1184, then taps.
            # The check is CONTENT-based (v6 redefinition): the section
            # EXPANDS inline on the same Translate screen — proof is
            # the positive line "No stories yet..." (see
            # story_memory_content_open), NOT the absence of
            # Translate-screen text (that absence was caused by the
            # scroll — run 7 correction 1). A 2nd story cannot be
            # fabricated on a fresh phone (memory is created by
            # translating with Gemini), so this proves the content
            # opens and logs the stored count (0 stories), nothing more.
            if budget_left():
                if not (has_text(cur_nodes, "Story memory", exact=False)
                        or has_text(cur_nodes, "Auto translation",
                                    exact=False)):
                    # Not on the Translate screen anymore — re-open it.
                    if open_translate_settings():
                        xml8s = dump("08s-reopen-story")
                        cur_nodes = parse_nodes(xml8s)
                    else:
                        cur_nodes = []
                sm = find_tap(cur_nodes, "Story memory", exact=False)
                if sm is not None:
                    tapped_sm = tap_node_safe(
                        sm,
                        lambda ns: find_tap(ns, "Story memory", exact=False),
                        "08b-story-memory-scroll")
                    sleep(2)
                    xml8b = dump("08b-story-memory")
                    shot("08b-story-memory")
                    n8b2 = parse_nodes(xml8b)
                    log("STORY-MEMORY texts: " + " | ".join(all_texts(n8b2)))
                    sm_open = story_memory_content_open(n8b2)
                    count = story_count(n8b2)
                    alive2, _ = pid_alive()
                    check("story-memory-konten-terbuka",
                          bool(tapped_sm and sm_open and alive2),
                          f"inline content open={sm_open}; stored={count}; "
                          f"note: memory is created by translating with "
                          f"Gemini, so #2 cannot be fabricated here")
                else:
                    check("story-memory-konten-terbuka", False,
                          "Story memory button not found on Translate screen")
            # Leave stage 6 on a tab screen if we are still on the
            # Translate screen — but NEVER Back blindly: dump first;
            # only go back when the Translate screen is actually
            # showing (v4's unconditional double safe_back could Back
            # out of Profile and exit the app).
            if budget_left():
                xml6z = dump("08f-stage6-exit")
                n6z = parse_nodes(xml6z)
                if (has_text(n6z, "Auto translation", exact=False)
                        and not on_tab_screen(n6z)):
                    tap_header_back(n6z)  # Translate -> Profile
                    sleep(1)
        else:
            check("pilih-penerjemah-google", False,
                  "row 'AI Translation Settings' not found")
            check("story-memory-konten-terbuka", False,
                  "Translate settings never opened")

    # ---------- Stage 6b: terjemah halaman web (UJIAN UTAMA fix4) ----------
    # fix4 restored PageTranslateButton 50398 + PageTranslateLangSheet
    # 50415 (trim B2 had nulled both heads). The in-app browser
    # (GlobalBrowser) owns a page-translate controller; the 文A bubble
    # is the ONLY entry to web-page translation, and remembered hosts
    # (PAGE_TRANSLATE_HOSTS) auto-translate on revisit — but a fresh
    # Redroid install has an EMPTY host store, so NO auto-translate is
    # expected on the FIRST visit. What is tested here: the button
    # APPEARS on an English site, tapping it opens the language
    # sheet, picking Bahasa Indonesia translates the page via Google
    # (gtxTranslate in logcat and/or Indonesian text in the dump).
    # Entry: the "Populer di Komunitas" site grid on Home (below the
    # fold — scroll first). English sites first, so translating to
    # Indonesian is observable; Indonesian sites would be a no-op.
    # If a site 403s / does not load on Redroid (novelphoenix did in
    # run 4), that is recorded honestly and the next site is tried.
    if budget_left():
        web_site = None
        web_button = False
        web_sheet = False
        web_translated = False
        web_score = 0
        web_gtx = 0
        web_tried = []
        web_detail = ""
        # Get to Home first (stage 6 may have left us on the
        # Translate/Profile screen).
        go_tab(NAV_HOME)
        sleep(1)
        nw0 = parse_nodes(dump("10-web-home"))
        for _att in range(2):
            if is_home_screen(nw0):
                break
            tap_header_back(nw0)
            sleep(1)
            go_tab(NAV_HOME)
            sleep(1)
            nw0 = parse_nodes(dump("10-web-home"))
        if not is_home_screen(nw0):
            web_detail = "could not return to Home for the web test"
            log("WEB: " + web_detail)
            check("web-translate-halaman", False, web_detail)
        else:
            site_cands = ["webnovel.com", "dreame.com", "goodnovel.com",
                          "wattpad.com"]
            nwb = []
            for site in site_cands[:3]:
                sn2, hit2 = scroll_to_text(
                    [site], max_swipes=6, dump_name="10-web-site-scroll",
                    substr=False)
                if not hit2:
                    web_tried.append(f"{site}: not in grid")
                    continue
                sn = find_tap(sn2, site, exact=False)
                if sn is None:
                    web_tried.append(f"{site}: node not found")
                    continue
                if not tap_node_safe(
                        sn, lambda ns: find_tap(ns, site, exact=False),
                        "10-web-site-scroll"):
                    web_tried.append(f"{site}: tap refused")
                    continue
                sleep(8)
                xmlwb = dump("10-web-browser")
                shot("10-web-browser")
                nwb = parse_nodes(xmlwb)
                log("WEB-BROWSER texts: "
                    + " | ".join(all_texts(nwb)[:120]))
                log("WEB-BROWSER clickable: " + clickable_list(nwb))
                if web_page_error(nwb) or not web_page_loaded(nwb):
                    sleep(5)
                    nwb = parse_nodes(dump("10-web-browser2"))
                    log("WEB-BROWSER retry texts: "
                        + " | ".join(all_texts(nwb)[:80]))
                if web_page_error(nwb):
                    web_tried.append(f"{site}: error page")
                    tap_header_back(nwb)
                    sleep(2)
                    go_tab(NAV_HOME)
                    sleep(1)
                    continue
                if not web_page_loaded(nwb):
                    web_tried.append(f"{site}: page did not load")
                    tap_header_back(nwb)
                    sleep(2)
                    go_tab(NAV_HOME)
                    sleep(1)
                    continue
                web_site = site
                break
            if web_site is None:
                web_detail = "no English site loaded: " + "; ".join(web_tried)
                log("WEB: " + web_detail)
                check("web-translate-halaman", False, web_detail)
            else:
                # The translate button (PageTranslateButton 50398,
                # the 文A bubble) — fix4 restored it; its exact label
                # is NOT in any run-9 dump (no browser screen was
                # ever visited), so match broadly and log the full
                # clickable list as evidence (already logged above).
                btn = find_web_translate_button(nwb)
                if btn is None:
                    sleep(5)
                    nwb = parse_nodes(dump("10-web-browser3"))
                    btn = find_web_translate_button(nwb)
                    log("WEB: button retry after 5s: "
                        + ("found" if btn else "still not found"))
                web_button = btn is not None
                log(f"WEB: translate button found={web_button} "
                    f"node={btn}")
                if btn is not None:
                    before_texts = set(t for t in all_texts(nwb)
                                       if len(t) > 60)
                    if tap_node_safe(
                            btn, lambda ns: find_web_translate_button(ns),
                            "10-web-button-scroll"):
                        sleep(3)
                        xmlws = dump("10b-web-sheet")
                        shot("10b-web-sheet")
                        nws = parse_nodes(xmlws)
                        log("WEB-SHEET texts: "
                            + " | ".join(all_texts(nws)[:160]))
                        log("WEB-SHEET clickable: " + clickable_list(nws))
                        # The sheet lists languages — pick Bahasa
                        # Indonesia. If it instead shows the saved
                        # target already selected with an
                        # Apply/Terapkan button, tap that.
                        sheet_open = (any(has_text(nws, ln, exact=False)
                                          for ln in LANG_NAMES)
                                      or has_text(nws, "Show original",
                                                  exact=False))
                        picked = None
                        if sheet_open:
                            web_sheet = True
                            for cand in ["Bahasa Indonesia", "Indonesian"]:
                                ln = find_tap(nws, cand, exact=False)
                                if ln is not None:
                                    if tap_node_safe(
                                            ln,
                                            lambda ns: find_tap(ns, cand,
                                                                exact=False),
                                            "10b-web-sheet-scroll"):
                                        picked = cand
                                    break
                            if picked is None:
                                ap = find_tap(nws, "Apply", exact=True)
                                if ap is None:
                                    ap = find_tap(nws, "Terapkan",
                                                  exact=True)
                                if ap is not None and tap_node(ap):
                                    picked = "Apply (target already set)"
                        log(f"WEB: sheet open={sheet_open} "
                            f"picked={picked!r}")
                        if picked is not None:
                            sleep(10)
                            xmlwt = dump("10c-web-translated")
                            shot("10c-web-translated")
                            nwt = parse_nodes(xmlwt)
                            log("WEB-TRANSLATED texts: "
                                + " | ".join(all_texts(nwt)[:160]))
                            web_score, _snip = indonesian_body_score(nwt)
                            gtx = logcat_app_lines(
                                ["gtx", "translat", "googletranslate"])
                            web_gtx = len(gtx)
                            for ln in gtx[:5]:
                                log("  logcat-gtx: " + ln)
                            after_texts = set(t for t in all_texts(nwt)
                                              if len(t) > 60)
                            text_changed = before_texts != after_texts
                            log(f"WEB: id_score={web_score} gtx={web_gtx} "
                                f"text_changed={text_changed}")
                            web_translated = bool(
                                web_score >= 4 or web_gtx > 0
                                or text_changed)
                        else:
                            web_detail = ("sheet opened but no 'Bahasa "
                                          "Indonesia' entry / Apply "
                                          "button — APP FINDING")
                            log("WEB: " + web_detail)
                    else:
                        web_detail = "translate button tap refused"
                        log("WEB: " + web_detail)
                # Bonus (best effort): revisit the same host — the
                # host should now be remembered (rememberPageTranslate
                # Host) and auto-translate on the second visit. This
                # is the user's original scenario ("buka website
                # langsung terjemah" in the original app).
                web_revisit = None
                if web_translated and budget_left():
                    tap_header_back(parse_nodes(dump("10d-web-back")))
                    sleep(2)
                    go_tab(NAV_HOME)
                    sleep(1)
                    sn3, hit3 = scroll_to_text(
                        [web_site], max_swipes=6,
                        dump_name="10-web-revisit-scroll", substr=False)
                    if hit3:
                        sn = find_tap(sn3, web_site, exact=False)
                        if sn is not None and tap_node_safe(
                                sn,
                                lambda ns: find_tap(ns, web_site,
                                                    exact=False),
                                "10-web-revisit-scroll"):
                            sleep(10)
                            nwr = parse_nodes(dump("10e-web-revisit"))
                            sc_r, _ = indonesian_body_score(nwr)
                            web_revisit = bool(sc_r >= 4)
                            log(f"WEB revisit {web_site}: "
                                f"id_score={sc_r} auto={web_revisit}")
                            tap_header_back(nwr)
                            sleep(2)
                check("web-translate-halaman",
                      bool(web_button and web_sheet and web_translated),
                      f"site={web_site} button={web_button} "
                      f"sheet={web_sheet} translated={web_translated} "
                      f"id_score={web_score} gtx={web_gtx} "
                      f"revisit_auto={web_revisit} tried={web_tried} "
                      f"{web_detail}")
                # Return to a tab screen so stage 7 navigation is clean.
                nwb2 = parse_nodes(dump("10d-web-back"))
                for _rb in range(3):
                    if on_tab_screen(nwb2):
                        break
                    tap_header_back(nwb2)
                    sleep(2)
                    nwb2 = parse_nodes(dump("10d-web-back"))
                log(f"WEB return: on_tab_screen={on_tab_screen(nwb2)}")

    # ---------- Stage 7: buka bab via kartu contoh di Beranda ----------
    chapter_opened = False
    home_unreachable = False
    if budget_left():
        # v5 (run 6 lesson): VERIFY Home is really showing after
        # go_tab — run 6 ignored go_tab's TAP MISS on the Translate
        # screen (no bottom nav there) and dumped the wrong screen,
        # cascading into 5 misleading GAGALs. If Home is not showing,
        # back out via the header back button (Translate -> Profile)
        # and try go_tab again (up to 2 backs); if it still fails,
        # record ONE honest GAGAL and SKIP stage 7b entirely.
        go_tab(NAV_HOME)
        sleep(1)
        xml9 = dump("09-home-explore")
        shot("09-home-explore")
        n9 = parse_nodes(xml9)
        for _attempt in range(2):
            if is_home_screen(n9):
                break
            log("stage 7: Home NOT shown after go_tab — backing out "
                "via header back, then go_tab again")
            tap_header_back(n9)
            sleep(1)
            go_tab(NAV_HOME)
            sleep(1)
            xml9 = dump("09-home-explore")
            shot("09-home-explore")
            n9 = parse_nodes(xml9)
        if not is_home_screen(n9):
            check("kembali-ke-beranda", False,
                  "could not return to Home after go_tab + header back "
                  "(x2) + go_tab; stage 7b skipped")
            home_unreachable = True
            log("HOME-EXPLORE texts: " + " | ".join(all_texts(n9)))
        else:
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
        # v7: if still English, read the app logcat FIRST (run 8: 0
        # translate lines = no-op, not a network failure) before
        # concluding.
        logcat_note = ""
        if not translated:
            tl = logcat_app_lines(["translat", "gtx", "googletranslate"])
            el = logcat_app_lines(["FATAL", "Exception", "error"])
            log(f"translate not observed: logcat translate lines="
                f"{len(tl)} error lines={len(el)}")
            for ln in tl[:5]:
                log("  logcat-translate: " + ln)
            for ln in el[:5]:
                log("  logcat-error: " + ln)
            logcat_note = (f" logcat translate={len(tl)} "
                           f"error={len(el)}")
        check("bab-terjemah-google", bool(translated and alive),
              f"target={translate_target!r} id_score={score} "
              f"snippet={snippet[:120]!r}{logcat_note}")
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
        # the app stays alive with no blocking paywall (premium is
        # patched open, so the rewrite flow should not paywall).
        # v6 (run 7 correction 2): the banner rule counts ONLY a
        # blocking CTA (blocking_paywall) — a bare 'Premium' tag next
        # to the 'Smooth rewrite' label is NOT a paywall.
        ensure_foreground()
        xmlr = dump("15c-rewrite-check")
        nr = parse_nodes(xmlr)
        # v8 (run 9 Diagnosis 4): the "Couldn't start the speech
        # voice" dialog appears AFTER Play and covers the reader —
        # dismiss it here too, not just after Play.
        if dismiss_tts_dialog(nr):
            sleep(2)
            xmlr = dump("15c-rewrite-check2")
            nr = parse_nodes(xmlr)
        promo = find_tap(nr, "Smooth rewrite", exact=False)
        if promo is not None:
            tap_node(promo)
            sleep(3)
            xmlr2 = dump("15c-rewrite-open")
            shot("15c-rewrite-open")
            nr2 = parse_nodes(xmlr2)
            log("REWRITE-OPEN texts: " + " | ".join(all_texts(nr2)[:160]))
            banner, banner_cta = blocking_paywall(nr2)
            alive, _ = pid_alive()
            check("rewrite-promo-tanpa-paywall", bool(alive and not banner),
                  f"banner={banner} cta={banner_cta}; app alive={alive}")
            safe_back()
            sleep(1)
        else:
            check("rewrite-promo-tanpa-paywall", False,
                  "Smooth rewrite promo button not found in reader")
        # (d) VOICE PICKER: v6 (run 7) — the Options menu has NO voice
        # entry (full list logged in run 7 dump 15d-options-menu:
        # close, Auto-advance, Auto-play, View web page, Reading
        # Settings, Text Replacement, Save URL, Save offline). Try
        # (1) 'Reading Settings' inside the Options menu (Button
        # [40,874][680,978] in run 7 dump 15d — never tried), then
        # (2) the expanded player ('Expand player' @ (83,1120) in the
        # player bar). Log every entry found on each screen (evidence
        # for next runs). Redroid has no TTS engine, so proof = picker
        # opens + a voice is selectable without a blocking paywall
        # (no audio). The check is recorded ONCE at the end, from
        # whichever path opened the picker.
        ensure_foreground()
        xmlo = dump("15d-options-check")
        no = parse_nodes(xmlo)
        dismiss_tts_dialog(no)
        opt = find_tap(no, "Options", exact=True)
        picker_nodes = None
        picker_how = ""
        voice_detail = ""
        if opt is not None:
            tap_node(opt)
            sleep(2)
            xmlm = dump("15d-options-menu")
            shot("15d-options-menu")
            nm = parse_nodes(xmlm)
            log("OPTIONS-MENU texts: " + " | ".join(all_texts(nm)))
            log("OPTIONS-MENU clickable: " + clickable_list(nm))
            # (1) Reading Settings inside the Options menu.
            rs = find_tap(nm, "Reading Settings", exact=False)
            if rs is None:
                rs = find_tap(nm, "Pengaturan Membaca", exact=False)
            if rs is not None:
                tap_node(rs)
                sleep(2)
                xmlrs = dump("15e-reading-settings")
                shot("15e-reading-settings")
                nrs = parse_nodes(xmlrs)
                log("READING-SETTINGS texts: "
                    + " | ".join(all_texts(nrs)))
                log("READING-SETTINGS clickable: "
                    + clickable_list(nrs))
                dismiss_tts_dialog(nrs)
                for cand in ["Voice", "Suara", "Gadis", "Ardi", "Google",
                             "Device", "TikTok"]:
                    n_voice = find_tap(nrs, cand, exact=False)
                    if n_voice is not None:
                        tap_node(n_voice)
                        picker_how = (f"via Reading Settings / {cand!r}")
                        log(f"voice entry tapped {picker_how}")
                        break
                if picker_how:
                    sleep(2)
                    xmlv = dump("15e-voice-picker")
                    shot("15e-voice-picker")
                    picker_nodes = parse_nodes(xmlv)
                    log("VOICE-PICKER texts: "
                        + " | ".join(all_texts(picker_nodes)[:160]))
                else:
                    voice_detail = ("no voice entry in Reading Settings; "
                                    "clickable: " + clickable_list(nrs))
                    # Back to the reader for attempt (2) below.
                    tap_header_back(nrs)
                    sleep(2)
            else:
                voice_detail = "no 'Reading Settings' entry in Options menu"
                # Close the Options sheet, then try the player.
                safe_back()
                sleep(1)
            # (2) Expanded player — only if (1) did not open a picker.
            if picker_nodes is None and budget_left():
                ensure_foreground()
                xmlp2 = dump("15f-player-check")
                np2 = parse_nodes(xmlp2)
                dismiss_tts_dialog(np2)
                if not is_reader_open(np2):
                    voice_detail += ("; reader not showing after "
                                     "back-out (cannot try expanded player)")
                else:
                    exp = find_tap(np2, "Expand player", exact=True)
                    if exp is not None:
                        tap_node(exp)
                        sleep(2)
                        # v8: renderer lags one dump behind the tap
                        # (run 9 Diagnosis 5) — dump twice.
                        parse_nodes(dump("15f-player-expanded"))
                        sleep(2)
                        xmle = dump("15f-player-expanded2")
                        shot("15f-player-expanded")
                        ne = parse_nodes(xmle)
                        log("EXPANDED-PLAYER texts: "
                            + " | ".join(all_texts(ne)[:160]))
                        log("EXPANDED-PLAYER clickable: "
                            + clickable_list(ne))
                        dismiss_tts_dialog(ne)
                        for cand in ["Voice", "Suara", "Gadis", "Ardi",
                                     "Google", "Device", "TikTok"]:
                            n_voice = find_tap(ne, cand, exact=False)
                            if n_voice is not None:
                                tap_node(n_voice)
                                picker_how = (f"via expanded player / "
                                              f"{cand!r}")
                                log(f"voice entry tapped {picker_how}")
                                break
                        if picker_how:
                            sleep(2)
                            xmlv2 = dump("15g-voice-picker")
                            shot("15g-voice-picker")
                            picker_nodes = parse_nodes(xmlv2)
                            log("VOICE-PICKER texts: "
                                + " | ".join(all_texts(picker_nodes)[:160]))
                        else:
                            voice_detail += ("; no voice entry in expanded "
                                             "player; clickable: "
                                             + clickable_list(ne))
                    else:
                        voice_detail += "; 'Expand player' not found"
            if picker_nodes is not None:
                if has_text(picker_nodes, "No speech voice installed"):
                    dismiss_tts_dialog(picker_nodes)
                    sleep(2)
                    xmlv3 = dump("15h-voice-picker-clean")
                    picker_nodes = parse_nodes(xmlv3)
                # v7 (run 8 Koreksi): the picker is language-filtered
                # — run 8 with English context listed 6 Edge English
                # voices, no blocking CTA. The check is redefined:
                # picker open + voices listed + no blocking CTA + ONE
                # voice tapped and SELECTED. The Indonesian NAME is
                # NOT required when the picker context is still
                # English — the context is recorded from the dump.
                picker_lang = picker_language(picker_nodes)
                voices = voice_radio_buttons(picker_nodes)
                voice_names = [nm for nm, _ in voices]
                banner, banner_cta = blocking_paywall(picker_nodes)
                lang_note = ""
                # v7 bonus: the picker has its own 'Change language'
                # button (run 8 dump 15g) — if its header is still
                # English while the translate target is Indonesian,
                # try switching the picker language once.
                if (picker_lang == "English"
                        and translate_target in ("Bahasa Indonesia",
                                                 "Indonesian")):
                    cl = find_tap(picker_nodes, "Change language",
                                  exact=True)
                    if cl is not None:
                        tap_node(cl)
                        sleep(2)
                        xmlcl = dump("15h-voice-lang")
                        shot("15h-voice-lang")
                        ncl = parse_nodes(xmlcl)
                        log("VOICE-LANG texts: "
                            + " | ".join(all_texts(ncl)[:120]))
                        ncl2, lang_hit = scroll_to_text(
                            TARGET_LANG_PICK, max_swipes=4,
                            dump_name="15h-voice-lang-scroll",
                            substr=False)
                        if lang_hit:
                            ln = find_tap(ncl2, lang_hit, exact=False)
                            if ln is not None and tap_node_safe(
                                    ln,
                                    lambda ns: find_tap(ns, lang_hit,
                                                        exact=False),
                                    "15h-voice-lang-scroll"):
                                sleep(2)
                                xmlv2 = dump("15h-voice-picker2")
                                shot("15h-voice-picker2")
                                picker_nodes = parse_nodes(xmlv2)
                                picker_lang = picker_language(picker_nodes)
                                voices = voice_radio_buttons(picker_nodes)
                                voice_names = [nm for nm, _ in voices]
                                banner, banner_cta = blocking_paywall(
                                    picker_nodes)
                                lang_note = (f"Change language -> "
                                             f"{lang_hit!r}; picker now "
                                             f"lang={picker_lang!r} "
                                             f"voices={voice_names}")
                            else:
                                lang_note = (f"language row {lang_hit!r} "
                                             "found but not tapped")
                        else:
                            lang_note = ("Change language opened but no "
                                         "'Bahasa Indonesia'/'Indonesian' "
                                         "entry")
                        log("voice Change language: " + lang_note)
                    else:
                        lang_note = "no 'Change language' button in picker"
                voices_id = [nm for nm in voice_names
                             if nm in ID_VOICE_NAMES
                             or "Indonesia" in nm or "TikTok" in nm
                             or "Device" in nm or "Google" in nm]
                # v8 (run 9 Diagnosis 3): the ORACLE is the Voice
                # button LABEL in the expanded player, NOT the
                # picker's RadioButton `selected` attribute — run 9
                # proved Aria was selected (label Device -> Aria +
                # MediaCodec audio/mpeg preview decode) while the
                # re-dumped picker stayed byte-identical with
                # selected=false. So: tap one voice, wait ~5s for
                # the preview, leave the picker, and read the label
                # via read_voice_label_after_pick().
                selected_name = None
                selected_ok = False
                banner2, cta2 = banner, banner_cta
                voice_label = None
                if voices:
                    vname, vnode = voices[0]
                    if tap_node_safe(vnode, first_voice_node,
                                     "15i-voice-select-scroll"):
                        selected_name = vname
                        sleep(5)
                        xmlvs = dump("15i-voice-selected")
                        shot("15i-voice-selected")
                        nvs = parse_nodes(xmlvs)
                        log("VOICE-SELECTED texts: "
                            + " | ".join(all_texts(nvs)[:160]))
                        banner2, cta2 = blocking_paywall(nvs)
                        bk = find_tap(nvs, "Back", exact=True)
                        if bk is not None:
                            tap_node(bk)
                        else:
                            safe_back()
                        sleep(2)
                        voice_label = read_voice_label_after_pick()
                        log(f"Voice button label after selecting "
                            f"{vname!r}: {voice_label!r}")
                        selected_ok = (voice_label == vname)
                    else:
                        selected_name = f"{vname} (tap refused)"
                alive, _ = pid_alive()
                check("voice-picker-tanpa-banner",
                      bool(voices and not banner and not banner2
                           and selected_ok and alive),
                      f"lang={picker_lang!r} voices={voice_names} "
                      f"indonesian={voices_id} selected={selected_name!r} "
                      f"label={voice_label!r} ok={selected_ok} "
                      f"banner={banner}/{banner2} "
                      f"cta={banner_cta or cta2} {picker_how} {lang_note}")
            else:
                check("voice-picker-tanpa-banner", False,
                      voice_detail or "voice picker never opened")
        else:
            check("voice-picker-tanpa-banner", False,
                  "Options button not found in reader")
        # (e) AI TRANSLATION button in the expanded player (v7, run 8:
        # never tried — dump 15f: Button cd 'AI Translation' @
        # (139,1098), next to Voice). Tapped AFTER the voice check is
        # banked, so a navigation surprise cannot cascade into the
        # voice result. The outcome (screen / sheet / direct
        # translation / nothing) is logged, not assumed.
        if budget_left():
            ensure_foreground()
            xmlj = dump("15j-ai-check")
            nj = parse_nodes(xmlj)
            dismiss_tts_dialog(nj)
            # The voice picker may still be open (it has a 'Change
            # language' button) — back out of it first via its Back
            # button (run 8 dump 15g: Button cd 'Back' [16,306][104,394]).
            if has_text(nj, "Change language", exact=True):
                bk = find_tap(nj, "Back", exact=True)
                if bk is not None:
                    tap_node(bk)
                else:
                    safe_back()
                sleep(2)
                xmlj = dump("15j-ai-check2")
                nj = parse_nodes(xmlj)
                dismiss_tts_dialog(nj)
            # Ensure the EXPANDED player is showing.
            if find_tap(nj, "AI Translation", exact=True) is None:
                expj = find_tap(nj, "Expand player", exact=True)
                if expj is not None:
                    tap_node(expj)
                    sleep(2)
                    # v8 (run 9 Diagnosis 5): the renderer lags one
                    # dump behind the tap — dump TWICE (2s apart)
                    # before concluding the button is absent.
                    parse_nodes(dump("15j-ai-expanded"))
                    sleep(2)
                    xmlj = dump("15j-ai-expanded2")
                    nj = parse_nodes(xmlj)
                    dismiss_tts_dialog(nj)
            ai_btn = find_tap(nj, "AI Translation", exact=True)
            if ai_btn is not None:
                tap_node(ai_btn)
                sleep(3)
                xmlai = dump("15f-ai-translation")
                shot("15f-ai-translation")
                nai = parse_nodes(xmlai)
                log("AI-TRANSLATION texts: "
                    + " | ".join(all_texts(nai)[:160]))
                log("AI-TRANSLATION clickable: " + clickable_list(nai))
                banner_ai, cta_ai = blocking_paywall(nai)
                alive_ai, _ = pid_alive()
                if has_text(nai, "Translate & rewrite", exact=False):
                    ai_detail = "opened Translate settings screen"
                elif is_reader_open(nai):
                    ai_detail = "still in reader (no visible screen change)"
                else:
                    ai_detail = ("screen changed: "
                                 + " | ".join(all_texts(nai)[:8]))
                check("ai-translation-button",
                      bool(alive_ai and not banner_ai),
                      f"{ai_detail}; banner={banner_ai} cta={cta_ai}")
            else:
                log("AI Translation probe SKIPPED: expanded player not "
                    "reached after voice picker (no 'AI Translation' / "
                    "'Expand player' node)")
        # (f) SAVE URL from the reader Options menu (v7 bonus — run 8
        # dump 15d: Button cd 'Save URL' @ (360,1114) in the Options
        # menu). Only attempted while still in the reader (the AI
        # Translation probe above may have navigated away).
        if budget_left():
            ensure_foreground()
            xmlsu0 = dump("15i-saveurl-check")
            nsu0 = parse_nodes(xmlsu0)
            dismiss_tts_dialog(nsu0)
            # v8 (run 9 Diagnosis 5): the expanded player IS a valid
            # reader state — is_reader_open() rejects it (no body
            # text, no bottom player bar). If expanded, collapse it
            # once with Back, then re-check; otherwise record an
            # honest skip (never force the probe).
            if not is_reader_open(nsu0) and is_expanded_player(nsu0):
                log("Save URL probe: expanded player showing — "
                    "collapsing once with Back")
                safe_back()
                sleep(2)
                xmlsu0 = dump("15i-saveurl-check2")
                nsu0 = parse_nodes(xmlsu0)
                dismiss_tts_dialog(nsu0)
            if is_reader_open(nsu0):
                opt2 = find_tap(nsu0, "Options", exact=True)
                if opt2 is not None:
                    tap_node(opt2)
                    sleep(2)
                    xmlm2 = dump("15i-options2")
                    nm2 = parse_nodes(xmlm2)
                    log("OPTIONS2 texts: " + " | ".join(all_texts(nm2)))
                    su = find_tap(nm2, "Save URL", exact=True)
                    if su is not None:
                        tap_node(su)
                        sleep(3)
                        xmlsu = dump("15i-save-url")
                        shot("15i-save-url")
                        nsu = parse_nodes(xmlsu)
                        log("SAVE-URL texts: "
                            + " | ".join(all_texts(nsu)[:160]))
                        banner_su, cta_su = blocking_paywall(nsu)
                        alive_su, _ = pid_alive()
                        check("simpan-url",
                              bool(alive_su and not banner_su),
                              f"Save URL tapped; after: "
                              f"{' | '.join(all_texts(nsu)[:6])}; "
                              f"banner={banner_su} cta={cta_su}")
                        safe_back()
                        sleep(1)
                    else:
                        log("Save URL probe: 'Save URL' not in Options "
                            "menu this time")
                else:
                    log("Save URL probe: Options button not found in reader")
            else:
                log("Save URL probe SKIPPED: not in reader (AI Translation "
                    "probe may have navigated away)")
    elif budget_left() and not home_unreachable:
        check("bab-terjemah-google", False, "chapter never opened")
        check("bab-putar-tanpa-crash", False, "chapter never opened")
        check("rewrite-promo-tanpa-paywall", False, "chapter never opened")
        check("voice-picker-tanpa-banner", False, "chapter never opened")
    else:
        # v5: Home unreachable (see kembali-ke-beranda) or budget out —
        # stage 7b is SKIPPED, not recorded as 4 misleading GAGALs.
        log("stage 7b SKIPPED (Home unreachable or budget out)")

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
