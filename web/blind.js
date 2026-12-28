async function assessments(){
  const seq=turn
  const {available,results}=await api(key+'/assessments')
  if(seq!==turn) return
  const ready=state.lessons>=state.minimum && available>=4 && available<=64
  const hits=results.filter(r=>r.hit).length
  $('#main').innerHTML=intro('Blind review','Collect an independent ranking without sharing scores or filenames.')+
    `<div class="grid"><section class="box pad stack"><h2>Prepare a sheet</h2>
    <p>${available} designs from families never used for lessons. A sheet needs 4–64 designs and at least three lessons.</p>
    <small>Only share artwork you have permission to send. Text inside images remains visible.</small>
    <button class="primary" onclick="exportBlind(this)" ${ready?'':'disabled'}>${icon('download')} Export blind sheet</button></section>
    <section class="box pad stack"><h2>Import a ranking</h2>
    <p>${window.demo&&!window.cloud?'Keep this tab open until import. Reloading clears the sheet. ':''}Ask the reviewer to open the HTML file, select every design in order and return the downloaded JSON.</p>
    <label>Ordered IDs<input type="file" accept=".json" onchange="importOrder(this)"></label></section></div>
    <section class="box pad top stack"><h2>Client favorites</h2>
    <p>${results.length?hits+' of '+results.length+' in the top three ('+pct(hits,results.length)+').':'No completed reviews for this brief.'}</p>
    ${results.map(r=>`<div class="row spread"><span>${date(r.created)} · ${esc(r.encoder)}</span><b>${r.hit?'In top three':'Outside top three'}</b></div>`).join('')}
    <small>Based on rankings at export. These responses never teach the model.</small></section>`
}

async function exportBlind(button){
  const seq=turn
  button.disabled=true
  try {
    const entries=await api(key+'/assessments',{})
    const cards=[]
    for(const item of entries){
      if(seq!==turn) return
      const im=new Image()
      im.src=url(item.image)
      await im.decode()
      // Re-encode the preview without filenames, EXIF or original metadata.
      const canvas=document.createElement('canvas')
      const scale=Math.min(1,1200/Math.max(im.naturalWidth,im.naturalHeight))
      canvas.width=Math.max(1,Math.round(im.naturalWidth*scale))
      canvas.height=Math.max(1,Math.round(im.naturalHeight*scale))
      const ctx=canvas.getContext('2d')
      ctx.fillStyle='white'
      ctx.fillRect(0,0,canvas.width,canvas.height)
      ctx.drawImage(im,0,0,canvas.width,canvas.height)
      cards.push(`<button data-id="${item.code}"><img alt="Design ${item.code}" src="${canvas.toDataURL('image/jpeg',.92)}"><span>${item.code}</span> <b></b></button>`)
    }
    if(seq===turn) save('review.html',reviewPage(cards.join('')),'text/html')
  } finally { button.disabled=false }
}

function reviewPage(cards){
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Design review</title><style>body{font:16px system-ui;margin:4%;color:#212222}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:20px}button{background:white;border:1px solid #aaa;padding:12px;cursor:pointer;font:inherit;border-radius:9px}img{width:100%;height:240px;object-fit:contain;display:block;margin-bottom:10px}button:has(b:not(:empty)){background:#e2eed9;border-color:#324a2a}footer{position:sticky;bottom:0;background:white;padding:15px 0;display:flex;gap:10px;flex-wrap:wrap}#send{background:#202221;color:white}#send:disabled{opacity:.5}</style>
  <h1>Choose your favorites</h1><p>Select every design from first to last. Send the downloaded JSON to the designer. Only the ordered IDs are included.</p>
  <main>${cards}</main><footer><button id="undo">Undo last</button><button id="send" disabled>Download ranking</button><p id="count" role="status"></p></footer>
  <script>
  const all=[...document.querySelectorAll('main button')], order=[]
  const send=document.querySelector('#send'), undo=document.querySelector('#undo')
  function update(){
    send.disabled=order.length!==all.length
    undo.disabled=!order.length
    document.querySelector('#count').textContent=order.length+' / '+all.length+' selected'
  }
  for(const card of all) card.onclick=()=>{
    order.push(card)
    card.disabled=true
    card.querySelector('b').textContent='#'+order.length
    update()
  }
  undo.onclick=()=>{
    const last=order.pop()
    last.disabled=false
    last.querySelector('b').textContent=''
    update()
  }
  send.onclick=()=>{
    const link=document.createElement('a')
    link.download='ranking.json'
    link.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(order.map(b=>b.dataset.id)))
    link.click()
  }
  update()
  </script></html>`
}

async function importOrder(input){
  const file=input.files[0], seq=turn
  if(!file) return
  input.value=''
  if(file.size>5000) throw Error('Choose a ranking JSON file.')
  const order=JSON.parse(await file.text())
  if(seq!==turn) return
  if(!Array.isArray(order)||!order.every(id=>typeof id==='string' && /^[a-f0-9]{12}$/.test(id)))
    throw Error('Choose the ordered IDs from the review sheet.')
  await api(key+'/assessments/return',order)
  if(seq===turn) await assessments()
}
