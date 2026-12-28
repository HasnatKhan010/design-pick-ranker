// In-memory adapter. The sample vectors are computed by the Python release encoders.
const demo = (() => {
  let imageId=0, reviewId=0
  const library=['Client decks','Event posters'].map((name,i)=>({
    id:i+1,name,note:'',encoder:fixtures.grid,exposed:new Set(),sheets:[],reviews:[],
    items:fixtures.items.map(r=>({...r,id:++imageId}))
  }))
  const check=(ok,message)=>{if(!ok) throw Error(message)}
  const info=({id,name,note,encoder})=>({id,name,note,encoder})
  const pairId=(a,b)=>[a,b].sort((x,y)=>x-y).join('-')
  const random=n=>Math.floor(Math.random()*n)
  const now=()=>new Date().toISOString()
  const get=id=>library.find(b=>b.id===id)
  const src=(id,image)=>get(id).items.find(r=>r.id===image).src
  const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0)

  function gallery(b){
    const reviews=b.reviews.filter(r=>r.choice)
    const taught=reviews.filter(r=>r.taught)
    const vector=id=>b.items.find(r=>r.id===id)[b.encoder===fixtures.grid?'grid':'pca']
    const seen=new Set(taught.flatMap(r=>[r.a,r.b]))
    let direction
    if(taught.length){
      const d=vector(taught[0].a).map(()=>0)
      for(const r of taught){
        const x=vector(r.a),y=vector(r.b)
        x.forEach((v,i)=>d[i]+=(v-y[i])*(r.choice==='A'?1:-1))
      }
      const norm=Math.sqrt(dot(d,d))
      direction=d.map(x=>norm/taught.length>1e-7?x/norm:0)
    }
    const images=b.items.map(({id,name,family})=>({id,name,family,seen:seen.has(id),
      score:direction?dot(vector(id),direction):null})).sort((x,y)=>y.score-x.score)
    const margin=fixtures.margins[b.encoder], pending_pairs=[]
    const done=new Set(reviews.filter(r=>r.taught||r.choice==='tie').map(r=>pairId(r.a,r.b)))
    images.forEach((x,i)=>{
      x.close=!!direction && [images[i-1],images[i+1]].some(y=>y && Math.abs(x.score-y.score)<margin)
      const y=images[i+1]
      if(!y || taught.length<fixtures.minimum || done.has(pairId(x.id,y.id))) return
      const gap=Math.abs(x.score-y.score)
      if(gap<margin) pending_pairs.push({a:x.id,b:y.id,a_name:x.name,b_name:y.name,a_score:x.score,b_score:y.score,gap})
    })
    return {brief:info(b),images,reviews:structuredClone(reviews),lessons:taught.length,minimum:fixtures.minimum,
      margin,encoder:b.encoder,pending_pairs}
  }

  function present(b,ids){
    const {images,reviews,lessons,minimum,margin}=gallery(b)
    check(images.length>=2,'Add two designs first.')
    let pair
    if(ids){
      pair=ids.map(id=>images.find(x=>x.id===id))
      check(pair.every(Boolean)&&pair[0]!==pair[1],'Choose two designs from this brief.')
    }else{
      const done=new Set(reviews.map(r=>pairId(r.a,r.b)))
      const all=images.flatMap((x,i)=>images.slice(i+1).map(y=>[x,y]))
      const unused=all.filter(([x,y])=>!done.has(pairId(x.id,y.id)))
      const pool=unused.length?unused:all
      const gap=([x,y])=>Math.abs(x.score-y.score)
      pair=!reviews.length?pool[0]:!lessons?pool[random(pool.length)]:pool.reduce((x,y)=>gap(x)<=gap(y)?x:y)
    }
    const [x,y]=random(2)?pair:pair.slice().reverse()
    const gap=x.score-y.score
    const result={id:++reviewId,a:x.id,b:y.id}
    b.reviews.unshift({...result,shown:now(),encoder:b.encoder,taught:false,choice:null,
      forecast:lessons<minimum?'warming up':Math.abs(gap)<margin?'too close':gap>0?'A':'B'})
    return result
  }

  function assess(b,body,submit){
    const state=gallery(b)
    const ids=state.images.filter(r=>!b.exposed.has(r.family.toLowerCase())).map(r=>r.id)
    if(!body) return {available:ids.length,results:b.sheets.filter(s=>s.order).map(({created,encoder,hit})=>({created,encoder,hit}))}
    if(submit){
      const s=b.sheets.find(s=>!s.order && s.codes.length===body.length && s.codes.every(c=>body.includes(c)))
      check(s && new Set(body).size===body.length,'No matching open sheet for this brief.')
      check(s.ids.length===ids.length && s.ids.every(id=>ids.includes(id)),'Candidates changed. Export another sheet.')
      s.order=body.slice()
      s.hit=s.codes.indexOf(body[0])<3
      return {hit:s.hit}
    }
    check(state.lessons>=state.minimum && ids.length>=4 && ids.length<=64,'Need three lessons and 4–64 untouched designs.')
    const codes=ids.map(()=>Array.from(crypto.getRandomValues(new Uint8Array(6)),n=>n.toString(16).padStart(2,'0')).join(''))
    b.sheets.unshift({codes,ids,created:now(),encoder:b.encoder})
    const shuffled=codes.map((code,i)=>({code,image:ids[i]}))
    for(let i=shuffled.length-1;i>0;i--){
      const j=random(i+1), tmp=shuffled[i]
      shuffled[i]=shuffled[j]
      shuffled[j]=tmp
    }
    return shuffled
  }

  async function api(path,body,method){
    if(path==='briefs'){
      if(!body) return library.map(info)
      const name=body.name.trim()
      check(name && !library.some(b=>b.name.toLowerCase()===name.toLowerCase()),'Choose a unique brief name.')
      const id=library.length+1
      library.push({id,name,note:'',encoder:fixtures.grid,items:[],reviews:[],sheets:[],exposed:new Set()})
      return {id}
    }
    const [scope,route,arg]=path.split('/'), b=get(+scope)
    check(b,'Brief not found.')
    if(route==='gallery') return gallery(b)
    if(route==='note'){b.note=body.note;return {saved:true}}
    if(route==='encoder'){b.encoder=body.version;return gallery(b)}
    if(route==='assessments') return assess(b,body,arg==='return')
    if(route==='images'){
      if(method==='DELETE'){
        const item=b.items.find(r=>r.id===+arg)
        check(item,'Image not found.')
        if(item.src.startsWith('blob:')) URL.revokeObjectURL(item.src)
        b.items=b.items.filter(r=>r!==item)
        b.reviews=b.reviews.filter(r=>r.a!==+arg&&r.b!==+arg)
        return {removed:+arg}
      }
      const item=await upload(body)
      b.items.push(item)
      return {id:item.id}
    }
    if(route==='pairs'&&!arg) return present(b,body)
    const r=b.reviews.find(x=>x.id===+arg)
    check(r,'Pair not found.')
    if(route==='lessons'&&method==='DELETE'){r.taught=false;return {removed:r.id}}
    check(!r.choice && ['A','B','skip','tie'].includes(body.choice),'Pair expired or already answered.')
    check(!body.teach||['A','B'].includes(body.choice),'Cannot teach a tie or skip.')
    r.choice=body.choice
    r.taught=body.teach
    if(r.taught) for(const id of [r.a,r.b]) b.exposed.add(b.items.find(x=>x.id===id).family.toLowerCase())
    return {saved:true}
  }

  async function upload(form){
    const name=form.get('name').trim(),family=form.get('family').trim(),file=form.get('file')
    check(name&&family,'Name the design and its family.')
    const bytes=new Uint8Array(await file.slice(0,8).arrayBuffer())
    check(file.size<=8000000 && (bytes[0]===255&&bytes[1]===216&&bytes[2]===255 ||
      bytes.join(',')==='137,80,78,71,13,10,26,10'),'Choose a valid PNG or JPEG up to 8 MB.')
    const bitmap=await createImageBitmap(file)
    try{
      check(bitmap.width*bitmap.height<=16000000,'Use at most 16 megapixels.')
      const grid=features(bitmap,false),pca=features(bitmap,true)
      return {id:++imageId,name,family,grid,pca,src:URL.createObjectURL(file)}
    }finally{bitmap.close()}
  }

  function features(bitmap,learned){
    const canvas=document.createElement('canvas')
    const w=canvas.width=learned?18:120,h=canvas.height=learned?12:80
    const ctx=canvas.getContext('2d')
    ctx.fillStyle='white'
    ctx.fillRect(0,0,w,h)
    ctx.imageSmoothingQuality='high'
    ctx.drawImage(bitmap,0,0,w,h)
    const pixels=ctx.getImageData(0,0,w,h).data
    const rgb=[0,0,0],gray=[], patches=Array(72).fill(0), texture=Array(24).fill(0)
    for(let i=0;i<w*h;i++){
      const v=[0,1,2].map(k=>pixels[4*i+k]/255)
      gray.push(dot(v,[.299,.587,.114]))
      v.forEach((n,k)=>rgb[k]+=n/(w*h))
    }
    if(learned){
      const mean=dot(rgb,[.299,.587,.114])
      const x=gray.map((v,i)=>v-mean-fixtures.basis[0][i])
      return rgb.concat(fixtures.basis.slice(1).map(row=>.45*dot(row,x)))
    }
    for(let i=0;i<w*h;i++){
      const x=i%w,y=Math.floor(i/w),cell=Math.floor(y/20)*6+Math.floor(x/20)
      for(let c=0;c<3;c++) patches[cell*3+c]+=(pixels[i*4+c]/255-rgb[c])*.65/400
      const dx=x===0?gray[i+1]-gray[i]:x===w-1?gray[i]-gray[i-1]:(gray[i+1]-gray[i-1])/2
      const dy=y===0?gray[i+w]-gray[i]:y===h-1?gray[i]-gray[i-w]:(gray[i+w]-gray[i-w])/2
      texture[cell]+=Math.hypot(dx,dy)/100
    }
    return rgb.concat(patches,texture)
  }
  return {api,src}
})()
window.demo=demo
