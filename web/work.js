// Proofs are editorial selections. They never become training data.
const proofMarks=new Map()
function proofDesk(){
  const brief=key, seq=turn
  const items=state.images.map(r=>{
    const k=brief+'/'+r.id
    if(!proofMarks.has(k))proofMarks.set(k,{include:false,note:''})
    return {...r,mark:proofMarks.get(k)}
  })
  $('#main').innerHTML=intro('Client proofs','Choose designs, add direction and send a review sheet that works offline.')+`
    <section class="work"><div class="sheet">
    <div class="toolshelf"><label class="button upload">Import images<input type="file" multiple accept="image/jpeg,image/png"></label>
    <label>Shared family for variants<input id="familyName" maxlength="64" placeholder="Default to each filename"></label>
    <small>PNG or JPEG · 8 MB each · Up to 24 files per batch</small></div>
    <div class="hint">Imports go into this brief. ${window.cloud?'Everyone in this workspace can see selections and captions.':'Use a new brief for client work. Selections and captions reset on reload.'}</div></div>
    <div class="toolshelf"><button id="allProof">Select all</button><button id="noneProof">Clear picks</button>
    <small id="proofCount" role="status"></small><button id="makeProof" class="primary">Export client proof</button></div>
    <div class="proofgrid">${items.map(r=>`<div class="sheet">
    <button class="proofzoom" aria-label="Inspect ${esc(r.name)}" onclick="enlarge(${r.id})">${image(r.id)}</button>
    <label class="pick"><input type="checkbox" ${r.mark.include?'checked':''}>${esc(r.name)}</label>
    <textarea maxlength="500" rows="2" aria-label="Caption for ${esc(r.name)}" placeholder="What should the client look for?">${esc(r.mark.note)}</textarea></div>`).join('')}</div>
    <p class="hint">Includes brief name, selected previews, names and captions. Check for private details before sharing. Reviewer feedback downloads as text.</p></section>`
  const selected=()=>items.filter(r=>r.mark.include)
  const count=()=>{
    const n=selected().length
    $('#proofCount').textContent=n+' selected · choose 1–24'
    $('#makeProof').disabled=!n||n>24
  }
  const boxes=document.querySelectorAll('.pick input')
  boxes.forEach((el,i)=>el.onchange=()=>{items[i].mark.include=el.checked;count();window.cloud?.changed()})
  document.querySelectorAll('.proofgrid textarea').forEach((el,i)=>el.oninput=()=>{
    items[i].mark.note=el.value
    window.cloud?.changed()
  })
  const toggleAll=on=>{boxes.forEach((el,i)=>items[i].mark.include=el.checked=on);count();window.cloud?.changed()}
  $('#allProof').onclick=()=>toggleAll(true)
  $('#noneProof').onclick=()=>toggleAll(false)
  $('.upload input').onchange=async e=>{
    const files=[...e.target.files]
    if(files.length>24){notify('Choose at most 24 images.');return}
    const family=$('#familyName').value.trim(),errors=[]
    e.target.disabled=true
    for(const file of files){
      const form=new FormData()
      const name=file.name.replace(/\.(png|jpe?g)$/i,'').slice(0,80)
      form.set('name',name)
      form.set('family',family||name.slice(0,64))
      form.set('file',file)
      try{await api(brief+'/images',form)}catch(err){errors.push(file.name+' — '+err.message)}
    }
    if(seq!==turn)return
    fresh=false
    await navigate('proofs')
    notify('Imported '+(files.length-errors.length)+' of '+files.length+'. '+errors.slice(0,2).join(' '))
  }
  $('#makeProof').onclick=async()=>{
    const title=state.brief.name
    const picks=selected().map(r=>({name:r.name,src:url(r.id),note:r.mark.note}))
    const cards=[]
    $('.work').inert=true
    try{
      for(const [i,r] of picks.entries()){
        const img=new Image()
        img.src=r.src
        await img.decode()
        const canvas=document.createElement('canvas')
        const scale=Math.min(1,1440/Math.max(img.width,img.height))
        canvas.width=Math.max(1,Math.round(img.width*scale))
        canvas.height=Math.max(1,Math.round(img.height*scale))
        const ctx=canvas.getContext('2d')
        ctx.fillStyle='white'
        ctx.fillRect(0,0,canvas.width,canvas.height)
        ctx.drawImage(img,0,0,canvas.width,canvas.height)
        cards.push(`<article><img src="${canvas.toDataURL('image/jpeg',.9)}" alt="${esc(r.name)}">
          <h2>${i+1}. ${esc(r.name)}</h2><p>${esc(r.note)}</p>
          <label>Verdict <select><option>Pending</option><option>Approve</option><option>Revise</option><option>Pass</option></select></label>
          <textarea aria-label="Feedback on design ${i+1}" rows="3" placeholder="Requested changes"></textarea></article>`)
      }
      if(seq===turn) save('proof.html',proofPage(title,cards.join('')),'text/html')
    } finally {if(seq===turn)$('.work').inert=false}
  }
  count()
}
function proofPage(title,cards){
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${esc(title)} · Proofs</title><style>
  body{background:#161819;color:#f4f5ef;margin:4%;font:16px/1.5 system-ui;overflow-wrap:anywhere}
  main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(400px,100%),1fr));gap:32px}
  img{width:100%;height:clamp(240px,40vw,520px);object-fit:contain;background:#202224}
  p{white-space:pre-wrap}textarea,select,button{font:inherit;border:0;border-radius:6px;padding:10px}
  textarea{display:block;margin:12px 0;width:100%;box-sizing:border-box}
  button{background:#d1fc71;cursor:pointer}footer{position:sticky;bottom:0;background:#161819;padding:15px 0}
  </style><h1>${esc(title)}</h1><p>Choose a verdict for each design. Download your feedback and send the text file back before closing this page.</p>
  <main>${cards}</main><footer><button>Download feedback</button></footer>
  <script>
  document.querySelector('button').onclick=()=>{
    const lines=[document.querySelector('h1').textContent]
    for(const row of document.querySelectorAll('article')){
      lines.push(row.querySelector('h2').textContent+' — '+row.querySelector('select').value,row.querySelector('textarea').value)
    }
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([lines.join('\\n')],{type:'text/plain'}))
    link.download='feedback.txt'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),2000)
  }
  </script></html>`
}
