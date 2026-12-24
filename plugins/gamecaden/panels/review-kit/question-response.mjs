const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels = lang => String(lang || '').toLowerCase().startsWith('zh') ? {
 title:'您的回答', recommended:'推荐', preview:'查看材料', keep:'同意', adjust:'同意并调整', revise:'请求修改', reject:'否决',
 search:'搜索条目', all:'全部状态', pending:'待判断', answered:'已判断', before:'原值', after:'新值', note:'此项意见',
 batch:'批量填写未判断项', hint:'预览将填写的条目；取消勾选可排除例外。已有意见不会被覆盖。', apply:'确认填写', cancel:'取消',
 noRows:'没有匹配的条目', min:'至少选择', max:'最多选择', invalid:'请选择有效的回答。', needNote:'请在条目备注中说明需要调整的内容。',
 incomplete:'请完成每一项判断。', rowAdjust:'请为同意并调整的条目填写意见。', open:'请在条目备注中填写意见。', exclusive:'互斥选项不能与其他选项同时选择。', selected:'已选'
} : {
 title:'Your response', recommended:'Recommended', preview:'View material', keep:'Agree', adjust:'Agree with adjustments', revise:'Request changes', reject:'Reject',
 search:'Search items', all:'All states', pending:'Unanswered', answered:'Answered', before:'Before', after:'After', note:'Item note',
 batch:'Fill unanswered items', hint:'Preview the items to fill; uncheck exceptions. Existing opinions will be preserved.', apply:'Apply', cancel:'Cancel',
 noRows:'No matching items', min:'Select at least', max:'Select at most', invalid:'Choose a valid response.', needNote:'Explain the adjustments in the item note.',
 incomplete:'Complete every item.', rowAdjust:'Add a note for every item agreed with adjustments.', open:'Add your feedback in the item note.', exclusive:'An exclusive choice cannot be combined with other choices.', selected:'Selected'
};
const opinions = ['keep','adjust','revise','reject'];
const spec = item => item?.question?.response;
const listeners = new WeakMap();
export function responseProblem(item, answer, note, language) {
 const r = spec(item), t = labels(language);
 if (!r || answer == null) return '';
 if ((r.mode === 'confirm' && opinions.includes(answer.kind)) || (['single','multiple'].includes(r.mode) && ['revise','reject'].includes(answer.kind)))
   return answer.kind === 'adjust' && !String(note || '').trim() ? t.needNote : '';
 if (['single','multiple'].includes(r.mode) && answer.kind === 'choice') {
   const ids = answer.ids, choices = new Set((r.choices || []).map(c => c.id));
   if (!Array.isArray(ids) || new Set(ids).size !== ids.length || ids.some(id => !choices.has(id))) return t.invalid;
   if (r.mode === 'single' && ids.length !== 1) return t.invalid;
   if (r.mode === 'multiple') {
     if (ids.length < (r.min ?? 1)) return t.min + ' ' + (r.min ?? 1);
     if (r.max != null && ids.length > r.max) return t.max + ' ' + r.max;
     if (ids.length > 1 && ids.some(id => (r.exclusive || []).includes(id))) return t.exclusive;
   }
   return '';
 }
 if (r.mode === 'checklist' && answer.kind === 'rows' && Array.isArray(answer.rows)) {
   const rows = r.rows || [], ids = new Set(rows.map(row => row.id)), seen = new Set();
   for (const row of answer.rows) {
     if (!ids.has(row.id) || seen.has(row.id) || !opinions.includes(row.kind) || typeof row.note !== 'string') return t.invalid;
     seen.add(row.id);
     if (row.kind === 'adjust' && !row.note.trim()) return t.rowAdjust;
   }
   return seen.size === rows.length ? '' : t.incomplete;
 }
 return t.invalid;
}
export function responseSummary(item, answer, language) {
 const r = spec(item), t = labels(language);
 if (!r || !answer) return '';
 if (answer.kind === 'choice') return (answer.ids || []).map(id => (r.choices || []).find(c => c.id === id)?.label || id).join(', ');
 if (answer.kind === 'rows') return (answer.rows || []).map(row => ((r.rows || []).find(v => v.id === row.id)?.label || row.id) + ': ' + (t[row.kind] || row.kind) + (row.note ? ' — ' + row.note : '')).join('\n');
 return t[answer.kind] || answer.kind || '';
}
export function renderResponse(host, {item, entry, disabled = false, language, onAnswer, onPreview}) {
 const r = spec(item), t = labels(language), e = esc;
 listeners.get(host)?.abort();
 const controller = new AbortController(); listeners.set(host, controller);
 host.replaceChildren();
 if (!r) return;
 let answer = entry?.answer ? JSON.parse(JSON.stringify(entry.answer)) : null;
 let query = '', filter = 'all', batch = false, excluded = new Set();
 const rowNotes = new Map((answer?.kind === 'rows' ? answer.rows : []).map(row => [row.id, row.note || '']));
 const emit = next => { answer = next; onAnswer?.(next); };
 const buttons = (kinds, selected) => kinds.map(k => '<button type="button" data-qr-action="opinion" data-kind="' + k + '" aria-pressed="' + (selected === k) + '">' + e(t[k]) + '</button>').join('');
 function draw() {
   const rows = r.rows || [], current = answer?.kind === 'rows' ? answer.rows : [];
   const rowMap = new Map(current.map(row => [row.id, row]));
   const selected = answer?.kind === 'choice' ? answer.ids : [];
   let body = '';
   if (r.mode === 'open') body = '<p class="qr-hint">' + e(t.open) + '</p>';
   if (['single','multiple'].includes(r.mode)) {
     body = '<div class="qr-choices">' + (r.choices || []).map(c => '<div class="qr-choice"><label><input type="' + (r.mode === 'single' ? 'radio' : 'checkbox') + '" name="qr-choice" data-qr-choice="' + e(c.id) + '" ' + (selected.includes(c.id) ? 'checked' : '') + '><span><strong>' + e(c.label) + '</strong>' + ((r.recommended || []).includes(c.id) ? ' <span class="qr-badge">' + e(t.recommended) + '</span>' : '') + (c.detail ? '<small>' + e(c.detail) + '</small>' : '') + '</span></label>' + (c.candidate ? '<button type="button" class="qr-preview" data-qr-preview="' + e(c.candidate) + '">' + e(t.preview) + '</button>' : '') + '</div>').join('') + '</div>';
     if (r.mode === 'multiple') body += '<p class="qr-hint">' + e(t.selected) + ': ' + selected.length + (r.min != null ? ' · ' + e(t.min) + ' ' + e(r.min) : '') + (r.max != null ? ' · ' + e(t.max) + ' ' + e(r.max) : '') + '</p>';
     body += '<div class="qr-opinions">' + buttons(['revise','reject'], answer?.kind) + '</div>';
   }
   if (r.mode === 'confirm') body = '<div class="qr-opinions">' + buttons(opinions, answer?.kind) + '</div>';
   if (r.mode === 'checklist') {
     const visible = rows.filter(row => (String(row.label) + ' ' + String(row.before) + ' ' + String(row.after)).toLocaleLowerCase().includes(query.toLocaleLowerCase()) && (filter === 'all' || (filter === 'pending' ? !rowMap.has(row.id) : filter === 'answered' ? rowMap.has(row.id) : rowMap.get(row.id)?.kind === filter)));
     body = '<div class="qr-tools"><input type="search" data-qr-search placeholder="' + e(t.search) + '" aria-label="' + e(t.search) + '" value="' + e(query) + '"><select data-qr-filter aria-label="' + e(t.all) + '">' + ['all','pending','answered',...opinions].map(v => '<option value="' + v + '" ' + (filter === v ? 'selected' : '') + '>' + e(t[v]) + '</option>').join('') + '</select></div><div class="qr-batch"><button type="button" data-qr-action="batch">' + e(t.batch) + '</button>' + (batch ? '<div class="qr-batch-preview"><p>' + e(t.hint) + '</p>' + visible.filter(row => !rowMap.has(row.id)).map(row => '<label><input type="checkbox" data-qr-include="' + e(row.id) + '" ' + (excluded.has(row.id) ? '' : 'checked') + '> ' + e(row.label) + '</label>').join('') + '<div class="qr-opinions"><button type="button" data-qr-action="apply">' + e(t.apply) + '</button><button type="button" data-qr-action="cancel">' + e(t.cancel) + '</button></div></div>' : '') + '</div><div class="qr-rows">' + (visible.map(row => {
       const v = rowMap.get(row.id);
       return '<section class="qr-row" data-qr-row="' + e(row.id) + '"><h4>' + e(row.label) + '</h4><dl><div><dt>' + e(t.before) + '</dt><dd>' + e(row.before) + '</dd></div><div><dt>' + e(t.after) + '</dt><dd>' + e(row.after) + '</dd></div></dl><div class="qr-opinions">' + buttons(opinions, v?.kind) + '</div><label class="qr-note">' + e(t.note) + '<textarea data-qr-note="' + e(row.id) + '" rows="2" ' + (v ? '' : 'disabled') + '>' + e(rowNotes.get(row.id) || '') + '</textarea></label></section>';
     }).join('') || '<p class="qr-hint">' + e(t.noRows) + '</p>') + '</div>';
   }
   host.innerHTML = '<fieldset class="qr-response" ' + (disabled ? 'disabled' : '') + '><legend>' + e(t.title) + '</legend>' + body + '</fieldset>';
 }
 host.addEventListener('change', event => {
   const el = event.target;
   if (el.matches('[data-qr-choice]')) {
     let ids = answer?.kind === 'choice' ? [...answer.ids] : [];
     if (r.mode === 'single') ids = [el.dataset.qrChoice];
     else if (el.checked) {
       ids = (r.exclusive || []).includes(el.dataset.qrChoice) ? [] : ids.filter(id => !(r.exclusive || []).includes(id));
       ids.push(el.dataset.qrChoice);
     } else ids = ids.filter(id => id !== el.dataset.qrChoice);
     emit(ids.length ? {kind:'choice', ids} : null); draw();
   } else if (el.matches('[data-qr-filter]')) { filter = el.value; draw(); }
   else if (el.matches('[data-qr-include]')) { el.checked ? excluded.delete(el.dataset.qrInclude) : excluded.add(el.dataset.qrInclude); }
 }, {signal: controller.signal});
 host.addEventListener('input', event => {
   const el = event.target;
   if (el.matches('[data-qr-note]')) {
     const id = el.dataset.qrNote; rowNotes.set(id, el.value);
     if (answer?.kind === 'rows' && answer.rows.some(row => row.id === id)) emit({kind:'rows', rows:answer.rows.map(row => row.id === id ? {...row, note:el.value} : row)});
   } else if (el.matches('[data-qr-search]')) {
     query = el.value; const start = el.selectionStart; draw(); const input = host.querySelector('[data-qr-search]'); input.focus(); input.setSelectionRange(start, start);
   }
 }, {signal: controller.signal});
 host.addEventListener('click', event => {
   const preview = event.target.closest('[data-qr-preview]');
   if (preview && !disabled) { onPreview?.(preview.dataset.qrPreview); return; }
   const button = event.target.closest('[data-qr-action]'); if (!button || disabled) return;
   const action = button.dataset.qrAction;
   if (action === 'opinion') {
     const row = button.closest('[data-qr-row]');
     if (row) {
       const id = row.dataset.qrRow, rows = answer?.kind === 'rows' ? answer.rows.filter(v => v.id !== id) : [];
       rows.push({id, kind:button.dataset.kind, note:rowNotes.get(id) || ''}); emit({kind:'rows', rows});
     } else emit({kind:button.dataset.kind});
   } else if (action === 'batch') { batch = true; excluded = new Set(); }
   else if (action === 'cancel') batch = false;
   else if (action === 'apply') {
     const rows = answer?.kind === 'rows' ? [...answer.rows] : [], existing = new Set(rows.map(row => row.id));
     for (const input of host.querySelectorAll('[data-qr-include]:checked')) if (!existing.has(input.dataset.qrInclude)) rows.push({id:input.dataset.qrInclude, kind:'keep', note:rowNotes.get(input.dataset.qrInclude) || ''});
     if (rows.length) emit({kind:'rows',rows}); batch = false;
   }
   draw();
 }, {signal: controller.signal});
 draw();
}
