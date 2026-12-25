// A review catalog is browser navigation, never a ledger of decisions or runtime use.
const labels = {
  en: {
    purpose:'All purposes', decision:'Decision', experience:'Experience', recheck:'Recheck', delegated:'Delegated', catalog:'Unclassified',
    search:'Search name, ID or version', group:'All groups', kind:'All media', grid:'Grid', list:'List',
    item:'Items', version:'Versions', groups:'Groups', none:'No matching items.', reset:'Clear filters',
    previous:'Previous', next:'Next', back:'Back to catalog', open:'Review this version', read:'Open reference',
    reference:'Reference only', ungrouped:'Ungrouped', choose:'Choose a view or version', linked:'Ledger record',
    unavailable:'Preview unavailable. Recheck the registered file or refresh the snapshot.',
    noPreview:'Open in the review tool', stale:'The selection changed. Choose an item again.',
    image:'Image', sprite:'Animation', audio:'Audio', video:'Video', model:'3D model', data:'Data',
    text:'Text', layers:'Layers', tilemap:'Tilemap', frame:'frames', source:'Review materials',
    scope:'Catalog entries can include historical comparisons. Selection and runtime use come from project records.'
  },
  'zh-CN': {
    purpose:'全部用途', decision:'需要决定', experience:'需要体验', recheck:'需要复核', delegated:'已委托', catalog:'未分类',
    search:'搜索名称、编号或版本', group:'全部分组', kind:'全部类型', grid:'网格', list:'列表',
    item:'素材条目', version:'版本与视图', groups:'分组', none:'没有匹配的素材。', reset:'清除筛选',
    previous:'上一页', next:'下一页', back:'返回素材目录', open:'审阅此版本', read:'打开参考资料',
    reference:'仅供参考', ungrouped:'未分组', choose:'选择视图或版本', linked:'关联台账',
    unavailable:'预览不可用，请核对登记文件或更新摘要。', noPreview:'在审阅器中查看', stale:'所选版本已经变化，请重新选择。',
    image:'图片', sprite:'动画', audio:'音频', video:'视频', model:'三维模型', data:'数据',
    text:'文本', layers:'图层', tilemap:'地图', frame:'帧', source:'审阅材料',
    scope:'目录含历史对照材料。选择与运行使用情况以项目记录为准。'
  }
};
const pageSize = 16;
const kindLabel = (l, kind) => Object.hasOwn(l, kind) ? l[kind] : kind;

export function currentThumbnail(candidate, revision, lang, el) {
  return thumbnail(candidate, candidate.title, {el, revision, l:labels[lang]}, true);
}

function thumbnail(candidate, title, context, large = false) {
  const {el, revision, l} = context;
  const tile = el('div', 'catalog-preview' + (large ? ' is-large' : ''));
  const type = kindLabel(l, candidate.kind);
  const fallback = el('span','preview-type', type);
  tile.append(fallback);
  if (!candidate.preview) {
    if (large) tile.append(el('small','', l.noPreview));
    return tile;
  }
  const image = new Image();
  image.loading = large ? 'eager' : 'lazy';
  image.alt = large ? title : '';
  image.decoding = 'async';
  const fail = () => {
    tile.replaceChildren(el('span','preview-type',type), el('small','',l.unavailable));
    tile.classList.add('unavailable');
  };
  image.onerror = fail;
  image.onload = () => {
    if (!tile.isConnected) return;
    const {frameWidth:w, frameHeight:h, frameCount:n} = candidate;
    fallback.remove();
    if (candidate.kind !== 'sprite') return;
    if (!w || !h || !n || n > Math.floor(image.naturalWidth/w) * Math.floor(image.naturalHeight/h)) return fail();
    const canvas = el('canvas');
    const ratio = Math.min(1, (large ? 1024 : 360)/Math.max(w,h));
    canvas.width = Math.max(1, Math.round(w*ratio));
    canvas.height = Math.max(1, Math.round(h*ratio));
    // Actions often share an idle first frame. Sample the middle pose for browsing.
    const columns = Math.floor(image.naturalWidth / w), frame = Math.floor(n / 2);
    const painter = canvas.getContext('2d');
    painter.drawImage(image, frame % columns * w, Math.floor(frame / columns) * h, w,h,0,0,canvas.width,canvas.height);
    if (large) { canvas.setAttribute('role','img'); canvas.setAttribute('aria-label',title); }
    image.replaceWith(canvas);
  };
  image.src = '/api/media?' + new URLSearchParams({id:'review-'+candidate.key,revision});
  tile.append(image);
  return tile;
}

function selector(el, label, pairs, selected, choose) {
  const control = el('select');
  control.setAttribute('aria-label',label);
  control.append(new Option(label,''));
  for (const [value,title] of pairs) control.append(new Option(title,value));
  control.value = selected;
  control.addEventListener('change',()=>choose(control.value));
  return control;
}

export function showCatalog(root, catalog, context) {
  const {state, el, button, lang, target, toolButton, linkedAsset} = context;
  const l = labels[lang];
  const groups = new Map(), kinds = new Map(), totals = new Map();
  for (const item of catalog.items) {
    groups.set(item.group, item.groupLabel || l.ungrouped);
    totals.set(item.group, (totals.get(item.group)||0)+1);
    for (const c of item.candidates) kinds.set(c.kind, kindLabel(l,c.kind));
  }
  const stats = el('div','catalog-stats');
  for (const [size,label] of [[groups.size,l.groups],[catalog.count,l.item],[catalog.versions,l.version]]) {
    const cell = el('span');
    cell.append(el('strong','',String(size)), ' '+label);
    stats.append(cell);
  }
  root.replaceChildren(stats,el('p','catalog-scope',l.scope));
  const region = el('div','catalog-body');
  root.append(region);
  const preview = (c,title,large) => thumbnail(c,title,{...context,l},large);
  const detail = (item, selected, focusChoice=false) => {
    state.item = item.id; state.version = selected.id; state.chosen.set(item.id, selected.id);
    const back = button('‹ '+l.back,()=>{ state.item=''; browse(item.id); },'link');
    const pane = el('div','catalog-detail'), side = el('section','catalog-options');
    side.append(el('small','', item.groupLabel || l.ungrouped),el('h2','',item.title),el('code','',item.id));
    if (item.reference || selected.reference) side.append(el('p','muted',l.reference));
    else if (item.requestKind) side.append(el('p','muted',l[item.requestKind]));
    if (item.note) side.append(el('p','catalog-note',item.note));
    const choices = el('div','catalog-versions');
    choices.setAttribute('role','group'); choices.setAttribute('aria-label',l.choose);
    let active;
    for (const c of item.candidates) {
      const b = button(c.label+(c.reference && !item.reference?' · '+l.reference:''),()=>detail(item,c,true),'catalog-choice');
      b.setAttribute('aria-pressed', String(c === selected));
      if (c === selected) active = b;
      choices.append(b);
    }
    const view = el('div','catalog-view');
    view.append(preview(selected, item.title+' · '+selected.label,true));
    const caption = el('div','catalog-caption');
    const facts = [kindLabel(l,selected.kind),selected.label];
    if (selected.frameCount) facts.push((Math.floor(selected.frameCount/2)+1)+' / '+selected.frameCount+' '+l.frame);
    caption.textContent = facts.join(' · ');
    view.append(caption);
    side.append(el('h3','',l.choose), choices);
    const action = toolButton(item.reference || selected.reference ? l.read : l.open, 'review',
      {...target, selection:selected.key, title:item.title+' · '+selected.label},'primary');
    side.append(action);
    const header=context.coverButton?.(target,item,selected);
    if (header) side.append(header);
    const related = linkedAsset(item.id,selected.id);
    if (related) side.append(button(l.linked+' · '+related.title+' ›', related.open, 'link'));
    pane.append(view,side);
    region.replaceChildren(back,pane);
    if (focusChoice) active.focus({preventScroll:true});
    else if (document.activeElement === document.body || root.contains(document.activeElement)) back.focus({preventScroll:true});
  };
  function browse(returnTo='') {
    const bar = el('div','catalog-toolbar');
    const search = el('input'); search.type='search'; search.placeholder=l.search; search.value=state.query;
    search.setAttribute('aria-label',l.search);
    const group = selector(el,l.group,[...groups].map(([id,title])=>['g:'+id,title+' · '+totals.get(id)]),state.group,value=>update('group',value));
    const kind = selector(el,l.kind,kinds,state.kind,value=>update('kind',value));
    const modes = el('div','catalog-modes');
    for (const mode of ['grid','list']) {
      const control = button(l[mode],()=>update('mode',mode));
      control.dataset.mode=mode;
      modes.append(control);
    }
    const purposes=new Set(catalog.items.map(i=>i.requestKind || 'catalog'));
    bar.append(search,group,kind);
    if (purposes.size>1) {
      if (!purposes.has(state.purpose)) state.purpose='';
      bar.append(selector(el,l.purpose,[...purposes].map(k=>[k,l[k]]),state.purpose,value=>update('purpose',value)));
    } else state.purpose='';
    bar.append(modes);
    const panel = el('div'), count=el('p','catalog-count'), pager=el('div','catalog-pager');
    count.setAttribute('role','status');
    region.replaceChildren(bar,count,panel,pager);
    const update = (key,value)=>{
      state[key]=value;
      if (key!=='mode') state.start=0;
      draw();
    };
    search.addEventListener('input',()=>update('query',search.value));
    const draw = () => {
      const query=state.query.trim().toLowerCase();
      const matches=[];
      for (const item of catalog.items) {
        if (state.group && state.group!=='g:'+item.group) continue;
        if (state.purpose && item.requestKind!==state.purpose) continue;
        const nameMatch=[item.id,item.title,item.groupLabel].some(x=>x.toLowerCase().includes(query));
        const candidates=item.candidates.filter(c=>(!state.kind || c.kind===state.kind) &&
          (nameMatch || [c.id,c.label].some(x=>x.toLowerCase().includes(query))));
        if (candidates.length) matches.push({item,candidate:candidates.find(c=>c.id===state.chosen.get(item.id)) || candidates.find(c=>!c.reference) || candidates[0]});
      }
      for (const m of modes.children) m.setAttribute('aria-pressed',String(m.dataset.mode===state.mode));
      const total=matches.length;
      state.start=Math.max(0,Math.min(state.start,Math.floor((total-1)/pageSize)*pageSize));
      count.textContent=total ? l.item+'  '+(state.start+1)+'–'+Math.min(total,state.start+pageSize)+' / '+total : l.none;
      panel.className = 'catalog-results as-'+state.mode;
      panel.replaceChildren(); pager.replaceChildren();
      if (!total) {
        panel.append(button(l.reset,()=>{
          Object.assign(state,{query:'',group:'',kind:'',purpose:'',start:0}); browse(); region.querySelector('input').focus();
        },'link'));
        return;
      }
      const move = direction=>{
        state.start+=direction*pageSize; draw();
        panel.querySelector('button')?.focus();
      };
      if (total>pageSize) {
        const prev=button(l.previous,()=>move(-1)), next=button(l.next,()=>move(1));
        prev.disabled=!state.start; next.disabled=state.start+pageSize>=total;
        pager.append(prev, el('span','',Math.floor(state.start/pageSize+1)+' / '+Math.ceil(total/pageSize)),next);
      }
      for (const {item,candidate} of matches.slice(state.start,state.start+pageSize)) {
        const row=button('',()=>{
          state.scroll=window.scrollY;
          detail(item,candidate);
          root.scrollIntoView({block:'start'});
        },'catalog-item');
        row.dataset.identity=JSON.stringify([target.catalog.key,item.id]);
        const copy=el('div','catalog-label');
        copy.append(el('strong','',item.title),el('small','', item.groupLabel || kindLabel(l,candidate.kind)));
        if (item.candidates.length>1) copy.append(el('span','badge',String(item.candidates.length)+' '+l.version));
        if (item.reference || candidate.reference) copy.append(el('span','badge',l.reference));
        else if (item.requestKind && item.requestKind!=='catalog') copy.append(el('span','badge',l[item.requestKind]));
        row.append(preview(candidate,item.title),copy);
        panel.append(row);
        if (item.id===returnTo) row.focus({preventScroll:true});
      }
    };
    draw();
    if (returnTo) window.scrollTo(0,state.scroll);
  }
  const current = catalog.items.find(item=>item.id===state.item);
  const chosen = current?.candidates.find(c=>c.id===state.version);
  if (chosen) detail(current,chosen);
  else {
    if (state.item) root.insertBefore(el('p','diagnostic',l.stale),region);
    state.item='';
    browse();
  }
}
