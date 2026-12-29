// Compare the fixture's PCM against the actual Fil split and gain envelope.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { splitClips } from '../../src/backend/video/edit.js';
import { gainPoints } from '../../src/backend/video/mix.js';

const cut = {
  clips: [
    { id: 'a', kind: 'audio', track: 't', at: 0, dur: 10, fadeIn: 2, in: 0 },
  ],
  tracks: [],
};
const [split] = splitClips(cut, ['a'], 1);
const tone = readFileSync('tone.pcm');
function check(action, edit) {
  execFileSync('../redband', ['audio', action]);
  const pcm = readFileSync('audio.pcm');
  for (const clip of edit.clips) {
    for (const [sec, gain] of gainPoints(clip)) {
      const n = Math.round(sec * 48000);
      if (n >= 480000) continue;
      assert.ok(
        Math.abs(pcm.readInt16LE(n * 2) - tone.readInt16LE(n * 2) * gain) <= 1,
      );
    }
  }
  return pcm;
}
const original = check('original', cut);
const changed = check('split', split);
assert.notDeepEqual(changed, original);
assert.deepEqual(check('undo', cut), original);
assert.deepEqual(check('split', split), changed);
