// A topic is navigation. Only leaves have item identities, drafts and feedback.
const kinds = ['decision', 'experience', 'recheck', 'delegated', 'catalog', 'reference'];
export function requestKind(item) {
  return item.reviewPolicy === 'reference' ? 'reference' : item.reviewRequest?.kind || 'catalog';
}
export function validateRequest(item) {
  if (Object.hasOwn(item, 'reviewCycle')) {
    const cycle = item.reviewCycle;
    const linked = ['revision', 'extension'].includes(cycle?.type);
    const required = linked ? ['subject', 'previousItem', 'previousRound', 'feedback', 'change', 'focus'] : ['subject'];
    const allowed = linked ? [...required, 'type', 'previousManifestSha256'] : ['type', 'subject', 'focus'];
    if (!(linked || ['initial', 'consolidated'].includes(cycle?.type)) ||
        !required.every(key => Object.hasOwn(cycle, key)) ||
        Object.entries(cycle).some(([k, v]) => !allowed.includes(k) || typeof v !== 'string' || !v.trim() || [...v].length > 2048) ||
        (linked && !/^r[1-9][0-9]{0,8}$/.test(cycle.previousRound)) ||
        (cycle.previousManifestSha256 && !/^[a-f0-9]{64}$/.test(cycle.previousManifestSha256))) {
      throw Error(`Invalid review cycle: ${item.id}`);
    }
  }
  if (!Object.hasOwn(item, 'reviewRequest')) return;
  const request = item.reviewRequest;
  if (!request || !kinds.includes(request.kind) || request.kind === 'catalog' ||
      Object.entries(request).some(([key, value]) => !['kind', 'topic', 'blocks', 'batch', 'batchId'].includes(key) ||
        typeof value !== 'string' || !value.trim()) ||
      (request.kind === 'reference') !== (item.reviewPolicy === 'reference') ||
      (request.blocks && ['delegated', 'reference'].includes(request.kind)) ||
      Boolean(request.batch) !== Boolean(request.batchId) ||
      (request.batch && (request.kind !== 'decision' || !request.topic))) {
    throw Error(`Invalid review request: ${item.id}`);
  }
}

export function createQueue(items, groups, labels) {
  const scoped = items.some(i => i.reviewRequest);
  const counts = new Map(), sets = new Map(), paths = new Map(), nodes = [], open = new Map();
  const branches = new Map(), root = { children: [] };
  const setId = i => JSON.stringify([requestKind(i), i.group, i.set]);
  for (const item of items) {
    const kind = requestKind(item);
    counts.set(kind, (counts.get(kind) || 0) + 1);
    if (item.set) sets.set(setId(item), (sets.get(setId(item)) || 0) + 1);
  }
  const categories = kinds.filter(k => counts.has(k));
  const clustered = scoped || (items.length > 30 && counts.has('reference'));
  const ordered = clustered ? categories.flatMap(kind => items.filter(i => requestKind(i) === kind)) : items;
  const setGroups = new Map();
  for (const item of items) {
    const key = JSON.stringify([requestKind(item), item.group]);
    if (!setGroups.has(key)) setGroups.set(key, new Set());
    setGroups.get(key).add(item.set);
  }
  for (const item of ordered) {
    const kind = requestKind(item), path = [];
    let parent = root;
    function branch(type, id, label) {
      const key = JSON.stringify([parent.index, type, id]);
      let node = branches.get(key);
      if (!node) {
        node = { index: nodes.length, type, label, labelKey: id, children: [], members: [] };
        nodes.push(node);
        parent.children.push(node);
        branches.set(key, node);
      }
      node.members.push(item);
      path.push(node);
      parent = node;
    }
    if (clustered) branch('kind', kind, labels[kind]);
    if (item.group) branch('group', item.group, groups.get(item.group)?.label || item.group);
    if (item.reviewRequest?.topic) branch('topic', item.reviewRequest.topic, item.reviewRequest.topic);
    else if (item.set && setGroups.get(JSON.stringify([kind, item.group])).size > 1 && sets.get(setId(item)) > 1) {
      branch('set', item.set, item.set);
    }
    parent.children.push({ item });
    paths.set(item, path);
    item.search += ' ' + [...path.map(n => n.label), item.reviewRequest?.blocks].join(' ').toLowerCase();
  }
  const isOpen = (node, filtered) => open.get(node.index) ?? (filtered || items.length <= 30 ||
    (node.type === 'kind' && ['decision', 'experience', 'recheck'].includes(node.labelKey)));
  const active = items.filter(item => ['decision', 'experience', 'recheck'].includes(requestKind(item)));
  function expand(item) {
    for (const node of paths.get(item) || []) open.set(node.index, true);
  }
  function rows(matches, filter, rowHeight, headHeight) {
    const filtered = Boolean(filter.q || filter.group !== 'all' || filter.status !== 'all' || filter.kind !== 'all');
    const matched = new Set(items.filter(matches));
    const visible = [];
    let top = 0;
    const visit = (node, depth) => {
      if (node.item) {
        if (matched.has(node.item)) {
          visible.push({ type: 'item', top, depth, item: node.item });
          top += rowHeight;
        }
        return;
      }
      if (node !== root) {
        const members = node.members.filter(i => matched.has(i));
        if (!members.length) return;
        if (!(node.type === 'group' && filter.group !== 'all') && !(node.type === 'kind' && filter.kind !== 'all')) {
          const expanded = isOpen(node, filtered);
          visible.push({ type: 'group', node, top, depth, members, expanded });
          top += headHeight;
          if (!expanded) return;
          depth++;
        }
      }
      for (const child of node.children) visit(child, depth);
    };
    visit(root, 0);
    return { visible, top, matched };
  }
  return { scoped, active, categories, counts, ordered, nodes, paths, rows, expand,
    toggle(node, value) { open.set(node.index, value); },
    reset() { open.clear(); }
  };
}

export function sameBatch(a, b) {
  const request = a.reviewRequest, other = b.reviewRequest;
  return Boolean(request?.batch && request.batchId && request.batchId === other?.batchId &&
    other.batch === request.batch && request.topic === other.topic && a.set === b.set &&
    request.kind === 'decision' && other.kind === 'decision' && a.group === b.group &&
    Boolean(a.question) === Boolean(b.question) && a.reviewPolicy !== 'reference' && b.reviewPolicy !== 'reference');
}
