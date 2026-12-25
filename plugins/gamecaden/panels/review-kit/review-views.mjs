// Both views operate on the same selection, inspector and verified draft.
import { loadImage } from './media.mjs';

export function reviewViews({app,t,model,settings,ui,queue,matches,select,previewCandidate,candidateOf,
                            verificationFor,sourceValid,onToggle,viewer,verifyCurrent,verifyLabel}) {
  const find=s=>app.querySelector(s);
  const switcher=find('.review-view');
  const key='gamecaden.review-view-v1.'+(settings?.project || JSON.stringify([location.pathname,model.review.id]));
  let simple=settings?.view==='simple';
  try {
    const choice=localStorage.getItem(key);
    if (choice==='simple'||choice==='full') simple=choice==='simple';
  } catch { /* Local preferences are optional. */ }
  const itemSelect=find('[data-quick="items"]'), candidateSelect=find('[data-quick="versions"]');
  const prior=find('[data-quick="previous"]'), next=find('[data-quick="next"]');
  const hold=find('[data-quick="hold"]'), overlay=find('.reference-preview');
  const brief=find('.view-brief'), checks=find('[data-quick=checks]');
  function showChecks(on) {
    app.classList.toggle('quick-checks',on);
    checks.setAttribute('aria-expanded',String(on));
  }
  checks.onclick=()=>{
    if (checks.dataset.run==='true') { showChecks(true); verifyCurrent(); }
    else showChecks(!app.classList.contains('quick-checks'));
    const section=find('.inspector [data-section=checks]');
    if (app.classList.contains('quick-checks') && section) section.scrollIntoView({block:'nearest'});
  };
  let navigation=[], owner, alternate, press, selected;
  const readOnly=(item,candidate)=>item.reviewPolicy==='reference' || candidate?.reviewPolicy==='reference';
  const label=c=>c.label || c.id;
  function release() {
    if (!press) return;
    if (press.playing && viewer.get().token===press.generation) viewer.play(true);
    press=null;
    overlay.hidden=true;
    overlay.replaceChildren();
    hold.setAttribute('aria-pressed','false');
    app.classList.remove('holding-reference');
    find('.inspector').inert=false;
  }
  async function compare() {
    if (!simple || hold.hidden || press || !alternate || app.classList.contains('focus-mode')) return;
    const state=viewer.get();
    if (!state.a || state.a.error) return;
    const token=press={playing:state.playing,generation:state.token}, target=alternate, media=target.media;
    const position=state.frame || 0;
    if (token.playing) viewer.play(false);
    app.classList.add('holding-reference');
    find('.inspector').inert=true;
    hold.setAttribute('aria-pressed','true');
    const badge=document.createElement('strong');
    badge.textContent=t.checkingReference;
    overlay.replaceChildren(badge);
    overlay.hidden=false;
    try {
      const image=await loadImage(media.url);
      if (press!==token) return;
      if (media.sha256 && image.sha256!==media.sha256.toLowerCase()) throw Error(t.checkFailed);
      let w=image.width, h=image.height, x=0, y=0, index=null;
      if (media.kind==='sprite') {
        w=media.frameWidth; h=media.frameHeight;
        const columns=Math.floor(image.width/w);
        if (![w,h,media.frameCount].every(v=>Number.isInteger(v)&&v>0) ||
            columns*Math.floor(image.height/h)<media.frameCount) throw Error(t.mediaFailed);
        index=Math.min(media.frameCount-1,position);
        x=index%columns*w; y=Math.floor(index/columns)*h;
      }
      const canvas=document.createElement('canvas');
      viewer.drawReference(canvas,image.bitmap,x,y,w,h);
      badge.textContent=[t.comparisonOnly,label(target),index===null?'':'F'+(index+1),!media.sha256?t.sha256Missing:'',t.leavePreview].filter(Boolean).join(' · ');
      overlay.prepend(canvas);
    } catch {
      if (press===token) badge.textContent=t.mediaFailed+' · '+t.leavePreview;
    }
  }
  hold.addEventListener('pointerdown',e=>{
    if (e.button!==0) return;
    hold.setPointerCapture(e.pointerId);
    compare();
  });
  for (const event of ['pointerup','lostpointercapture','pointercancel','blur']) hold.addEventListener(event,release);
  hold.addEventListener('contextmenu',e=>e.preventDefault());
  hold.addEventListener('keydown',e=>{
    if ([' ','Enter'].includes(e.key)) { e.preventDefault(); if (!e.repeat) compare(); }
  });
  hold.addEventListener('keyup',e=>{ if ([' ','Enter'].includes(e.key)) release(); });
  window.addEventListener('blur',release);
  window.addEventListener('resize',release);
  document.addEventListener('visibilitychange',()=>{ if (document.hidden) release(); });
  // An unseen action must not apply to the candidate underneath the comparison.
  window.addEventListener('keydown',event=>{
    if (!press) return;
    if (event.key==='Escape') release();
    if (event.key!=='Tab') event.preventDefault();
    event.stopImmediatePropagation();
  },true);

  function step(delta) {
    const i=navigation.indexOf(ui.current);
    const item=navigation[i<0?0:i+delta];
    if (item && item!==ui.current) select(item);
  }
  prior.onclick=()=>step(-1);
  next.onclick=()=>step(1);
  itemSelect.onchange=()=>{ const item=navigation[Number(itemSelect.value)]; if (item) select(item); };
  candidateSelect.onchange=()=>{ if (ui.current) previewCandidate(ui.current,Number(candidateSelect.value)); };

  function sync() {
    const item=ui.current;
    const focused=app.classList.contains('focus-mode');
    const bar=find('.quick-nav');
    bar.hidden=!item || !(simple || focused);
    if (!item || bar.hidden) return;
    const candidate=candidateOf(item);
    if (selected!==candidate || owner!==item || focused) { release(); showChecks(false); }
    selected=candidate;
    app.classList.toggle('simple-question',Boolean(item.question));
    app.classList.toggle('simple-visual',['image','sprite','layers','tilemap'].includes(candidate?.media.kind));
    const metadata=Object.entries(item.meta || {}).find(([k,v])=>/^(?:notes?|description|说明|备注)$/i.test(k) && typeof v==='string')?.[1];
    const check=candidate && verificationFor(item,candidate);
    const status=candidate?.checkResult?.status;
    const problem=['warn','fail','error'].includes(status);
    const stream=candidate?.media.stream && !check;
    checks.hidden=!candidate || Boolean(item.question) || (!problem && !stream && check?.state!=='failed');
    if (checks.hidden) showChecks(false);
    checks.dataset.run=String(Boolean(stream));
    checks.textContent=stream?verifyLabel:t.checks+' · '+(t[status] || t.checkFailed);
    const issue=readOnly(item,candidate) ? t.lookOnly :
      check?.state==='failed' ? t.checkFailed :
      candidate && !item.question && !sourceValid(candidate.source) ? t.sourceIssue :
      candidate && check?.state==='unbound' ? t.bindingUnbound : '';
    const topic=item.reviewCycle?.focus || item.reviewRequest?.blocks || item.description ||
      metadata || item.question?.position || item.reviewRequest?.topic || '';
    const type=item.reviewRequest?.kind;
    const scope=readOnly(item,candidate) ? t.lookOnly : type ? t.actions[type] : !item.question ? t.noRequest : '';
    const tip=[...new Set([issue,focused && problem ? t.checkFailed : '',scope,topic].filter(Boolean))].join(' · ');
    brief.textContent=tip || (focused ? item.title || item.id : t.noRequest);
    brief.title=brief.textContent;
    brief.classList.toggle('has-warning',Boolean(issue || problem));
    if (focused) return;
    const values=queue.ordered.filter(matches);
    if (values.length!==navigation.length || values.some((i,n)=>i!==navigation[n])) {
      navigation=values;
      itemSelect.replaceChildren(...navigation.map((i,n)=>new Option(i.title || i.id,String(n))));
    }
    const at=navigation.indexOf(item);
    itemSelect.querySelector('option[value="-1"]')?.remove();
    if (at<0) {
      const excluded=new Option((item.title || item.id)+' · '+t.filterActive,'-1');
      excluded.disabled=true;
      itemSelect.prepend(excluded);
    }
    itemSelect.value=String(at);
    itemSelect.title=item.title || item.id;
    prior.disabled=at<=0;
    next.disabled=!navigation.length || at===navigation.length-1;
    const filtered=ui.filter.q || ['kind','group','status'].some(k=>ui.filter[k]!=='all');
    find('.quick-position').textContent=(filtered?t.filterActive+' · ':'')+(at<0?'–':at+1)+' / '+navigation.length;
    if (owner!==item) {
      owner=item;
      candidateSelect.replaceChildren(...item.candidates.map((c,n)=>new Option(
        label(c)+(readOnly(item,c)?' · '+t.lookOnly:''),String(n))));
    }
    candidateSelect.hidden=item.candidates.length<2;
    candidateSelect.value=String(item.candidates.indexOf(candidate));
    candidateSelect.title=candidate ? label(candidate) : '';
    const choices=item.candidates.filter(c=>c!==candidate && ['image','sprite'].includes(c.media.kind));
    alternate=choices.find(c=>c.id===ui.compareWith) || choices.find(c=>c.reviewPolicy==='reference') || choices[0];
    hold.hidden=!alternate || ui.reading || !['image','sprite'].includes(candidate?.media.kind);
    hold.title=alternate?t.holdReference+' · '+label(alternate):'';
  }
  function apply() {
    app.classList.toggle('simple-mode',simple);
    for (const option of switcher.querySelectorAll('button'))
      option.setAttribute('aria-pressed',String((option.dataset.level==='simple')===simple));
  }
  switcher.addEventListener('click',event=>{
    const option=event.target.closest('[data-level]');
    if (!option || simple===(option.dataset.level==='simple')) return;
    release(); showChecks(false);
    simple=option.dataset.level==='simple';
    try { localStorage.setItem(key,option.dataset.level); }
    catch { find('.view-storage').textContent=t.viewTemporary; }
    onToggle(simple,apply); sync();
    option.focus({preventScroll:true});
  });
  apply();
  return {get simple(){return simple;},get peeking(){return Boolean(press);},release,step,sync};
}
