import test from 'node:test';
import assert from 'node:assert/strict';
import { reviewDigest, draftState } from '../plugins/gamecaden/panels/review-kit/review-identity.mjs';

const candidate = { id: 'v1', media: { kind: 'sprite', url: 'sprite.png', frameWidth: 32, frameHeight: 32, frameCount: 4, fps: 6 } };
const verified = { state: 'bound', files: [{ role: 'primary', url: 'sprite.png', actualSha256: 'a'.repeat(64) }] };
test('review decisions expire when animation interpretation or effective criteria change', async () => {
  const digest = await reviewDigest(candidate, { footTolerance: 2 }, {}, verified);
  for (const change of [{ fps: 60 }, { frameWidth: 16 }, { pivot: [16, 30] }, { loop: false }]) {
    assert.notEqual(await reviewDigest({ ...candidate, media: { ...candidate.media, ...change } }, { footTolerance: 2 }, {}, verified), digest);
  }
  assert.notEqual(await reviewDigest(candidate, { footTolerance: 0 }, {}, verified), digest);
});
test('actual dependencies and original source versions bind the review independently of declared file hashes', async () => {
  const digest = await reviewDigest(candidate, {}, {}, verified);
  assert.notEqual(await reviewDigest(candidate, {}, {}, { ...verified, files: [{ ...verified.files[0], actualSha256: 'b'.repeat(64) }] }), digest);
  assert.notEqual(await reviewDigest({ ...candidate, source: { path: 'assets.md', sha256: 'changed' } }, {}, {}, verified), digest);
  assert.equal(await reviewDigest({ media: candidate.media, id: candidate.id }, {}, {}, verified), digest);
});
test('pending, failed, unbound and legacy drafts cannot silently become current bound acceptance', () => {
  const current = { ...candidate, digest: 'review:1', verification: verified };
  const entry = { reviewDigest: 'review:1', sessionId: 'first', decision: 'accept' };
  assert.equal(draftState(entry, current, 'second').stale, false);
  assert.equal(draftState(entry, { ...current, verification: { state: 'failed' } }, 'first').stale, true);
  assert.equal(draftState(entry, { ...current, verification: { state: 'unbound' } }, 'second').stale, true);
  assert.equal(draftState(entry, { ...current, verification: { state: 'unbound' } }, 'first').stale, false);
  assert.equal(draftState({ sha256: 'review:1' }, current, 'first').stale, true);
  assert.equal(draftState(entry, { ...current, verification: undefined }, 'first').pending, true);
});


test('reference primary display flag does not alter review identity', async () => {
  const refs = [{ label: 'Play', url: 'https://example.org/game' }];
  const plain = await reviewDigest(candidate, {}, { refs }, verified);
  assert.equal(await reviewDigest(candidate, {}, { refs: [{ ...refs[0], primary: true }] }, verified), plain);
  assert.notEqual(await reviewDigest(candidate, {}, { refs: [{ ...refs[0], label: 'Changed' }] }, verified), plain);
});
