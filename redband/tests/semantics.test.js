// Run with RB=/absolute/path/to/rb node --test redband/tests/semantics.test.js
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import test from 'node:test';
import { newEdit, snapTimes, snapTo } from '../../src/backend/video/edit.js';
import { applyOps } from '../../src/backend/video/ops.js';

const binary = process.env.RB ? resolve(process.env.RB) : 'rb';

function fixture(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'redband-semantics-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  for (const color of ['red', 'blue']) {
    execFileSync(
      'ffmpeg',
      [
        '-v',
        'error',
        '-f',
        'lavfi',
        '-i',
        `color=${color}:size=32x18:rate=24`,
        '-f',
        'lavfi',
        '-i',
        'anullsrc=r=8000:cl=mono',
        '-t',
        '8',
        '-c:v',
        'ffv1',
        '-c:a',
        'pcm_s16le',
        `${color}.mkv`,
      ],
      { cwd },
    );
  }
  // A new process after every operation also exercises save and reopen.
  return (args, reject = false) => {
    const { error, status, stdout, stderr } = spawnSync(
      binary,
      args.map(String),
      {
        cwd,
        encoding: 'utf8',
        timeout: 30000,
      },
    );
    if (error) throw error;
    assert.equal(
      status,
      reject ? 2 : 0,
      `${args.join(' ')}\n${stdout}\n${stderr}`,
    );
    const reply = JSON.parse(stdout);
    assert.equal(Boolean(reply.error), reject, stdout);
    return reply;
  };
}

const item = ({ file }) => ({ kind: 'video', asset: file, len: 8 });

for (const [rate, den] of [
  [24000, 1001],
  [24, 1],
  [25, 1],
  [30000, 1001],
  [30, 1],
  [60, 1],
]) {
  test(`Fil and Redband agree on timeline edits at ${rate}/${den} fps`, (t) => {
    const rb = fixture(t);
    rb(['project.create', 'cuts', rate, den, 32, 18]);
    for (const src of ['red', 'blue']) rb(['asset.ingest', src, `${src}.mkv`]);

    const seconds = (n) => (n * den) / rate;
    const frames = (time) => Math.round((time * rate) / den);
    let edit = newEdit({ fps: rate / den });
    // Map Fil's generated IDs to the stable IDs passed to rb. Preserve
    // track order independently so an accidental lane change fails.
    const names = new Map();
    function fil(op, name) {
      const {
        edit: next,
        results: [result],
      } = applyOps(edit, [op], { item });
      assert.ok(result.ok, result.error);
      edit = next;
      if (name) names.set(result.clips[0], name);
      return result.clips[0];
    }

    function compare(label) {
      const project = rb(['project.get']);
      assert.deepEqual([project.rate, project.denominator], [rate, den]);
      const lanes = edit.tracks
        .filter((lane) => lane.kind === 'video')
        .reverse();
      const expected = edit.clips
        .filter((c) => c.kind === 'video')
        .map((c) => ({
          id: names.get(c.id),
          src: c.asset,
          track: lanes.findIndex((lane) => lane.id === c.track),
          at: frames(c.at),
          duration: frames(c.at + c.dur) - frames(c.at),
          offset: frames(c.in ?? 0),
          gain: Math.round((c.vol ?? 1) * 100),
          fade_in: frames(c.fadeIn ?? 0),
          fade_out: frames(c.fadeOut ?? 0),
          group: c.grp ? names.get(c.grp) : '',
        }));
      const fields = Object.keys(expected[0]);
      const actual = project.clips.map((c) =>
        Object.fromEntries(fields.map((k) => [k, c[k]])),
      );
      const byId = (a, b) => a.id.localeCompare(b.id);
      assert.deepEqual(actual.sort(byId), expected.sort(byId), label);
    }

    function step(command, op, name) {
      const id = fil(op, name);
      rb(command);
      compare(command.join(' '));
      return id;
    }

    // Free-position video layers. Fil's magnetic story has additional
    // cross-lane behavior, so use explicit overlay and gap settings.
    const head = step(
      ['clip.add', 'head', 'red', 0, 12, 120],
      {
        op: 'add',
        file: 'red',
        overlay: true,
        at: seconds(12),
        dur: seconds(120),
      },
      'head',
    );
    step(['clip.trim', 'head', 24, 96], {
      op: 'trim',
      clip: head,
      from: seconds(24),
      dur: seconds(96),
    });
    step(['clip.audio', 'head', 75, 6, 12], {
      op: 'set',
      clip: head,
      volume: 0.75,
      fade_in: seconds(6),
      fade_out: seconds(12),
    });

    // Cutting on either boundary must fail without changing the document.
    const before = rb(['project.get']);
    for (const frame of [12, 108]) {
      const { results } = applyOps(edit, [
        { op: 'split', clip: head, at: seconds(frame) },
      ]);
      assert.equal(results[0].ok, false);
      rb(['clip.split', 'head', frame, 'invalid'], true);
      assert.deepEqual(rb(['project.get']), before);
    }
    const tail = step(
      ['clip.split', 'head', 48, 'tail'],
      { op: 'split', clip: head, at: seconds(48) },
      'tail',
    );
    step(['clip.replace', 'tail', 'blue'], {
      op: 'replace',
      clip: tail,
      file: 'blue',
      keep_in: true,
    });
    step(['clip.move', 'tail', 0, 96], {
      op: 'move',
      clip: tail,
      at: seconds(96),
    });
    for (const frame of [63, 49]) {
      const times = snapTimes(edit, null, new Set([tail]));
      const [at] = snapTo(seconds(frame), times, seconds(2));
      step(['clip.snap', 'tail', frame, 2], { op: 'move', clip: tail, at });
    }

    const over = fil(
      {
        op: 'add',
        file: 'red',
        overlay: true,
        at: seconds(24),
        dur: seconds(48),
      },
      'over',
    );
    fil({ op: 'trim', clip: over, from: seconds(7) });
    rb(['clip.add', 'over', 'red', 1, 24, 48, 7]);
    compare('add with source offset on a second lane');
    step(['clip.move', 'over', 1, 60], {
      op: 'move',
      clip: over,
      at: seconds(60),
    });

    const both = (group) => [
      'batch',
      JSON.stringify(['tail', 'over'].map((id) => ['clip.group', id, group])),
    ];
    const group = step(
      both('pair'),
      { op: 'group', clips: [tail, over] },
      'pair',
    );
    step(both(''), { op: 'ungroup', clip: group });

    const beforeRipple = edit;
    step(['clip.remove', 'head'], {
      op: 'remove',
      clip: head,
      close_gap: false,
    });
    rb(['undo']);
    edit = beforeRipple;
    compare('undo removal');
    step(['clip.ripple', 'head'], {
      op: 'remove',
      clip: head,
      close_gap: 'all',
      alone: true,
    });
    const afterRipple = edit;
    rb(['undo']);
    edit = beforeRipple;
    compare('undo ripple');
    rb(['redo']);
    edit = afterRipple;
    compare('redo ripple');
    step(['clip.remove', 'over'], {
      op: 'remove',
      clip: over,
      close_gap: false,
    });
  });
}
