let key=1, briefs, page='compare', state, pair, fresh=false, selected=[], turn=0
const tabs=[['compare','Compare'],['gallery','Shortlist'],['lessons','History'],['blind','Blind review'],['proofs','Proofs']]
const asset=id=>state.images.find(x=>x.id===id)
const url=id=>window.demo?window.demo.src(key,id):`/api/${key}/images/${id}`
const image=id=>`<img src="${url(id)}" alt="${esc(asset(id).name)}">`
async function navigate(to,ids=null,restore=null) {
  const seq=++turn
  $('#toast').hidden=true
  $('#main').inert=true
  try {
    await loadPage(seq,to,ids,restore)
  } finally {
    if(seq===turn) $('#main').inert=false
  }
}
async function loadPage(seq,to,ids,restore){
  page=to
  selected=[]
  header(tabs,page,btn('Add image','addImage()','dark','plus'))
  const [b,s] = await Promise.all([api('briefs'), api(key+'/gallery')])
  if (seq!==turn) return
  briefs=b; state=s
  const resumed=page==='compare'&&restore&&state.images.length>=2&&demo.resume(key,restore.pair)
  if (page==='compare' && state.images.length>=2) {
    const p=resumed||await api(key+'/pairs',ids)
    if (seq!==turn) return
    pair=p
  }
  await render()
  if(seq===turn&&resumed&&restore.teach)$('#teach').checked=true
}
function intro(title,sub){
  return `<div class="intro"><div><h1>${title}</h1><p class="sub">${sub}</p></div>
    <div class="row scope"><div class="line picker">${icon('folder',18)}<select aria-label="Design brief" onchange="switchBrief(this.value)">${options(briefs,key)}<option value="new">＋ New brief</option></select></div>
    ${btn('Brief notes','editNote()','notes','notes')}</div></div>
    ${state.brief.note?`<details class="notice"><summary>${esc(state.brief.name)} · Decision attached</summary><p>${esc(state.brief.note)}</p></details>`:''}`
}
function switchBrief(v){
  if(v==='new'){
    $('.picker select').value=key
    modal('Create a brief','<label>Brief name<input required name="name" maxlength="60"></label>','Create brief',async form=>{
      fresh=false
      key=(await api('briefs',{name:form.get('name')})).id
      await navigate('compare')
    })
  } else { key=+v; fresh=false; navigate(page) }
}
function editNote(){
  modal('Brief notes',`<label>Attach a Tradeoff Lab decision<input type="file" accept=".json" onchange="attach(this)"></label>
    <label>Direction for this brief<textarea id="note" name="note" rows="7" maxlength="2000">${esc(state.brief.note)}</textarea></label><small>Text is for your reference. Only taught comparisons change rankings.</small>`,'Save notes',async form=>{
      await api(key+'/note',{note:form.get('note')})
      state.brief.note=form.get('note')
      render()
    })
}
async function attach(input){
  if(!input.files.length) return
  const p=await readPacket(input,'choice')
  if(!['selected','context','rationale'].every(k=>typeof p[k]==='string')) throw Error('Use a Tradeoff Lab export.')
  $('#note').value=`${p.selected} · ${p.context}\n${p.rationale}\n${p.reference||''}`.slice(0,2000)
}
function addImage(){
  modal('Add an image',`<label>Design name<input required name="name" maxlength="80"></label>
    <label>Design family<input required name="family" maxlength="64" placeholder="e.g. Grid studies"></label>
    <small>Use one family name for variants of the same concept.</small>
    <label>PNG or JPEG · up to 8 MB<input type="file" name="file" accept="image/png,image/jpeg" required></label>`,'Add to brief',async form=>{
      await api(key+'/images',form)
      fresh=false
      await navigate('gallery')
    })
}
function render(){
  if(page==='proofs')return proofDesk()
  if(page==='blind') return assessments()
  if (page==='compare') compare()
  if (page==='gallery') gallery()
  if (page==='lessons') lessons()
}
function card(id,letter){
  const r=asset(id)
  return `<div class="frame"><button class="art box" onclick="choose('${letter}')" aria-label="Choose ${letter} · ${esc(r.name)}">
    <span class="canvas">${image(id)}</span>
    <span class="row spread wide caption"><span class="line"><span class="key">${letter}</span>${esc(r.name)}</span>
      <span class="pick">Choose ${letter} ${icon('next',16)}</span></span></button>
    <button type="button" class="zoom square" aria-label="Enlarge ${letter}" onclick="enlarge(${id})">${icon('expand',18)}</button></div>`
}
function enlarge(id){
  modal(esc(asset(id).name),image(id),'Done',async()=>{})
  $('dialog').className='viewer'
}
function guidance(){
  const n=state.lessons
  return `<div class="row spread guidance"><span class="row"><b>${n} ${n===1?'lesson':'lessons'}</b>
    <span class="dots">${Array.from({length:state.minimum},(_,i)=>`<i class="${i<n?'on':''}"></i>`).join('')}</span>
    <small>${n<state.minimum?`Teach ${state.minimum-n} more for an initial ranking`:'Preference direction active'}</small></span>
    ${btn('View shortlist',"navigate('gallery')",'ghost small','grid')}</div>`
}
function compare(){
  const head=intro('Which fits the brief?',`Pick the better fit for <b>${esc(state.brief.name)}</b>. Positions are randomized.`)
  if(state.images.length<2){
    $('#main').innerHTML=head+'<div class="box empty"><h2>Start with two designs</h2><p>Add at least two images to compare them.</p></div>'
    return
  }
  $('#main').innerHTML=head+`<div class="grid pair">${card(pair.a,'A')}${card(pair.b,'B')}</div>
    <div class="row spread controls"><label class="row teach"><input type="checkbox" id="teach">Teach this choice</label>
    <div class="row">${btn('Tie <kbd>T</kbd>',"choose('tie')",'','minus')+btn('Skip <kbd>S</kbd>',"choose('skip')",'','next')}</div></div>${guidance()}`
}
async function choose(choice) {
  const seq=turn
  const teach=$('#teach').checked && ['A','B'].includes(choice)
  document.querySelectorAll('.art,.controls button').forEach(el=>el.disabled=true)
  try{
    await api(`${key}/pairs/${pair.id}`,{choice,teach})
    if(seq!==turn) return
    await navigate('compare')
    if(key!==state.brief.id) return
    notify(teach?'Lesson saved.':'Response saved without training.')
  } finally {document.querySelectorAll('.art,.controls button').forEach(el=>el.disabled=false)}
}
function ranked(){
  return state.images.filter(r=>!fresh||!r.seen)
}
function pendingCard(){
  if (!state.pending_pairs?.length) return ''
  return `<details class="box pending top"><summary>${state.pending_pairs.length} close decisions · gap under ${state.margin.toFixed(2)}</summary><div class="stack">
    <small>Compare both designs together or record a tie. Ties leave all scores unchanged.</small>
    ${state.pending_pairs.map(p=>`<div class="row spread"><div class="row"><div class="mini">${image(p.a)}${image(p.b)}</div>
      <div><b>${esc(p.a_name)} / ${esc(p.b_name)}</b><br><small>${p.a_score.toFixed(2)} vs ${p.b_score.toFixed(2)} · gap ${p.gap.toFixed(2)}</small></div></div>
      <div class="row">${btn('Compare pair',`navigate('compare',[${p.a},${p.b}])`,'small','swap')}${btn('Keep as tie',`keepTie(${p.a},${p.b})`,'small ghost','minus')}</div></div>`).join('')}</div></details>`
}
async function keepTie(a,b){
  const seq=turn
  const p=await api(key+'/pairs',[a,b])
  if(seq!==turn) return
  await api(`${key}/pairs/${p.id}`,{choice:'tie',teach:false})
  await navigate('gallery')
  notify('Marked as a tie. All scores stayed unchanged.')
}
async function switchEncoder(version){
  const seq=turn
  await api(key+'/encoder',{version})
  if(seq===turn) await navigate('gallery')
}
function gallery(){
  const rows=ranked()
  $('#main').innerHTML=intro('Your shortlist','Compare scores within this brief or select two designs to review.')+
   `<div class="row spread tools"><select aria-label="Image encoder" onchange="switchEncoder(this.value)"><option value="grid-edges-v1">Grid & edges</option><option value="layout-pca-v1" ${state.encoder==="layout-pca-v1"?"selected":""}>Learned layout</option></select><label class="row"><input type="checkbox" ${fresh?'checked':''} onchange="fresh=this.checked;selected=[];gallery()">Untaught images only</label>
   <div class="row">${btn('Compare selected','reviewSelected()','','swap')+btn('Export top three','exportTop()','primary','download')}</div></div>
   ${state.lessons < state.minimum ? `<div class="notice">${state.lessons?'Provisional order':'Library order'} · Teach ${state.minimum-state.lessons} more choices for an initial ranking.</div>`:
   `<p class="sub">A gap under ${state.margin.toFixed(2)} is too close to call. Higher scores indicate a stronger match.</p>`}
   ${pendingCard()}
   <div class="gallery top">${rows.map((r,i)=>`<div class="box tile"><label class="thumb" for="select-${r.id}">${image(r.id)}
      </label>
      <div class="row spread details"><div class="line titleRow">
      <input id="select-${r.id}" type="checkbox" aria-label="Select ${esc(r.name)}" onchange="toggle(${r.id},this)" ${selected.includes(r.id)?'checked':''}><div><h3>${state.lessons?String(i+1).padStart(2,'0')+' · ':''}${esc(r.name)}</h3>
      <small>Family ${esc(r.family)}${r.seen?' · Taught':''}</small></div></div>
      <div class="row">${r.score===null?'':`<span class="tag">${r.score.toFixed(2)}${r.close?' · Close':''}</span>`}
      <button class="ghost square" aria-label="Enlarge ${esc(r.name)}" onclick="enlarge(${r.id})">${icon('expand',16)}</button>
      ${btn('',`removeImage(${r.id})`,'ghost square','trash').replace('<button ','<button aria-label="Remove image" ')}</div></div></div>`).join('')}</div>
    ${rows.length?'':'<div class="empty">No matching designs. Try adding new images.</div>'}`
}
function toggle(id,box){
  if (box.checked && selected.length>=2) { box.checked=false; return notify('Select two designs at a time.') }
  selected=box.checked?[...selected,id]:selected.filter(x=>x!==id)
}
function reviewSelected(){
  if(selected.length!==2) return notify('Select two designs first.')
  navigate('compare',selected)
}
async function exportTop(){
  const seq=turn
  const rows=ranked().slice(0,3)
  if (!rows.length||state.lessons<state.minimum) return notify('Teach three lessons and include at least one image first.')
  const items=await Promise.all(rows.map(async r=>{
    const blob=await (await fetch(url(r.id))).blob()
    const uri=await new Promise((resolve,reject)=>{
      const reader=new FileReader()
      reader.onload=()=>resolve(reader.result)
      reader.onerror=reject
      reader.readAsDataURL(blob)
    })
    return `<figure><img src="${uri}" alt="${esc(r.name)}"><figcaption>${esc(r.name)} · ${r.score.toFixed(2)}${r.close?' · Close':''}</figcaption></figure>`
  }))
  if(seq!==turn) return
  save('shortlist.html',`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Design Pick</title><style>body{max-width:920px;margin:5% auto;padding:0 5%;font:18px Arial;color:#242321}figure{margin:32px 0;break-inside:avoid}img{width:100%;display:block;margin-bottom:10px}</style><h1>${esc(state.brief.name)}</h1><p>Design Pick · ${state.lessons} lessons · Higher scores indicate a stronger fit. Close results need review.</p>${items.join('')}`,'text/html')
}
async function removeImage(id){
  if (!confirm('Remove this image and its cached features? All comparisons containing it will also be removed.')) return
  await api(`${key}/images/${id}`,undefined,'DELETE')
  navigate('gallery')
}
function lessons(){
  $('#main').innerHTML=intro('Review history','Withdrawing a lesson keeps your original response in the journal.')+
    `<div class="stack">${state.reviews.map(r=>`<div class="box entry row spread"><div class="row">
     <div class="mini">${image(r.a)}${image(r.b)}</div>
     <div><h3>${esc(asset(r.a).name)} / ${esc(asset(r.b).name)}</h3>
     <small>${date(r.shown)} · ${['A','B'].includes(r.choice)?'Chose '+esc(asset(r[r.choice.toLowerCase()]).name):r.choice} · ${esc(r.encoder)} · Forecast ${['A','B'].includes(r.forecast)?esc(asset(r[r.forecast.toLowerCase()]).name):esc(r.forecast)}</small></div></div>
     ${r.taught?btn('Withdraw lesson',`forget(${r.id})`,'small','undo'):'<span class="tag gray">No active lesson</span>'}</div>`).join('')||'<div class="box empty"><h2>No reviews yet</h2><p>Choose a pair to start exploring your preferences.</p></div>'}</div>`
}
async function forget(id){
  await api(`${key}/lessons/${id}`,undefined,'DELETE')
  await navigate('lessons')
  notify('Lesson withdrawn. The shortlist has been recalculated.')
}
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.repeat||$('dialog').open||$('#main').inert||
      e.target.matches('input:not([type=checkbox]),textarea,select,[contenteditable]')||page!=='compare'||!$('.art')||$('.art').disabled) return
  const choice={a:'A',b:'B',t:'tie',s:'skip'}[e.key.toLowerCase()]
  if(choice){e.preventDefault();choose(choice)}
})
page=location.hash==='#proofs'?'proofs':'compare'
if(window.cloud){
  window.cloud.register({
    read:demo.read,
    write:demo.write,
    refresh:async()=>{
      const restore=page==='compare'&&pair&&$('#teach')?{pair,teach:$('#teach').checked}:null
      if(!(await api('briefs')).some(b=>b.id===key))key=1
      await navigate(page,null,restore)
    }
  })
}else navigate(page)
