import {test} from 'node:test';
import assert from 'node:assert/strict';
import {build} from 'esbuild';
const built = await build({entryPoints: ['src/lib/speech.ts'], bundle: true, platform: 'node', format: 'esm', write: false});
const {VoiceRecorder} = await import('data:text/javascript;base64,' + Buffer.from(built.outputFiles[0].text).toString('base64'));
let stoppedTracks = 0;
class MockRecorder {
  static last;
  static isTypeSupported(type) { return type.startsWith('audio/webm'); }
  constructor(_stream, options) { MockRecorder.last = this; this.mimeType = options.mimeType; this.state = 'inactive'; }
  start() { this.state = 'recording'; }
  stop() { this.state = 'inactive'; this.onstop?.(); }
}
function setup(getUserMedia = async () => ({getTracks: () => [{stop: () => stoppedTracks++}]})) {
  Object.defineProperty(globalThis, 'navigator', {configurable: true, value: {mediaDevices: {getUserMedia}}});
  globalThis.MediaRecorder = MockRecorder;
  const events = [];
  const voice = new VoiceRecorder({onStart: () => events.push('start'), onProcessing: () => events.push('processing'), onRecording: blob => events.push(blob), onError: msg => events.push(msg)});
  return {voice, events};
}
test('mocked recording lifecycle, one session, stop and blob', async () => {
  const {voice, events} = setup(); await voice.start(); const recorder = MockRecorder.last;
  assert.equal(voice.active, true); assert.equal(recorder.mimeType, 'audio/webm;codecs=opus');
  await voice.start(); assert.equal(MockRecorder.last, recorder);
  recorder.ondataavailable({data: new Blob(['audio'])}); voice.stop();
  assert.equal(voice.active, false); assert.deepEqual(events.slice(0,2), ['start','processing']);
  assert.equal(await events[2].text(), 'audio'); assert.ok(stoppedTracks > 0);
});
test('empty recording, denial, unsupported format and abort', async () => {
  let {voice, events} = setup(); await voice.start(); voice.stop(); assert.match(events.at(-1), /empty/);
  ({voice, events} = setup(async () => {throw new DOMException('denied', 'NotAllowedError');})); await voice.start(); assert.match(events.at(-1), /denied/);
  ({voice, events} = setup()); MockRecorder.isTypeSupported = () => false; await voice.start(); assert.match(events.at(-1), /WebM/); MockRecorder.isTypeSupported = () => true;
  ({voice, events} = setup()); await voice.start(); const r = MockRecorder.last; voice.abort(); assert.equal(voice.active, false); assert.equal(r.onstop, null); assert.equal(events.length, 1);
});
test('closing during permission request stops late microphone stream', async () => {
  let resolve; const {voice, events} = setup(() => new Promise(r => {resolve = r;}));
  const pending = voice.start(); assert.equal(voice.active, true); voice.abort();
  const before = stoppedTracks; resolve({getTracks: () => [{stop: () => stoppedTracks++}]}); await pending;
  assert.equal(stoppedTracks, before + 1); assert.equal(events.length, 0);
});
test('approved text and date values reach deterministic filler', async () => {
  const output = await build({entryPoints: ['src/content/fill.ts'], bundle: true, platform: 'node', format: 'esm', write: false});
  const {fillField} = await import('data:text/javascript;base64,' + Buffer.from(output.outputFiles[0].text).toString('base64'));
  class Input { constructor(type) { this.type = type; this.events = []; this._value = ''; } set value(v) { this._value = v; } get value() { return this._value; } dispatchEvent(e) { this.events.push(e.type); } focus() {} }
  globalThis.HTMLInputElement = Input; globalThis.HTMLTextAreaElement = class {}; globalThis.HTMLSelectElement = class {};
  globalThis.InputEvent = class { constructor(type) { this.type = type; } };
  const name = new Input('text'), dob = new Input('date');
  assert.equal(fillField(name, 'Ananya Rao', 'text').ok, true); assert.equal(fillField(dob, '1958-08-15', 'date').ok, true);
  assert.equal(name.value, 'Ananya Rao'); assert.equal(dob.value, '1958-08-15'); assert.deepEqual(name.events, ['input','change','blur']);
  assert.equal(fillField(dob, '15 August 1958', 'date').ok, false);
});
