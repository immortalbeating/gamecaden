// Review identity is separate from file integrity: interpretation and check criteria also affect a decision.
import { sha256Hex } from './analysis.mjs';

export function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort()
    .filter(key => value[key] !== undefined).map(key => [key, canonical(value[key])]));
  return value;
}

export async function reviewDigest(candidate, spec = {}, context = {}, verification = {}) {
  const files = (verification.files || []).map(({ role, url, actualSha256, expectedSha256 }) =>
    ({ role, url, actualSha256, expectedSha256 })).sort((a, b) => JSON.stringify(canonical(a)).localeCompare(JSON.stringify(canonical(b))));
  // Primary only chooses a link's display position; all other reference content remains bound.
  const identityContext = { ...context };
  if (Array.isArray(context.refs)) identityContext.refs = context.refs.map(({ primary, ...ref }) => ref);
  const value = { version: 1, candidateId: candidate.id, contentIdentity: candidate.sha256,
    media: candidate.media, source: candidate.source, spec, context: identityContext, files };
  return `review:${await sha256Hex(new TextEncoder().encode(JSON.stringify(canonical(value))))}`;
}

export function draftState(entry, candidate, sessionId) {
  const pending = Boolean(candidate && !candidate.verification);
  if (!entry) return { entry: null, stale: false, pending };
  const stale = !candidate || !entry.reviewDigest || entry.reviewDigest !== candidate.digest
    || candidate.verification?.state === 'failed'
    || (candidate.verification?.state === 'unbound' && entry.sessionId !== sessionId);
  return { entry, stale, pending };
}
