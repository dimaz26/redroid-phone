// ejtest-timescale.js — AndroidRepublic §25.1 item 2 recipe test
// Thread: "How to mod IL2CPP games" (iAlex, sticky)
//   https://androidrepublic.org/threads/how-to-mod-il2cpp-games.73533/
// Recipe tested: Il2CppDumper -> dump.cs -> RVA -> static byte patch in
// libil2cpp.so -> repack -> sign -> install.
// Target: Outerplane v1.4.22, UnityEngine.Time.get_timeScale (RVA 0x510AD2C,
// file offset 0x5106D2C), patched to return 2.0f:
//   mov w0, #0x40000000 ; ret  ==  00 00 a8 52 c0 03 5f d6
// This script VERIFIES the patch in live memory and calls the method.
// Observe-only: no game state is changed beyond the static patch itself,
// no login, no mod feature is activated.
(function () {
    'use strict';
    var PASS = 0, FAIL = 0;
    function ok(name, detail) { PASS++; console.log('[PASS] ' + name + (detail ? ' :: ' + detail : '')); }
    function bad(name, detail) { FAIL++; console.log('[FAIL] ' + name + (detail ? ' :: ' + detail : '')); }
    function check(name, cond, detail) { if (cond) ok(name, detail); else bad(name, detail); }
    function hex(b) { var s = ''; for (var i = 0; i < b.length; i++) s += ('0' + b[i].toString(16)).slice(-2); return s; }
    function ptrNum(p) { return parseInt(p.toString(), 16); }

    console.log('[*] ejtest-timescale start, pid=' + Process.id + ' arch=' + Process.arch);

    // ---- E0: libil2cpp.so loaded ----
    var il2cppMod = null;
    for (var t = 0; t < 5 && !il2cppMod; t++) {
        il2cppMod = Process.findModuleByName('libil2cpp.so');
        if (!il2cppMod) Thread.sleep(1);
    }
    var libil2cpp = il2cppMod ? il2cppMod.base : null;
    check('E0 libil2cpp.so loaded', !!libil2cpp, libil2cpp ? libil2cpp.toString() : 'null after 5s');
    if (!libil2cpp) { console.log('[FAIL] E0 abort: libil2cpp.so never loaded'); console.log('FRIDA-TEST-DONE PASS=' + PASS + ' FAIL=' + FAIL); return; }

    // ---- E1: resolve UnityEngine.Time.get_timeScale via il2cpp API ----
    var timeScalePtr = null, timeScaleRva = 0;
    try {
        var domainGet = new NativeFunction(il2cppMod.getExportByName('il2cpp_domain_get'), 'pointer', []);
        var domain = domainGet();
        check('E1 il2cpp_domain_get', !domain.isNull(), 'domain=' + domain);
        var threadAttach = new NativeFunction(il2cppMod.getExportByName('il2cpp_thread_attach'), 'pointer', ['pointer']);
        var attached = threadAttach(domain);
        check('E1 il2cpp_thread_attach', !attached.isNull(), 'thread=' + attached);
        var domainGetAssemblies = new NativeFunction(il2cppMod.getExportByName('il2cpp_domain_get_assemblies'), 'pointer', ['pointer', 'pointer']);
        var assemblyGetImage = new NativeFunction(il2cppMod.getExportByName('il2cpp_assembly_get_image'), 'pointer', ['pointer']);
        var classFromName = new NativeFunction(il2cppMod.getExportByName('il2cpp_class_from_name'), 'pointer', ['pointer', 'pointer', 'pointer']);
        var getMethod = new NativeFunction(il2cppMod.getExportByName('il2cpp_class_get_method_from_name'), 'pointer', ['pointer', 'pointer', 'int']);
        var sizePtr = Memory.alloc(8); sizePtr.writeU64(0);
        var assemblies = domainGetAssemblies(domain, sizePtr);
        var count = sizePtr.readU64().toNumber();
        var klass = NULL;
        for (var i = 0; i < count && klass.isNull(); i++) {
            var asm = assemblies.add(i * 8).readPointer();
            var img = assemblyGetImage(asm);
            if (img.isNull()) continue;
            klass = classFromName(img, Memory.allocUtf8String('UnityEngine'), Memory.allocUtf8String('Time'));
        }
        check('E1 class UnityEngine.Time found', !klass.isNull(), 'klass=' + klass);
        var method = getMethod(klass, Memory.allocUtf8String('get_timeScale'), 0);
        check('E1 method get_timeScale found', !method.isNull(), 'method=' + method);
        timeScalePtr = method.readPointer();
        timeScaleRva = ptrNum(timeScalePtr.sub(libil2cpp));
        check('E1 methodPointer RVA == dump.cs 0x510ad2c', timeScaleRva === 0x510ad2c, 'rva=0x' + timeScaleRva.toString(16));
    } catch (e) { bad('E1 resolve get_timeScale', '' + e); }

    // ---- E2: patched bytes present in live memory ----
    try {
        var bytes = timeScalePtr.readByteArray(8);
        var h = hex(new Uint8Array(bytes));
        check('E2 live bytes == patch 0000a852c0035fd6', h === '0000a852c0035fd6', 'bytes=' + h);
    } catch (e) { bad('E2 read patched bytes', '' + e); }

    // ---- E3: call get_timeScale, expect 2.0 ----
    try {
        var getTimeScale = new NativeFunction(timeScalePtr, 'float', []);
        var ts1 = getTimeScale();
        check('E3 get_timeScale() == 2.0', ts1 === 2.0, 'timeScale=' + ts1);
        Thread.sleep(1);
        var ts2 = getTimeScale();
        check('E3 get_timeScale() stable 2.0 on 2nd call', ts2 === 2.0, 'timeScale=' + ts2);
    } catch (e) { bad('E3 call get_timeScale', '' + e); }

    console.log('FRIDA-TEST-DONE PASS=' + PASS + ' FAIL=' + FAIL);
})();
