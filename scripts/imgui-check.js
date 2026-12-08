// imgui-check.js — AndroidRepublic §25.2.1 ImGui menu template test
// Target: Outerplane v1.4.22 (PoisonModz) + Frida gadget 17.31.0 + libimgui.so
//   injected (template LaughingMuffin/android_imgui_surface_mod_menu_template),
//   on Redroid ARM64. Observe-only: no memory writes, no hooks, no game
//   state changed, no login, no mod feature activated.
// API notes (proven in §25.1 item 1, runs 5-9): use Process.findModuleByName
// + .base; exports are INSTANCE methods (mod.getExportByName); no
// NativePointer.toNumber() — use parseInt(ptr.toString(), 16).
(function () {
    'use strict';
    var PASS = 0, FAIL = 0;
    function ok(name, detail) { PASS++; console.log('[PASS] ' + name + (detail ? ' :: ' + detail : '')); }
    function bad(name, detail) { FAIL++; console.log('[FAIL] ' + name + (detail ? ' :: ' + detail : '')); }
    function check(name, cond, detail) { if (cond) ok(name, detail); else bad(name, detail); }

    console.log('[*] imgui-check start, pid=' + Process.id + ' arch=' + Process.arch);

    // ---- I0: libimgui.so loaded (the trigger is KillerApplication560.onCreate:
    // loadLibrary("imgui") + Muffin.startMuffin) ----
    var imguiMod = null;
    for (var t = 0; t < 5 && !imguiMod; t++) {
        imguiMod = Process.findModuleByName('libimgui.so');
        if (!imguiMod) Thread.sleep(1);
    }
    check('I0 libimgui.so loaded', !!imguiMod, imguiMod ? imguiMod.base.toString() : 'null after 5s');
    if (imguiMod) {
        // ---- I1: JNI_OnLoad export present (entry point of the template lib) ----
        try {
            var jn = imguiMod.getExportByName('JNI_OnLoad');
            check('I1 JNI_OnLoad export present', !!jn, jn ? jn.toString() : 'null');
        } catch (e) { bad('I1 JNI_OnLoad export present', '' + e); }
    } else {
        bad('I1 JNI_OnLoad export present', 'libimgui.so not loaded, skipped');
    }

    // ---- I2/I3: muffin Java classes resolvable in the runtime dex ----
    try {
        var svc = Java.use('org.muffin.imgui.muffin.MuffinService');
        check('I2 MuffinService class present', !!svc, 'org.muffin.imgui.muffin.MuffinService');
    } catch (e) { bad('I2 MuffinService class present', '' + e); }
    try {
        var muf = Java.use('org.muffin.imgui.muffin.Muffin');
        check('I3 Muffin class present', !!muf, 'org.muffin.imgui.muffin.Muffin');
    } catch (e) { bad('I3 Muffin class present', '' + e); }

    // ---- I4: base intact — frida gadget still loaded ----
    var gad = Process.findModuleByName('libfrida-gadget.so');
    check('I4 libfrida-gadget.so still loaded', !!gad, gad ? gad.base.toString() : 'null');

    console.log('IMGUI-TEST-DONE PASS=' + PASS + ' FAIL=' + FAIL);
})();
