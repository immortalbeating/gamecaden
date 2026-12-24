import { sameBatch } from './review-queue.mjs';

// Preview explicit, visible, unanswered requests. A folder or a shared label on its own
// never enables group approval. Preflight the same individual rows used by submission.
export async function batchChoices({ subject, visible, draft, receiver, review, manifestSha,
  sessionId, verificationFor, checkStatus, sourceValid, signal }) {
  const submitted = new Set(receiver.submissions.flatMap(s => s.feedback.entries.map(e => e.itemId)));
  const choices = [], entries = [];
  for (const item of visible) {
    if (!sameBatch(subject, item) || Object.hasOwn(draft.entries, item.id) || submitted.has(item.id)) continue;
    const { batch, batchId } = item.reviewRequest;
    if (item.question) {
      if ((item.question.response && item.question.response.mode !== 'confirm') || item.candidates?.length ||
          !item.question.position.trim() || item.refs.some(ref => !ref.url || !ref.sha256)) continue;
      const value = { answer: { kind: 'keep' }, note: '', batch, batchId, manifestSha256: manifestSha };
      choices.push({ item, value, detail: item.question.position });
      entries.push({ itemId: item.id, answer: value.answer, note: '', batch, batchId });
    } else {
      const candidate = item.candidates[0];
      const verification = verificationFor(item, candidate);
      if (item.candidates.length !== 1 || verification?.state !== 'bound' ||
          checkStatus(item) !== 'pass' || !sourceValid(candidate.source)) continue;
      const value = { candidateId: candidate.id, reviewDigest: candidate.digest, manifestSha256: manifestSha, sessionId,
        decision: 'accept', method: null, aspects: [], note: '', annotations: [], batch, batchId, updatedAt: new Date().toISOString() };
      choices.push({ item, value, detail: [candidate.id, candidate.label, item.description, candidate.source.path,
        candidate.source.sha256.slice(0, 12)].filter(Boolean).join(' · ') });
      entries.push({ ...value, itemId: item.id, decisionManifestSha256: manifestSha, source: candidate.source,
        digest: candidate.digest, verification, stale: false, checks: 'pass' });
    }
  }
  if (!choices.length) return [];
  const response = await fetch('/api/round-feedback-preflight', {
    method: 'POST', redirect: 'error', signal,
    headers: { 'Content-Type': 'application/json', 'X-Gamecaden-Token': receiver.token },
    body: JSON.stringify({ schema: 'gamecaden.review-feedback.v1', writtenBack: false, entries,
      manifestSha256: manifestSha, review: { id: review.id, round: review.round ?? null, baseline: review.baseline ?? null } })
  });
  if (!response.ok) throw Error('preflight');
  const check = await response.json();
  if (check.manifestSha256 !== manifestSha) throw Error('baseline');
  const eligible = new Set(check.eligible.map(row => row.itemId));
  return choices.filter(({ item }) => eligible.has(item.id));
}
