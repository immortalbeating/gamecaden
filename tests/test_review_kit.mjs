import test from 'node:test';
import assert from 'node:assert/strict';
import {sha256Hex,frameBounds,strayPixels,pixelStats,seamDelta,seamDeltaY,parsePalette,paletteMisses,normalStats,normalChecks,parseMarkup,placeholders,textChecks,modelChecks,audioStats,integrityCheck,spriteChecks,imageChecks,layerChecks,audioChecks,worstStatus,loudness,loopSeam,spectrum,videoChecks,tilemapChecks,filesCheck} from '../plugins/gamecaden/panels/review-kit/analysis.mjs';
import {pcmWavStats, checkCandidate} from '../plugins/gamecaden/panels/review-kit/media.mjs';

test('source PCM impulse survives analysis and resampled-only clipping cannot pass', () => {
  const wav = new ArrayBuffer(48), d = new DataView(wav), bytes = new Uint8Array(wav);
  const str = (pos, value) => [...value].forEach((c, i) => bytes[pos + i] = c.charCodeAt(0));
  str(0, 'RIFF'); d.setUint32(4, 40, true); str(8, 'WAVE'); str(12, 'fmt ');
  d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true);
  d.setUint32(24, 96000, true); d.setUint32(28, 192000, true); d.setUint16(32, 2, true); d.setUint16(34, 16, true);
  str(36, 'data'); d.setUint32(40, 4, true); d.setInt16(44, 32767, true);
  const source = pcmWavStats(wav);
  assert.equal(source.sampleRate, 96000); assert.equal(source.channels, 1); assert.equal(source.clipped, 1);
  assert.equal(audioChecks(source, {}, {scope: 'source PCM'}).find(c => c.id === 'clip').status, 'warn');
  const playback = audioStats([new Float32Array([0.4])], 44100);
  assert.equal(audioChecks(playback, {}, {scope: 'playback/resampled'}).find(c => c.id === 'clip').status, 'info');
});

test('embed checked file does not bind the independently loaded preview', async () => {
  const content = new TextEncoder().encode('preview');
  const digest = await sha256Hex(content);
  const url = `data:text/plain;base64,${Buffer.from(content).toString('base64')}`;
  const result = await checkCandidate('embed-test', {kind: 'embed', url, sha256: digest});
  assert.equal(result.checks[0].status, 'pass');
  assert.equal(result.verification.state, 'unbound');
  assert.equal(result.verification.files[0].actualSha256, digest);
  const mismatch = await checkCandidate('embed-mismatch', {kind: 'embed', url, sha256: '0'.repeat(64)});
  assert.equal(mismatch.verification.state, 'failed');
});

test('explicit refresh rereads changed bytes at the same URL', async () => {
  const original = globalThis.fetch;
  let body = 'first';
  globalThis.fetch = async () => new Response(body);
  try {
    const media = {kind: 'embed', url: 'https://example.test/preview'};
    const first = await checkCandidate('refresh-example', media);
    body = 'second';
    const cached = await checkCandidate('refresh-example', media);
    const fresh = await checkCandidate('refresh-example', media, {}, {refresh: true});
    assert.equal(cached.verification.files[0].actualSha256, first.verification.files[0].actualSha256);
    assert.equal(fresh.verification.files[0].actualSha256, await sha256Hex(new TextEncoder().encode('second')));
    assert.notEqual(fresh.verification.files[0].actualSha256, first.verification.files[0].actualSha256);
    assert.equal(fresh.verification.state, 'unbound');
  } finally { globalThis.fetch = original; }
});

test('tilemap applies nested group opacity to rendered layers', async () => {
  const {loadTilemap} = await import('../plugins/gamecaden/panels/review-kit/tilemap.mjs');
  const previous = globalThis.document, alphas = [];
  globalThis.document = {createElement: () => ({getContext: () => ({
    globalAlpha: 1, save() {}, restore() {}, translate() {}, rotate() {},
    fillRect() { alphas.push(this.globalAlpha); }, strokeRect() {}
  })})};
  try {
    const map = {width:1,height:1,tilewidth:16,tileheight:16,layers:[{type:'group',name:'g',opacity:0.5,layers:[{type:'objectgroup',name:'o',opacity:0.5,objects:[{x:0,y:0,width:5,height:5}]}]}]};
    const url = `data:application/json,${encodeURIComponent(JSON.stringify(map))}`;
    await loadTilemap(url);
    assert.deepEqual(alphas, [0.25]);
  } finally { globalThis.document = previous; }
});

const sine=(rate,seconds,freq,amp=1)=>Float32Array.from({length:Math.round(rate*seconds)},(_,i)=>amp*Math.sin(2*Math.PI*freq*i/rate));
const near=(actual,expected,tolerance,label)=>assert.ok(Math.abs(actual-expected)<=tolerance,`${label}: ${actual} not within ${tolerance} of ${expected}`);

test('loudness matches the BS.1770 997 Hz reference levels at 48 and 44.1 kHz',()=>{
  for(const rate of [48000,44100]){
    near(loudness([sine(rate,5,997)],rate),-3.01,0.02,`mono ${rate}`);
    near(loudness([sine(rate,5,997),sine(rate,5,997)],rate),0,0.02,`stereo ${rate}`);
    near(loudness([sine(rate,5,997,0.1)],rate),-23.01,0.02,`-20 dB ${rate}`);
  }
  assert.equal(loudness([new Float32Array(48000*2)],48000),-Infinity);
  assert.equal(loudness([new Float32Array(100)],48000),-Infinity);
});
test('audio loudness and loop checks only judge against declared targets',()=>{
  const stats={durationMs:1000,peakDb:-3,leadMs:0,clipped:0};
  const byIdOf=(spec,extra,id)=>audioChecks(stats,spec,extra).find(c=>c.id===id);
  assert.equal(byIdOf({},{lufs:-14},'loudness').status,'info');
  assert.equal(byIdOf({targetLufs:-16},{lufs:-14},'loudness').status,'pass');
  assert.equal(byIdOf({targetLufs:-16,lufsTolerance:1},{lufs:-14},'loudness').status,'warn');
  assert.equal(byIdOf({targetLufs:-16},{lufs:-Infinity},'loudness').status,'info');
  assert.equal(byIdOf({},{seam:{click:false,levelDb:1}},'loopSeam').status,'pass');
  assert.equal(byIdOf({},{seam:{click:true,levelDb:0}},'loopSeam').status,'warn');
  assert.equal(byIdOf({},{},'loopSeam'),undefined);
});
test('loopSeam finds a click at a cut loop point but not at a whole-cycle one',()=>{
  const whole=sine(48000,1,100);
  assert.equal(loopSeam([whole],48000).click,false);
  near(loopSeam([whole],48000).levelDb,0,0.1,'level');
  assert.equal(loopSeam([whole.slice(0,47900)],48000).click,true);
});
test('spectrum puts a full-scale sine at its bin near 0 dB',()=>{
  const rate=44100,size=4096,mags=spectrum(sine(rate,1,1000),0,size);
  let peak=0;for(let k=1;k<size/2;k++)if(mags[k]>mags[peak])peak=k;
  near(peak*rate/size,1000,rate/size,'peak frequency');
  near(mags[peak],0,1.5,'peak level');
});
test('video checks compare size and duration within one frame',()=>{
  const checks=videoChecks({width:64,height:48,fps:12,durationMs:2000},{width:64,height:48,durationMs:2050});
  assert.equal(byId(checks,'size').status,'pass');
  assert.equal(byId(checks,'videoDuration').status,'pass');
  assert.equal(byId(videoChecks({fps:12,durationMs:2000},{width:1,height:1,durationMs:2100}),'videoDuration').status,'warn');
  assert.equal(byId(videoChecks({},{width:1,height:1,durationMs:5}),'videoDuration').status,'info');
});
test('tilemap checks report orientation, invalid tiles, missing images, empty layers and undeclared files',()=>{
  const map={orientation:'orthogonal',width:4,height:3,tileWidth:16,tileHeight:16,layers:[{name:'ground',kind:'tile',tiles:12},{name:'unused',kind:'tile',tiles:0},{name:'spawns',kind:'object',tiles:0}],unknownGids:0,missingImages:[],undeclared:0};
  const checks=tilemapChecks(map);
  assert.deepEqual(['orientation','unknownTiles','missingImages','emptyLayers'].map(id=>byId(checks,id).status),['pass','pass','pass','warn']);
  assert.equal(byId(checks,'emptyLayers').value,'unused');
  assert.equal(byId(checks,'external'),undefined);
  const bad=tilemapChecks({...map,orientation:'isometric',unknownGids:2,missingImages:['a.png'],undeclared:1});
  assert.deepEqual(['orientation','unknownTiles','missingImages','external'].map(id=>byId(bad,id).status),['fail','fail','fail','warn']);
});
test('filesCheck fails on any mismatch and stays informational when a digest is missing',()=>{
  assert.equal(filesCheck([{label:'a',sha256:'AA'},{label:'b',sha256:'bb'}],['aa','bb']).status,'pass');
  assert.deepEqual([filesCheck([{label:'a',sha256:'aa'},{label:'b',sha256:'bb'}],['aa','cc']).status,filesCheck([{label:'a',sha256:'aa'},{label:'b',sha256:'bb'}],['aa','cc']).value],['fail','b']);
  assert.equal(filesCheck([{label:'a'}],['aa']).status,'info');
  assert.equal(filesCheck([],[]).status,'info');
});
test('model checks show undetermined external resources as unknown',()=>{
  const stats={triangles:2,vertices:4,meshes:1,materials:1,textures:0,external:null,clips:[],size:[1,1,1],min:[0,0,0],center:[0,0.5,0]};
  assert.deepEqual([byIdM(stats,'external').status,byIdM(stats,'external').value],['info','?']);
});
const byIdM=(stats,id)=>modelChecks(stats,{}).find(c=>c.id===id);

// RGBA sheet helper: paint(x, y, alpha[, rgb]) on a width×height transparent image.
const sheet=(width,height)=>{const data=new Uint8ClampedArray(width*height*4);return {width,height,data,paint(x,y,a,rgb=[200,100,50]){const i=(y*width+x)*4;data.set([...rgb,a],i);return this;}};};
const byId=(checks,id)=>checks.find(c=>c.id===id);

test('sha256Hex matches the standard test vector',async()=>{
  assert.equal(await sha256Hex(new TextEncoder().encode('abc')),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
});
test('frameBounds returns exclusive frame-relative bounds and respects the alpha threshold',()=>{
  const s=sheet(8,4).paint(5,1,255).paint(6,2,255).paint(4,3,10);
  assert.equal(frameBounds(s.data,8,0,0,4,4),null);
  assert.deepEqual(frameBounds(s.data,8,4,0,4,4),[0,1,3,4]);
  assert.deepEqual(frameBounds(s.data,8,4,0,4,4,16),[1,1,3,3]);
});
test('strayPixels counts only visible pixels beyond one pixel outside the bounds',()=>{
  const s=sheet(10,10).paint(4,4,255).paint(5,4,4).paint(9,9,4);
  const bounds=frameBounds(s.data,10,0,0,10,10,16);
  assert.deepEqual(bounds,[4,4,5,5]);
  assert.equal(strayPixels(s.data,10,0,0,10,10,bounds),1);
  assert.equal(strayPixels(sheet(4,4).data,4,0,0,4,4,null),0);
});
test('pixelStats separates opaque, semi-transparent and transparent pixels',()=>{
  const s=sheet(3,1).paint(0,0,255).paint(1,0,128);
  assert.deepEqual(pixelStats(s.data),{semi:1,opaque:1,transparent:1,colors:2,colorsCapped:false});
});
test('seamDelta is zero for matching edge columns',()=>{
  const s=sheet(3,2).paint(0,0,255).paint(2,0,255).paint(0,1,255,[0,0,0]).paint(2,1,255,[0,0,0]);
  assert.equal(seamDelta(s.data,3,2),0);
  s.paint(2,1,255,[40,0,0]);
  assert.equal(seamDelta(s.data,3,2),5);
});
test('spriteChecks reports grid, empty frames, declared bounds, stray pixels and the worst foot frame',()=>{
  const s=sheet(8,4);
  s.paint(1,0,255).paint(1,3,255);      // F1 spans rows 0-3, foot row 3
  s.paint(5,0,255).paint(5,1,255);      // F2 lifted: lowest visible row 1
  s.paint(7,3,5);                       // faint pixel far from F2 body
  const media={kind:'sprite',width:8,height:4,frameWidth:4,frameHeight:4,frameCount:2,pivot:[2,3],frameBounds:[[1,0,2,4],[1,0,2,4]]};
  const {checks,frames}=spriteChecks(media,s,{alphaThreshold:16,footTolerance:1});
  assert.deepEqual(frames,[[1,0,2,4],[1,0,2,2]]);
  assert.equal(byId(checks,'grid').status,'pass');
  assert.equal(byId(checks,'empty').status,'pass');
  assert.deepEqual([byId(checks,'bounds').status,byId(checks,'bounds').value],['warn','F2']);
  assert.deepEqual([byId(checks,'foot').status,byId(checks,'foot').value],['warn','F2 -2px']);
  assert.equal(byId(checks,'stray').status,'info');
  assert.match(byId(checks,'stray').value,/^1px · F2$/);
  assert.equal(byId(spriteChecks(media,s,{alphaThreshold:16,allowStray:false}).checks,'stray').status,'warn');
  assert.equal(byId(spriteChecks(media,s).checks,'stray'),undefined);
});
test('spriteChecks stops at a grid that cannot hold the declared frames',()=>{
  const {checks,frames}=spriteChecks({kind:'sprite',frameWidth:3,frameHeight:4,frameCount:3},sheet(8,4));
  assert.equal(byId(checks,'grid').status,'fail');
  assert.deepEqual(frames,[]);
});
test('imageChecks flags size mismatches and fully transparent images',()=>{
  const {checks}=imageChecks({kind:'image',width:4,height:4},sheet(4,2));
  assert.equal(byId(checks,'size').status,'fail');
  assert.equal(byId(checks,'empty').status,'fail');
});
test('layerChecks warns on seams only when the layer must tile',()=>{
  const a=sheet(2,1).paint(0,0,255),b=sheet(2,1);
  const layers=[{id:'far'},{id:'near'}];
  assert.equal(byId(layerChecks(layers,[a,b]).checks,'seam').status,'info');
  assert.equal(byId(layerChecks(layers,[a,b],{tileX:true,seamTolerance:8}).checks,'seam').status,'warn');
  assert.equal(byId(layerChecks(layers,[a,sheet(3,1)]).checks,'layerSize').status,'warn');
});
test('audioStats measures leading silence, peak and clipping',()=>{
  const rate=1000,samples=new Float32Array(100);
  samples[40]=0.5;samples[60]=1;
  const stats=audioStats([samples],rate);
  assert.equal(stats.durationMs,100);
  assert.equal(stats.leadMs,40);
  assert.equal(stats.tailMs,39);
  assert.equal(stats.clipped,1);
  const checks=audioChecks(stats,{maxLeadMs:30});
  assert.equal(byId(checks,'lead').status,'warn');
  assert.equal(byId(checks,'peak').status,'warn');
  assert.equal(byId(audioChecks(stats,{maxLeadMs:null}),'lead').status,'info');
});
test('integrity and aggregate statuses keep missing digests informational',()=>{
  assert.equal(integrityCheck('ABC','abc').status,'pass');
  assert.equal(integrityCheck('abc','abd').status,'fail');
  assert.equal(integrityCheck(undefined,'abc').status,'info');
  assert.equal(worstStatus([{status:'info'},{status:'pass'}]),'pass');
  assert.equal(worstStatus([{status:'pass'},{status:'warn'},{status:'fail'}]),'fail');
});
test('tile checks measure both seams and nine-slice margins',()=>{
  const s=sheet(4,4);
  for(let x=0;x<4;x++) s.paint(x,0,255,[0,0,0]);
  for(let x=0;x<4;x++) s.paint(x,3,255,[0,0,0]);
  assert.equal(seamDeltaY(s.data,4,4),0);
  s.paint(1,3,255,[80,0,0]);
  assert.equal(seamDeltaY(s.data,4,4),5);
  const {checks}=imageChecks({kind:'image',slice:[1,1,1,1]},s,{tileX:true,tileY:true,seamTolerance:4});
  assert.equal(byId(checks,'seam').status,'warn');
  assert.match(byId(checks,'seam').value,/Y 5/);
  assert.equal(byId(checks,'slice').status,'pass');
  assert.equal(byId(imageChecks({kind:'image',slice:[2,0,2,0]},s).checks,'slice').status,'fail');
});
test('palette parsing ignores invalid entries and counts off-palette visible pixels',()=>{
  const palette=parsePalette(['#000000','ff0000','bad','#00ff0']);
  assert.deepEqual([...palette],[0,0xff0000]);
  const s=sheet(3,1).paint(0,0,255,[0,0,0]).paint(1,0,255,[255,0,1]);
  assert.equal(paletteMisses(s.data,palette),1);
  assert.equal(byId(imageChecks({kind:'image'},s,{palette:['#000000']}).checks,'palette').value,'1px');
});
test('normal map checks flag size mismatches, unnormalised and back-facing texels',()=>{
  const flat=sheet(2,2);for(let y=0;y<2;y++)for(let x=0;x<2;x++)flat.paint(x,y,255,[128,128,255]);
  const stats=normalStats(flat.data);
  assert.ok(Math.abs(stats.meanLength-1)<0.01);
  assert.equal(stats.backFacing,0);
  const checks=normalChecks(sheet(4,4),flat);
  assert.equal(byId(checks,'normalSize').status,'fail');
  const back=sheet(2,2);for(let y=0;y<2;y++)for(let x=0;x<2;x++)back.paint(x,y,255,[128,128,0]);
  assert.equal(byId(normalChecks(back,back),'normalBack').status,'warn');
});
test('parseMarkup reports unknown, unopened, misnested and unclosed tags',()=>{
  assert.deepEqual(parseMarkup('[b]a[/b] [color=#fff]b[/color]','bbcode').errors,[]);
  assert.deepEqual(parseMarkup('[b]a','bbcode').errors,['unclosed b']);
  assert.deepEqual(parseMarkup('a[/i]','bbcode').errors,['unopened [/i]']);
  assert.deepEqual(parseMarkup('<b><i>x</b></i>','tmp').errors,['misnested </b>','unclosed b']);
  assert.equal(parseMarkup('[zap]x','bbcode').plain,'[zap]x');
  assert.equal(parseMarkup('<b>hi</b>','none').plain,'<b>hi</b>');
});
test('textChecks compares placeholders with the first language and reports layout results',()=>{
  assert.deepEqual(placeholders('Hi {name}, %s and {0} {name}'),['%s','{0}','{name}']);
  const media={markup:'bbcode',maxChars:5,maxLines:1,languages:{zh:'你好{name}',en:'Hello [b]there'}};
  const checks=textChecks(media,{zh:{overflow:false,lines:1},en:{overflow:true,lines:2}});
  const of=(id,lang)=>checks.find(c=>c.id===id&&c.value.startsWith(lang));
  assert.equal(of('markup','en').status,'fail');
  assert.equal(of('placeholders','en').status,'warn');
  assert.match(of('placeholders','en').value,/-\{name\}/);
  assert.equal(of('chars','en').status,'warn');
  assert.equal(of('fit','zh').status,'pass');
  assert.equal(of('fit','en').status,'fail');
});
test('modelChecks applies budgets and the grounding tolerance',()=>{
  const stats={triangles:12,vertices:24,meshes:1,materials:1,textures:0,clips:[],size:[1,1,1],min:[-0.5,0.2,-0.5],center:[0,0.7,0]};
  const checks=modelChecks(stats,{triangles:10,materials:2});
  assert.equal(byId(checks,'triangles').status,'warn');
  assert.equal(byId(checks,'materials').status,'pass');
  assert.equal(byId(checks,'textures').status,'info');
  assert.equal(byId(checks,'ground').status,'warn');
  assert.equal(byId(modelChecks({...stats,min:[0,0.005,0]},{}),'ground').status,'pass');
  assert.equal(byId(modelChecks(stats,{},{groundTolerance:0.5}),'ground').status,'pass');
});
test('declared bounds only pass when every non-empty frame was compared',()=>{
  const s=sheet(8,4).paint(1,1,255).paint(5,1,255);
  const media={kind:'sprite',width:8,height:4,frameWidth:4,frameHeight:4,frameCount:2};
  const bounds=list=>byId(spriteChecks({...media,frameBounds:list},s).checks,'bounds');
  assert.deepEqual([bounds([[1,1,2,2],[1,1,2,2]]).status,bounds([[1,1,2,2],[1,1,2,2]]).value],['pass','±1px · 2/2F']);
  assert.equal(bounds([[1,1,2,2]]).status,'info');
  assert.equal(bounds([]).status,'info');
});
test('model budgets treat zero as a limit and external resources as uncovered by the digest',()=>{
  const stats={triangles:2,vertices:4,meshes:1,materials:1,textures:1,external:2,clips:[],size:[1,1,1],min:[0,0,0],center:[0,0.5,0]};
  const checks=modelChecks(stats,{textures:0});
  assert.equal(byId(checks,'textures').status,'warn');
  assert.equal(byId(checks,'textures').expected,'≤ 0');
  assert.equal(byId(checks,'external').status,'warn');
  assert.equal(byId(modelChecks({...stats,external:0},{}),'external'),undefined);
});
test('color counting reaches past the budget instead of stopping at a fixed cap',()=>{
  const n=65537,data=new Uint8ClampedArray(n*4);
  for(let i=0;i<n;i++) data.set([i&255,(i>>8)&255,i>>16,255],i*4);
  assert.equal(pixelStats(data).colorsCapped,true);
  assert.equal(byId(imageChecks({kind:'image'},{width:n,height:1,data},{maxColors:65536}).checks,'colors').status,'warn');
});
test('text layout never passes when unmeasured or measured with a fallback font',()=>{
  const media={languages:{en:'Hi'},maxLines:1};
  assert.equal(byId(textChecks(media,{}),'fit').status,'info');
  assert.equal(byId(textChecks(media,{en:{lines:1,overflow:false,fontFailed:true}}),'fit').status,'warn');
  assert.equal(byId(textChecks(media,{en:{lines:2,overflow:false,fontFailed:true}}),'fit').status,'fail');
  assert.equal(byId(textChecks(media,{en:{lines:1,overflow:false}}),'fit').status,'pass');
});
