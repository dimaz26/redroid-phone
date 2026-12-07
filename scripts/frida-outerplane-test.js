// frida-outerplane-test.js — AndroidRepublic §25.1 item 1 recipe test
// Thread: "Frida for Unity (il2cpp) or any native game (libgame, cocos2d ...)"
//   https://androidrepublic.org/threads/frida-for-unity-il2cpp-or-any-native-game-libgame-cocos2d.145648/
// Target: Outerplane v1.4.22 (PoisonModz) on Redroid ARM64, package
//   com.smilegate.outerplane.stove.google, Frida gadget 17.27.4 (port 27042).
// Every check prints [PASS]/[FAIL] + evidence. Observe-only EXCEPT:
//   - Memory.patchCode on libc getpid (restored right after, verified)
//   - Interceptor.replace on libc getuid (reverted right after, verified)
// No game state is changed, no login, no mod feature is activated.
//
// API CORRECTIONS (runs 2+4): the thread's Module.getBaseAddress /
// Module.findBaseAddress / Module.getExportByName / Module.findExportByName /
// Module.enumerateRanges do NOT exist in current Frida (verified locally on
// frida 17.27.4: typeof === 'undefined'). Modern equivalents used here:
// Process.findModuleByName(name) -> Module object (or null), .base for the
// base address; exports/ranges are INSTANCE methods on that object
// (mod.getExportByName / mod.findExportByName / mod.enumerateRanges);
// cross-module export lookup is Module.findGlobalExportByName(name).
// NativePointer.toNumber() does NOT exist in current Frida (verified
// locally: TypeError) — use parseInt(ptr.toString(), 16) via ptrNum().
// (UInt64.toNumber() DOES exist — the T5 assemblies count uses it fine.)
// Module.enumerateRanges() REQUIRES a protection argument — no-arg call
// throws "Error: missing argument".
(function () {
    'use strict';
    var PASS = 0, FAIL = 0;
    function ok(name, detail) { PASS++; console.log('[PASS] ' + name + (detail ? ' :: ' + detail : '')); }
    function bad(name, detail) { FAIL++; console.log('[FAIL] ' + name + (detail ? ' :: ' + detail : '')); }
    function check(name, cond, detail) { if (cond) ok(name, detail); else bad(name, detail); }
    function hex(b) { var s = ''; for (var i = 0; i < b.length; i++) s += ('0' + b[i].toString(16)).slice(-2); return s; }
    function ptrNum(p) { return parseInt(p.toString(), 16); } // NativePointer -> JS number (no .toNumber() in current Frida)

    console.log('[*] frida-outerplane-test start, pid=' + Process.id + ' arch=' + Process.arch + ' platform=' + Process.platform);

    // ---- T0: modules ----
    // (see header: Module.getBaseAddress / findBaseAddress do not exist in
    // current Frida — use Process.findModuleByName + .base instead.)
    function modBase(name) { var m = Process.findModuleByName(name); return m ? m.base : null; }
    var il2cppMod = null, libil2cpp = null, libunity = null, libpoison = null;
    // Retry is capped at 5s on purpose: the frida CLI kills a script whose
    // top-level evaluation runs longer than its 30s load timeout ("Failed to
    // load script: timeout was reached"). libil2cpp is already loaded by the
    // time we attach (game launched ~2 min earlier), so 5s is ample.
    for (var t = 0; t < 5 && !il2cppMod; t++) {
        il2cppMod = Process.findModuleByName('libil2cpp.so');
        if (!il2cppMod) Thread.sleep(1);
    }
    libil2cpp = il2cppMod ? il2cppMod.base : null;
    libunity = modBase('libunity.so');
    libpoison = modBase('libPoisonModz.so');
    check('T0 libil2cpp.so loaded', !!libil2cpp, libil2cpp ? libil2cpp.toString() : 'null after 5s');
    check('T0 libunity.so loaded', !!libunity, libunity ? libunity.toString() : 'null');
    check('T0 libPoisonModz.so loaded', !!libpoison, libpoison ? libpoison.toString() : 'null');
    if (!libil2cpp) { console.log('[FAIL] T0 abort: libil2cpp.so never loaded, rest skipped'); console.log('FRIDA-TEST-DONE PASS=' + PASS + ' FAIL=' + FAIL); return; }

    // ---- T1: pointer arithmetic + read/write (thread: Pointer Arithmetics) ----
    try {
        var a = libil2cpp.add(0x5);
        check('T1 ptr add', a.equals(libil2cpp.add(5)) && ptrNum(a.sub(libil2cpp)) === 5, a.toString());
        var magic = libil2cpp.readByteArray(4);
        var m = new Uint8Array(magic);
        check('T1 read ELF magic', m[0] === 0x7f && m[1] === 0x45 && m[2] === 0x4c && m[3] === 0x46, hex(m));
        var buf = Memory.alloc(16);
        buf.writeInt(0x13); buf.add(4).writeFloat(0.13); buf.add(8).writePointer(ptr('0x7fffabc0'));
        check('T1 write/read int+float+ptr', buf.readInt() === 0x13 && Math.abs(buf.add(4).readFloat() - 0.13) < 0.001 && buf.add(8).readPointer().equals(ptr('0x7fffabc0')), 'int=0x13 float=0.13 ptr=0x7fffabc0');
    } catch (e) { bad('T1 pointer arithmetic', '' + e); }

    // ---- T2: offset via export (thread: Module.getExportByName) ----
    var domainGetAddr = null;
    try {
        domainGetAddr = il2cppMod.getExportByName('il2cpp_domain_get');
        var rva = ptrNum(domainGetAddr.sub(libil2cpp));
        check('T2 getExportByName il2cpp_domain_get', true, domainGetAddr.toString() + ' rva=0x' + rva.toString(16));
        check('T2 rva matches static readelf (0x2232240)', rva === 0x2232240, 'rva=0x' + rva.toString(16));
    } catch (e) { bad('T2 getExportByName il2cpp_domain_get', '' + e); }

    // ---- T3: offset via base+offset (thread: libmb.add(0x109474)) ----
    try {
        var viaBase = libil2cpp.add(0x2232240);
        check('T3 base+offset == export address', domainGetAddr !== null && viaBase.equals(domainGetAddr), viaBase.toString());
    } catch (e) { bad('T3 base+offset', '' + e); }

    // ---- T4: NativeFunction, exported + non-exported (thread: Creating function) ----
    var domain = null;
    try {
        var domainGet = new NativeFunction(domainGetAddr, 'pointer', []);
        domain = domainGet();
        check('T4 NativeFunction exported il2cpp_domain_get', !domain.isNull(), 'domain=' + domain);
        var domainGet2 = new NativeFunction(libil2cpp.add(0x2232240), 'pointer', []);
        var domain2 = domainGet2();
        check('T4 NativeFunction base+offset same result', domain.equals(domain2), 'domain2=' + domain2);
        var threadCurrent = new NativeFunction(il2cppMod.getExportByName('il2cpp_thread_current'), 'pointer', []);
        var curThread = threadCurrent();
        // null is EXPECTED here: the Frida agent thread is not attached to the
        // IL2CPP runtime yet — il2cpp_thread_attach (T5) is the remedy.
        ok('T4 il2cpp_thread_current callable (null before attach = expected)', 'thread=' + curThread);
    } catch (e) { bad('T4 NativeFunction', '' + e); }

    // ---- T5: resolve a real IL2CPP method via il2cpp API (PoisonModz pattern) ----
    var timeScalePtr = null, timeScaleRva = 0;
    try {
        var domainGetAssemblies = new NativeFunction(il2cppMod.getExportByName('il2cpp_domain_get_assemblies'), 'pointer', ['pointer', 'pointer']);
        var assemblyGetImage = new NativeFunction(il2cppMod.getExportByName('il2cpp_assembly_get_image'), 'pointer', ['pointer']);
        var classFromName = new NativeFunction(il2cppMod.getExportByName('il2cpp_class_from_name'), 'pointer', ['pointer', 'pointer', 'pointer']);
        var getMethod = new NativeFunction(il2cppMod.getExportByName('il2cpp_class_get_method_from_name'), 'pointer', ['pointer', 'pointer', 'int']);
        var threadAttach = new NativeFunction(il2cppMod.getExportByName('il2cpp_thread_attach'), 'pointer', ['pointer']);
        var attached = threadAttach(domain);
        check('T5 il2cpp_thread_attach', !attached.isNull(), 'thread=' + attached);
        var sizePtr = Memory.alloc(8); sizePtr.writeU64(0);
        var assemblies = domainGetAssemblies(domain, sizePtr);
        var count = sizePtr.readU64().toNumber();
        check('T5 domain_get_assemblies count>0', count > 0, 'count=' + count);
        var klass = NULL;
        for (var i = 0; i < count && klass.isNull(); i++) {
            var asm = assemblies.add(i * 8).readPointer();
            var img = assemblyGetImage(asm);
            if (img.isNull()) continue;
            klass = classFromName(img, Memory.allocUtf8String('UnityEngine'), Memory.allocUtf8String('Time'));
        }
        check('T5 class UnityEngine.Time found', !klass.isNull(), 'klass=' + klass);
        var method = getMethod(klass, Memory.allocUtf8String('get_timeScale'), 0);
        check('T5 method get_timeScale found', !method.isNull(), 'method=' + method);
        timeScalePtr = method.readPointer(); // MethodInfo->methodPointer is the first qword
        timeScaleRva = ptrNum(timeScalePtr.sub(libil2cpp));
        check('T5 methodPointer in libil2cpp range', timeScaleRva > 0 && timeScaleRva < 0x6000000, 'ptr=' + timeScalePtr + ' rva=0x' + timeScaleRva.toString(16));
        var getTimeScale = new NativeFunction(timeScalePtr, 'float', []);
        var ts = getTimeScale();
        check('T5 NativeFunction call get_timeScale', typeof ts === 'number' && ts > 0 && ts < 100, 'timeScale=' + ts);
    } catch (e) { bad('T5 IL2CPP method resolve+call', '' + e); }

    // ---- T6: Interceptor.attach on eglSwapBuffers (hot function) + get_timeScale ----
    var swapCount = 0;
    try {
        var eglSwap = Module.findGlobalExportByName('eglSwapBuffers');
        if (eglSwap === null) { var eglMod = Process.findModuleByName('libEGL.so'); if (eglMod) eglSwap = eglMod.getExportByName('eglSwapBuffers'); }
        check('T6 eglSwapBuffers found', eglSwap !== null, eglSwap ? eglSwap.toString() : 'null');
        Interceptor.attach(eglSwap, {
            onEnter: function (args) {
                swapCount++;
                if (swapCount <= 1) {
                    this.dpy = args[0];
                    console.log('[*] T6 eglSwapBuffers call #1 dpy=' + args[0]);
                    try {
                        var bt = Thread.backtrace(this.context, Backtracer.ACCURATE).map(DebugSymbol.fromAddress).slice(0, 6).join(' | ');
                        console.log('[*] T6 backtrace: ' + bt);
                        console.log('[*] T6 context pc=' + this.context.pc + ' sp=' + this.context.sp + ' x0=' + this.context.x0);
                    } catch (e2) { console.log('[*] T6 backtrace/context failed: ' + e2); }
                }
            },
            onLeave: function (retval) {
                if (swapCount <= 1) console.log('[*] T6 eglSwapBuffers leave retval=' + retval);
            }
        });
        ok('T6 Interceptor.attach eglSwapBuffers', 'waiting for calls...');
        if (timeScalePtr !== null) {
            Interceptor.attach(timeScalePtr, {
                onEnter: function (args) { console.log('[*] T6 get_timeScale called'); },
                onLeave: function (retval) { console.log('[*] T6 get_timeScale leave'); }
            });
            ok('T6 Interceptor.attach get_timeScale (base+offset)', 'rva=0x' + timeScaleRva.toString(16));
        }
    } catch (e) { bad('T6 Interceptor.attach', '' + e); }

    // ---- T7: Memory.patchCode ARM64 on libc getpid (thread: patch code) ----
    try {
        var getpidAddr = Module.findGlobalExportByName('getpid');
        if (getpidAddr === null) { var libcMod = Process.findModuleByName('libc.so'); if (libcMod) getpidAddr = libcMod.getExportByName('getpid'); }
        var getpid = new NativeFunction(getpidAddr, 'int', []);
        var realPid = getpid();
        check('T7 getpid before patch == Process.id', realPid === Process.id, 'pid=' + realPid);
        var origBytes = getpidAddr.readByteArray(8);
        Memory.patchCode(getpidAddr, 8, function (code) {
            if (typeof Arm64Writer !== 'undefined') {
                var w = new Arm64Writer(code, { pc: getpidAddr });
                w.putInstruction(0xD280A720); // movz w0, #0x539 (1337)
                w.putInstruction(0xD65F03C0); // ret
                w.flush();
            } else {
                // fallback: same two instructions as raw little-endian bytes
                // (Arm64Writer is only defined on arm64 targets)
                code.writeByteArray([0x20, 0xA7, 0x80, 0xD2, 0xC0, 0x03, 0x5F, 0xD6]);
            }
        });
        var patched = getpid();
        check('T7 patchCode getpid returns 1337', patched === 1337, 'patched=' + patched);
        Memory.patchCode(getpidAddr, 8, function (code) { code.writeByteArray(origBytes); });
        var restored = getpid();
        check('T7 getpid restored to real pid', restored === Process.id, 'restored=' + restored);
    } catch (e) { bad('T7 Memory.patchCode', '' + e); }

    // ---- T8: Interceptor.replace on libc getuid (thread: Replace function) ----
    try {
        var getuidAddr = Module.findGlobalExportByName('getuid');
        if (getuidAddr === null) { var libcMod2 = Process.findModuleByName('libc.so'); if (libcMod2) getuidAddr = libcMod2.getExportByName('getuid'); }
        var getuid = new NativeFunction(getuidAddr, 'int', []);
        var realUid = getuid();
        var cb = new NativeCallback(function () { return 1337; }, 'int', []);
        Interceptor.replace(getuidAddr, cb);
        var replaced = getuid();
        check('T8 Interceptor.replace getuid returns 1337', replaced === 1337, 'replaced=' + replaced);
        Interceptor.revert(getuidAddr);
        var reverted = getuid();
        check('T8 getuid reverted to real uid', reverted === realUid, 'reverted=' + reverted);
    } catch (e) { bad('T8 Interceptor.replace', '' + e); }

    // ---- T9: hexdump + memory scan (thread: Mem dump + Search memory) ----
    try {
        var dump = hexdump(libil2cpp, { offset: 0, length: 64, header: true, ansi: false });
        check('T9 hexdump libil2cpp base', dump.indexOf('7f 45 4c 46') !== -1 || dump.indexOf('7f 45') !== -1, 'first bytes shown');
        var ranges = Process.enumerateRanges({ protection: 'r--', coalesce: true });
        var scanned = 0, found = 0;
        var pattern = '66 72 69 65 6e 64 43 6f 75 6e 74'; // "FriendCount" (thread's exact pattern)
        var libRanges = il2cppMod.enumerateRanges('r--');
        for (var r = 0; r < libRanges.length; r++) {
            if (libRanges[r].protection.indexOf('r') !== 0) continue;
            scanned++;
            Memory.scan(libRanges[r].base, libRanges[r].size, pattern, {
                onMatch: function (address, size) { found++; console.log('[*] T9 pattern match at ' + address); },
                onError: function (reason) { console.log('[*] T9 scan error: ' + reason); },
                onComplete: function () {}
            });
        }
        ok('T9 Memory.scan libil2cpp ranges (pattern FriendCount)', 'ranges=' + scanned + ' matches=' + found + ' (0 matches is fine, mechanism is the test)');
    } catch (e) { bad('T9 hexdump/scan', '' + e); }

    // ---- wait for eglSwapBuffers calls, then summary ----
    setTimeout(function () {
        check('T6 eglSwapBuffers fired during window', swapCount > 0, 'calls=' + swapCount);
        console.log('FRIDA-TEST-DONE PASS=' + PASS + ' FAIL=' + FAIL + ' swapCalls=' + swapCount);
    }, 20000);
})();
