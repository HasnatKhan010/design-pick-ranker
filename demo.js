// Local view state with optional shared storage. Only the demo loads sample vectors.
const demo = (() => {
  let imageId=0, reviewId=0
  let library=(window.cloud?['First brief']:['Client decks','Event posters']).map((name,i)=>({
    id:i+1,name,note:'',encoder:fixtures.grid,exposed:new Set(),sheets:[],reviews:[],
    items:window.cloud?[]:fixtures.items.map(r=>({...r,id:++imageId}))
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

  function comparisonContext(b,ids){
    return JSON.stringify([b.id,b.name,b.note,b.encoder,...ids.map(id=>b.items.find(r=>r.id===id)?.asset)])
  }

  // Recompute a local forecast after synchronization. Preserve the original
  // orientation only if both designs and the direction are still identical.
  function resume(id,previous){
    const b=get(id), ids=[previous.a,previous.b]
    if(previous.context===comparisonContext(b,ids))return present(b,ids,true)
  }

  function present(b,ids,keepOrder=false){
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
    const [x,y]=keepOrder||random(2)?pair:pair.slice().reverse()
    const gap=x.score-y.score
    const result={id:++reviewId,a:x.id,b:y.id}
    b.reviews.unshift({...result,shown:now(),encoder:b.encoder,taught:false,choice:null,
      forecast:lessons<minimum?'warming up':Math.abs(gap)<margin?'too close':gap>0?'A':'B'})
    return window.cloud?{...result,context:comparisonContext(b,[x.id,y.id])}:result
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
    const result=await request(path,body,method)
    // Merely opening a comparison presents a transient pair, even with explicit IDs.
    if((body||method==='DELETE')&&!path.endsWith('/pairs'))window.cloud?.changed()
    return result
  }

  async function request(path,body,method){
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
        proofMarks.delete(b.id+'/'+item.id)
        b.items=b.items.filter(r=>r!==item)
        b.reviews=b.reviews.filter(r=>r.a!==+arg&&r.b!==+arg)
        return {removed:+arg}
      }
      const item=await upload(body)
      if(b!==get(+scope)){
        URL.revokeObjectURL(item.src)
        throw Error('The brief changed during upload. Add this image again.')
      }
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
    const {image,grid,pca}=await encode(file)
    const asset=await window.cloud?.upload(image)
    return {id:++imageId,name,family,asset,grid,pca,src:URL.createObjectURL(image)}
  }

  async function encode(file){
    const bytes=new Uint8Array(await file.slice(0,8).arrayBuffer())
    check(file.size<=8000000 && (bytes[0]===255&&bytes[1]===216&&bytes[2]===255 ||
      bytes.join(',')==='137,80,78,71,13,10,26,10'),'Choose a valid PNG or JPEG up to 8 MB.')
    // Serve only verified raster MIME types, even if the store returned generic bytes.
    const image=file.slice(0,file.size,bytes[0]===255?'image/jpeg':'image/png')
    const bitmap=await createImageBitmap(image)
    try{
      check(bitmap.width*bitmap.height<=16000000,'Use at most 16 megapixels.')
      return {image,grid:features(bitmap,false),pca:features(bitmap,true)}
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

  // Never sync object URLs, derived features or unanswered pairs. Keep the image
  // high-water mark so a deleted candidate's ID cannot be reused by an open sheet.
  async function read(){
    return structuredClone({version:1,imageId,briefs:library.map(b=>({
      ...info(b),exposed:[...b.exposed],sheets:b.sheets,
      reviews:b.reviews.filter(r=>r.choice),
      items:b.items.map(({id,name,family,asset})=>({
        id,name,family,asset,proof:proofMarks.get(b.id+'/'+id)??{include:false,note:''}
      }))
    }))})
  }

  // Member-supplied data must never select URLs or become executable markup.
  function validate(snapshot){
    const require=ok=>check(ok,'Invalid Design Pick workspace data.')
    const id=n=>Number.isSafeInteger(n)&&n>0&&n<=2147483647
    const text=(s,n)=>typeof s==='string'&&s.length<=n
    const encoder=v=>[fixtures.grid,fixtures.pca].includes(v)
    const timestamp=s=>text(s,30)&&Number.isFinite(Date.parse(s))
    const unique=a=>Array.isArray(a)&&new Set(a).size===a.length
    const images=new Set(),reviews=new Set(),assets=new Set()
    require(snapshot?.version===1&&(snapshot.imageId===0||id(snapshot.imageId)))
    require(Array.isArray(snapshot.briefs)&&snapshot.briefs.length>0)
    for(const [index,b] of snapshot.briefs.entries()){
      require(b?.id===index+1&&text(b.name,60)&&b.name.trim()&&text(b.note,2000)&&encoder(b.encoder))
      require(unique(b.exposed)&&b.exposed.every(f=>text(f,128)))
      require(Array.isArray(b.items)&&Array.isArray(b.reviews)&&Array.isArray(b.sheets))
      const ids=new Set()
      for(const r of b.items){
        require(id(r?.id)&&r.id<=snapshot.imageId&&!images.has(r.id))
        require(text(r.name,80)&&text(r.family,64)&&text(r.proof?.note,500)&&typeof r.proof.include==='boolean')
        require(text(r.asset,36)&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(r.asset))
        require(!assets.has(r.asset))
        assets.add(r.asset)
        ids.add(r.id)
        images.add(r.id)
      }
      for(const r of b.reviews){
        require(id(r?.id)&&!reviews.has(r.id)&&ids.has(r.a)&&ids.has(r.b)&&r.a!==r.b)
        require(timestamp(r.shown)&&encoder(r.encoder)&&typeof r.taught==='boolean')
        require(['A','B','too close','warming up'].includes(r.forecast))
        require(['A','B'].includes(r.choice)||(!r.taught&&['skip','tie'].includes(r.choice)))
        reviews.add(r.id)
      }
      for(const s of b.sheets){
        require(timestamp(s?.created)&&encoder(s.encoder)&&unique(s.ids)&&unique(s.codes))
        require(s.ids.length===s.codes.length&&s.ids.length>=4&&s.ids.length<=64)
        require(s.ids.every(n=>id(n)&&n<=snapshot.imageId))
        require(s.codes.every(c=>text(c,12)&&/^[a-f0-9]{12}$/.test(c)))
        if(s.order!==undefined){
          require(unique(s.order)&&s.order.length===s.codes.length&&s.order.every(c=>s.codes.includes(c)))
          require(s.hit===(s.codes.indexOf(s.order[0])<3))
        }
      }
    }
  }

  async function write(snapshot){
    validate(snapshot)
    const previous=new Map(library.flatMap(b=>b.items.map(r=>[r.asset,r])))
    const marks=new Map(),created=[],retained=new Set()
    const next=structuredClone(snapshot.briefs)
    let maxReview=0
    try{
      for(const b of next){
        b.exposed=new Set(b.exposed)
        for(const r of b.reviews)maxReview=Math.max(maxReview,r.id)
        for(const item of b.items){
          // Reuse locally decoded immutable assets when only a caption changed.
          let local=previous.get(item.asset)
          if(!local){
            const file=await window.cloud.download(item.asset)
            local=await encode(file)
            local.src=URL.createObjectURL(local.image)
            created.push(local.src)
          }
          retained.add(local.src)
          item.src=local.src
          item.grid=local.grid
          item.pca=local.pca
          marks.set(b.id+'/'+item.id,item.proof)
          delete item.proof
        }
      }
    }catch(error){
      created.forEach(src=>URL.revokeObjectURL(src))
      throw error
    }
    // Keep the last usable state intact until all downloads and decoding succeed.
    for(const r of previous.values())if(!retained.has(r.src))URL.revokeObjectURL(r.src)
    library=next
    imageId=snapshot.imageId
    reviewId=Math.max(reviewId,maxReview)
    proofMarks.clear()
    for(const [k,v] of marks)proofMarks.set(k,v)
  }

  return {api,src,read,write,resume}
})()
window.demo=demo
