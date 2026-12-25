// Per-project browser preferences. A picture is decoration, never an adoption decision.
const translations = {
  en: {
    level:'Overview view', simple:'Simple', full:'Full', pages:'Project pages',
    layout:'Overview layout', illustrated:'Illustrated', compact:'Compact',
    clear:'Remove header image', set:'Use as header image',
    saved:'Header image selected for this browser.', cleared:'Header image removed.',
    temporary:'Browser storage unavailable. This change lasts for the current tab only.',
    stale:'Header unavailable. The registration or image has changed. Select an image in Assets.',
    footage:'Video', still:'Image', view:'Open evidence', recorded:'Source material'
  },
  'zh-CN': {
    level:'总览视图', simple:'简明', full:'完整', pages:'项目页面',
    layout:'总览布局', illustrated:'图文总览', compact:'紧凑总览',
    clear:'移除页眉图', set:'设为项目页眉图',
    saved:'已在此浏览器设置项目页眉图。', cleared:'已移除页眉图。',
    temporary:'浏览器无法保存设置，本次选择仅在当前标签页有效。',
    stale:'页眉图的登记或文件已变化，请到素材库重新选择。',
    footage:'实录', still:'配图', view:'打开证据', recorded:'成果资料'
  }
};

export function createDisplay({el, button, request, msg, render}) {
  const control = document.querySelector('#overview-layout');
  const clear = document.querySelector('#clear-cover');
  const switcher = document.querySelector('#overview-view');
  const pages = document.querySelector('#overview-pages');
  const nav = document.querySelector('#nav');
  let simple=false;
  pages.addEventListener('click',()=>{
    nav.hidden=!nav.hidden;
    pages.setAttribute('aria-expanded',String(!nav.hidden));
  });
  for (const option of switcher.querySelectorAll('button')) option.addEventListener('click',()=>{
    const next=option.dataset.level==='simple';
    if (simple===next) return;
    simple=next;
    save('level');
    render();
    option.focus({preventScroll:true});
  });
  const banner = document.querySelector('#project-art');
  let lang, key, cover, compact=false, rendered, generation=0, observer=null;
  const label = name=>translations[lang][name];

  function save(field,notice) {
    try {
      if (!key) throw Error();
      // A second tab may change the other preference while this tab is open.
      if (field==='level') localStorage.setItem(key+'.view',simple?'simple':'full');
      else if (field==='layout') localStorage.setItem(key+'.compact',String(compact));
      else if (cover) localStorage.setItem(key,JSON.stringify({cover}));
      else localStorage.removeItem(key);
      if (notice) msg(notice);
    } catch { msg(label('temporary')); }
  }
  function read(project,initial) {
    const next = project?.key ? 'gamecaden-overview-display-v1.' + project.key : '';
    if (key===next) return;
    key=next;
    compact=false; cover=null; rendered=null;
    simple=initial==='simple';
    try {
      const preference=key && localStorage.getItem(key+'.view');
      if (['simple','full'].includes(preference)) simple=preference==='simple';
      const stored = key && JSON.parse(localStorage.getItem(key) || '{}');
      compact = Boolean(key && localStorage.getItem(key+'.compact')==='true');
      if (stored?.cover && ['key','client','item','version'].every(k=>typeof stored.cover[k]==='string' && stored.cover[k]))
        cover = stored.cover;
    } catch { /* Local preferences never block reading the project. */ }
  }
  function unavailable(id) {
    if (id!==generation) return;
    banner.replaceChildren();
    clear.title=label('stale');
    clear.classList.add('unavailable');
    clear.setAttribute('aria-label',label('clear')+' · '+label('stale'));
  }
  async function checkedImage(candidate,revision) {
    if (candidate?.kind!=='image' || !candidate.preview) throw Error();
    // A thumbnail from a previous request is not proof that its bytes are still current.
    const id='review-'+candidate.key;
    const response=await fetch('/api/media?'+new URLSearchParams({id,revision}),{cache:'no-store'});
    if (!response.ok || !response.headers.get('content-type')?.startsWith('image/')) throw Error();
    const bitmap=await createImageBitmap(await response.blob());
    try {
      const canvas=el('canvas');
      const scale=Math.min(1,2048/Math.max(bitmap.width,bitmap.height));
      canvas.width=Math.max(1,Math.round(bitmap.width*scale));
      canvas.height=Math.max(1,Math.round(bitmap.height*scale));
      canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
      canvas.dataset.media=id;
      return canvas;
    } finally { bitmap.close(); }
  }
  async function refreshCover(snapshot, catalogTargets) {
    const id=++generation;
    banner.replaceChildren();
    clear.hidden=!cover;
    clear.classList.remove('unavailable');
    clear.title=label('clear');
    clear.setAttribute('aria-label',label('clear'));
    if (!cover) return;
    const source=catalogTargets.find(row=>row.catalog.key===cover.key && row.catalog.clientRevision===cover.client);
    if (!source) return unavailable(id);
    try {
      const data=await request('/api/catalog?'+new URLSearchParams({id:source.id,revision:snapshot.revision}));
      if (generation!==id) return;
      if (data.key!==cover.key || data.clientRevision!==cover.client) return unavailable(id);
      const item=data.items.find(row=>row.id===cover.item);
      const image=await checkedImage(item?.candidates.find(c=>c.id===cover.version),snapshot.revision);
      if (id===generation) banner.replaceChildren(image);
    } catch { unavailable(id); }
  }
  control.addEventListener('change',()=>{
    compact=control.value==='compact';
    save('layout');
    render();
    control.focus({preventScroll:true});
  });
  function remove() {
    cover=null; generation++;
    banner.replaceChildren();
    clear.hidden=true;
    save('cover',label('cleared'));
    const toggle=document.querySelector('.cover-choice');
    if (toggle) { toggle.textContent=label('set'); toggle.setAttribute('aria-pressed','false'); }
  }
  clear.addEventListener('click',()=>{
    remove();
    document.querySelector('#nav [aria-current]')?.focus({preventScroll:true});
  });
  function sync(snapshot,language,home,targets) {
    observer?.disconnect();
    observer=null;
    const translate=lang!==language;
    lang=language;
    read(snapshot.project,snapshot.defaultView);
    switcher.hidden=!home;
    pages.hidden=!home || !simple || nav.childElementCount<2;
    if (pages.hidden) pages.setAttribute('aria-expanded','false');
    nav.hidden=home && simple && pages.getAttribute('aria-expanded')!=='true';
    document.body.classList.toggle('simple-home',home && simple);
    for (const option of switcher.querySelectorAll('button')) {
      option.textContent=label(option.dataset.level);
      option.setAttribute('aria-pressed',String((option.dataset.level==='simple')===simple));
    }
    switcher.setAttribute('aria-label',label('level'));
    pages.textContent=label('pages');
    if (translate) {
      control.setAttribute('aria-label',label('layout'));
      control.replaceChildren(new Option(label('illustrated'),'illustrated'),new Option(label('compact'),'compact'));
      clear.textContent=label('clear');
    }
    control.value=compact ? 'compact' : 'illustrated';
    control.hidden=!home;
    document.body.classList.toggle('compact-home',home && compact);
    if (home && simple) {
      if (rendered) { generation++; rendered=null; banner.replaceChildren(); }
      clear.hidden=true;
      return;
    }
    if (rendered!==snapshot) {
      rendered=snapshot;
      refreshCover(snapshot,targets);
    }
  }
  function coverButton(target,item,candidate) {
    if (!key || candidate.kind!=='image' || !candidate.preview) return null;
    const binding={key:target.catalog.key,client:target.catalog.clientRevision,item:item.id,version:candidate.id};
    const active=()=>cover && Object.keys(binding).every(field=>binding[field]===cover[field]);
    const update=()=>{
      toggle.textContent=label(active() ? 'clear' : 'set');
      toggle.setAttribute('aria-pressed',String(Boolean(active())));
    };
    const toggle=button('',async()=>{
      if (toggle.hasAttribute('aria-busy')) return;
      if (active()) { remove(); update(); return; }
      const id=++generation;
      toggle.setAttribute('aria-busy','true');
      try {
        const image=await checkedImage(candidate,rendered.revision);
        if (id!==generation || !toggle.isConnected) return;
        banner.replaceChildren(image);
        cover=binding;
        save('cover',label('saved'));
        clear.hidden=false;
        clear.title=label('clear');
        clear.setAttribute('aria-label',label('clear'));
        clear.classList.remove('unavailable');
        update();
      } catch {
        if (id===generation && toggle.isConnected) msg(label('stale'));
      } finally { toggle.removeAttribute('aria-busy'); }
    },'link cover-choice');
    update();
    return toggle;
  }

  // These are the recorded outcome's own links, not an estimate of the current build.
  function evidence(snapshot, open) {
    if (compact) return null;
    const outcomes=(snapshot.narrative?.systems || []).filter(row=>row.kind==='record');
    const links=outcomes.flatMap(row=>(row.links || []).filter(link=>link.evidence)
      .map(link=>({...link,subject:row.title})));
    const selected=links.find(row=>row.kind==='video') || links.find(row=>row.kind==='image');
    if (!selected) return null;
    const film=selected.kind==='video';
    const figure=el('figure','evidence-figure');
    const trigger=button('',()=>open(selected),'evidence-open');
    trigger.setAttribute('aria-label',label('view')+' · '+selected.label);
    const media=el(film ? 'video' : 'img');
    if (film) {
      media.preload='metadata'; media.muted=true; media.playsInline=true;
      media.setAttribute('aria-hidden','true');
      const duration=el('span','clip-duration');
      media.addEventListener('loadedmetadata',()=>{
        if (!Number.isFinite(media.duration)) return;
        const secs=Math.round(media.duration);
        duration.textContent=Math.floor(secs/60)+':'+String(secs%60).padStart(2,'0');
      });
      trigger.append(el('span','clip-open','▶'), duration);
    } else {
      media.alt='';
      media.addEventListener('load',()=> {
        if (Math.max(media.naturalWidth,media.naturalHeight)<220) figure.classList.add('small-evidence');
      });
    }
    media.addEventListener('error',()=>figure.remove(),{once:true});
    trigger.prepend(media);
    const caption=el('figcaption');
    caption.append(el('strong','',label('recorded')+' · '+label(film ? 'footage' : 'still')),
      el('span','',selected.subject+' / '+selected.label));
    figure.append(trigger,caption);
    // Never autoplay, and avoid downloading an off-screen video in a long project.
    const src='/api/media?'+new URLSearchParams({id:selected.id,revision:snapshot.revision});
    if (film && 'IntersectionObserver' in window) {
      observer=new IntersectionObserver(([entry],instance)=>{
        if (!figure.isConnected || entry.isIntersecting) instance.disconnect();
        if (entry.isIntersecting && figure.isConnected) media.src=src;
      });
      observer.observe(trigger);
    } else media.src=src;
    return figure;
  }
  return {sync,coverButton,evidence,get compact() { return compact; },get simple() { return simple; }};
}
