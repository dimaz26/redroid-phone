// No-op Frida test script for the TikTok boot test (Tahap 5, 2026-12-08).
// TikTok has no Frida gadget embedded, so the frida step is expected to
// fail fast at connect time; this script exists only so the workflow does
// NOT download/run the Outerplane game script against TikTok.
console.log('FRIDA-TEST-DONE');
send({ type: 'noop', msg: 'FRIDA-TEST-DONE' });
