const tutorialId='n010_p030_r014'
const recoveryId='n010_p070_r046'
const blockedId='n030_p030_r047'
const neighborsOf=(v,pairs)=>pairs.flatMap(([a,b])=>v===a?[b]:v===b?[a]:[])
const listNames=vertices=>vertices.slice(0,6).map(label).join('、')+(vertices.length>6?' 等 '+vertices.length+' 门课':'')
const rules=[
  'Greedy 按编号从小到大排，轮到哪门就排哪门。',
  'Welsh–Powell 在开始前按冲突门数从多到少排好队，之后照着队伍走。',
  'DSATUR 每排一门就重看一遍，优先选已经被挡住的时段种类最多的课。',
  '动态回溯先找最大团作为下界，固定团内颜色，再用动态饱和度选点与前向检验搜索精确色数 χ(G)。',
  '固定顺序回溯先用度降序贪心求团下界，再按固定度降序逐点试色并回溯（单图限时 1 秒）。'
]
function choiceReason(v,before){
  const neighbors=neighborsOf(v,edges)
  const blocked=new Set(neighbors.map(u=>before[u]).filter(x=>x>=0))
  if(method===0)return '按编号轮到 '+label(v)+'。'
  if(method===1)return label(v)+' 和 '+neighbors.length+' 门课冲突，在预排队伍里轮到它了。'
  const left=neighbors.filter(u=>before[u]===-1).length
  return label(v)+' 已被排除 '+blocked.size+' 个时段，与它冲突的课还有 '+left+' 门没排。'
}
function explainMove(before,target){
  const moves=[]
  before.forEach((x,v)=>{
    if(x!==target)return
    const banned=new Set(neighborsOf(v,edges).map(u=>before[u]))
    let dest=0
    while(dest===target||banned.has(dest))dest++
    moves.push(label(v)+' → '+(dest+1))
  })
  return '按原时段号移动：'+moves.slice(0,6).join('，')+(moves.length>6?' 等共 '+moves.length+' 门':'')+'。清空时段 '+(target+1)+'，再把后面的编号往前挪一位。'
}
function drawFocus(selected,highlightCourse=-1,before=null){
  const group=new Set(selected)
  $('network').querySelectorAll('line').forEach((line,i)=>{
    const [a,b]=edges[i]
    const lit=highlightCourse>=0 ? (a===highlightCourse&&before[b]>=0)||(b===highlightCourse&&before[a]>=0)
      : group.has(a)&&group.has(b)
    line.classList.toggle('lit',lit)
    line.classList.toggle('faded',group.size>0&&!lit)
  })
  $('network').querySelectorAll('g').forEach((g,i)=>g.classList.toggle('marked',group.has(i)))
}
function narrate(c,previous,current,target){
  if(method>=3){
    const meta=btMeta[step]||{stage:methods[method],detail:'',why:rules[method],selected:[],focus:-1}
    $('rule').textContent=rules[method]
    $('why').textContent=meta.why
    $('stage').textContent=meta.stage
    $('reason').textContent=meta.detail
    $('guide').textContent=step===frames.length-1?'从头再看':'看下一步'
    drawFocus(meta.selected||[],meta.focus??-1,previous)
    return
  }
  const enabled=$('cce').checked, end=step===frames.length-1
  const nextMove=step>=n && !end
  let caption=methods[method]+' · 先排谁？', detail='',rule=rules[method],why='三种方法都先试时段 1，遇到冲突就往后找。',selected=[]
  if(step===0){
    detail=['平局按字母顺序选。','冲突数相同时，字母靠前的先排。','平局先看谁还有更多冲突课没排，再按字母顺序。'][method]
    detail='第一门是 '+label(trace[0][0])+'。'+detail
  }else if(step<=n){
    const v=current, slot=c[v]
    selected=neighborsOf(v,edges).filter(u=>previous[u]>=0)
    caption=label(v)+' 安排在时段 '+(slot+1)
    detail=choiceReason(v,previous)
    if(!slot)detail+='时段 1 没有与它冲突的课，直接放进去。'
    else{
      const blockers=Array.from({length:slot},(_,x)=>label(selected.find(u=>previous[u]===x))+' 占了 '+(x+1))
      detail+=blockers.slice(0,4).join('，')+(slot>4?' 等，前 '+slot+' 场都用不了':'')+'，所以选 '+(slot+1)+'。'
    }
    if(step===1 && method===1)why=label(v)+' 有 '+neighborsOf(v,edges).length+' 条线，冲突数最多，先给它选。'
    if(method===2)why='同场的三门冲突课只挡住一个时段。平局先看还剩多少门冲突课没排，再看编号。'
    if(step===n){
      rule='初排完成，共 '+count(c)+' 个时段。'
      if(!enabled)why='打开右侧的优化开关，看看能否再省一场。'
      else if(nextMove){
        const x=removedSlot(c,edges)
        why='下一步试着腾空时段 '+(x+1)+'。'+explainMove(c,x)
      }else why='每个时段都至少有一门课无处可搬。CCE 检查完了，时段数不变。'
      if(id===tutorialId&&method===0){
        rule='J 为什么要单独考？'
        why='J 和 A、D、F、G、H 都冲突，前三场都有它的冲突课。'+(enabled?'点右边看 C、E、G 怎么让出第 2 场。':'打开排完再优化，看看能不能把四场缩到三场。')
      }
      if(id===recoveryId&&method===2&&enabled)why='J 被前四场挡住，只能开第五场。看看能不能改动 A 和 G。'
      if(id===blockedId&&method===2&&enabled)why='DSATUR 用了 6 场，CCE 一场也腾不出来。同图的 WP 用 5 场就够了。'
    }
  }else{
    selected=previous.flatMap((x,v)=>x===target?[v]:[])
    caption='CCE 腾空时段 '+(target+1)+' · '+count(previous)+' → '+count(c)+' 场'
    detail=explainMove(previous,target)
    rule='为什么能一起搬？'
    why='同一场的课之间没有冲突，各自找到能去的时段，就可以同时搬。'+(end?'现在每场都有一门课搬不走。':'还有一场可以腾空。')
    if(id===tutorialId&&method===0)why='C、E 都能和 J 同场，G 能和 F、H 同场。A、E、F 两两冲突，三场已经最少。'
    if(id===recoveryId&&method===2)why='A 跟 J 同场，G 跟 B、F 同场。A、B、C、E 两两冲突，四场正好达到下限。'
  }
  if(id===tutorialId && step===3 && method===2)why='F 的邻居 J 和 A 已经占了第 1、2 场。C 只被 A 挡住了一场，所以先排 F。'
  if(id===tutorialId && step===3 && method===1)why='C 虽然冲突多，眼下只有 A 挡住第 2 场。WP 按一开始的顺序排，不会临时把 F 提前。'
  $('rule').textContent=rule
  $('why').textContent=why
  $('stage').textContent=caption
  $('reason').textContent=detail
  $('guide').textContent=!enabled&&step===n?'开启优化':nextMove?'看 CCE 怎么挪课':end?'从头再看':'看下一步'
  drawFocus(current>=0?[current,...selected]:selected,current,previous)
}
function showSample(key,m,where){
  id=key
  method=m
  step=where
  $('size').value=graphs[id][0]
  $('prob').value=graphs[id][1]
  $('cce').checked=true
  setup()
  $('demo').scrollIntoView({block:'start'})
}
function explainProof(k){
  const row=graphs[id]
  const exact=row[3]
  const status=k===exact?'已经最省。':'多用 '+(k-exact)+' 场。'
  const algName=method>=3?methods[method]:methods[method]+($('cce').checked?' 加 CCE':'')
  $('certificate').textContent='样本 '+id+' 的最少场数是 '+exact+'。'+algName+' 排出 '+k+' 场，'+status
}
function witness(){
  stop()
  step=frames.length-1
  render()
  const adjacent=Array.from({length:n},(_,i)=>new Set(neighborsOf(i,edges)))
  const order=adjacent.map((_,i)=>i).sort((a,b)=>adjacent[b].size-adjacent[a].size||a-b)
  const group=[]
  for(const v of order)if(group.every(u=>adjacent[v].has(u)))group.push(v)
  if(group.length!==graphs[id][2])throw new Error('团下界核对失败 '+id)
  drawFocus(group)
  $('stage').textContent='至少需要 '+group.length+' 个时段'
  $('reason').textContent=listNames(group)+' 两两冲突。'+(group.length===count(frames[step])?'现在的时段数已经最少。':'这个下界还不够确定这份排程是否最优。')
  $('demo').scrollIntoView()
}
let raceTimer=null
function pauseRace(){
  clearInterval(raceTimer)
  raceTimer=null
  $('runRace').textContent='同步回放'
}
function syncStudy(){
  $('question').textContent=id===tutorialId?'十门课，能少排一个时段吗？':id===recoveryId?'为什么第五场只排了一门课？':id===blockedId?'明明五场就够，为什么停在六场？':n+' 门课，怎样安排才不撞考？'
  const raceKeys=keys.slice(0,3)
  const last=Math.max(...raceKeys.map(key=>window.traces[id][key].length))
  $('raceProgress').max=last
  raceFrame(last)
}
function raceFrame(t){
  const raceKeys=keys.slice(0,3)
  const sample=window.traces[id]
  const limit=+$('raceProgress').max
  $('raceTitle').textContent=id+' · '+n+' 门课'
  $('raceProgress').value=t
  $('raceStep').textContent=t<=n?'初排 '+t+' / '+n:'消除第 '+(t-n)+' 轮'
  $('lanes').innerHTML=raceKeys.map((key,j)=>{
    const a=sample[key]
    const shown=Math.min(t,a.length)
    const c=Array(n).fill(-1)
    for(const [v,x] of a.slice(0,Math.min(n,t)))c[v]=x
    const final=t>n&&a.length>n?a[shown-1]:c
    const removedSlotForRace=t>n&&a.length>=t?removedSlot(t===n+1?c:a[t-2],edges):-1
    const cells=a.slice(0,n).map(([v],i)=>{
      const changed=t>n && a.length>=t && (t===n+1?c:a[t-2])[v]===removedSlotForRace
      return '<span class="'+(i<t?'visible ':'')+((i===t-1||changed)?'now':'')+'" style="--paint:'+color(final[v])+'"><b>'+label(v)+'</b><small>'+(final[v]+1)+'</small></span>'
    }).join('')
    return '<div class="lane"><button data-demo="'+j+'">'+methods[j]+'</button><div class="sequence">'+cells+'</div><strong>'+count(final)+' 场</strong></div>'
  }).join('')
  document.querySelectorAll('[data-demo]').forEach(b=>b.onclick=()=>{
    pauseRace()
    method=+b.dataset.demo
    step=Math.min(t,window.traces[id][keys[method]].length)
    $('cce').checked=true
    prepare()
    $('demo').scrollIntoView()
  })
  let caption
  if(t===0)caption='Greedy 从 A 开始。WP 先找冲突最多的课。DSATUR 此时还没有已排课程，也先看冲突总数。'
  else if(t<=n)caption='第 '+t+' 步，'+raceKeys.map((key,j)=>methods[j]+' 选 '+label(sample[key][t-1][0])).join('，')+'。'+(t===n?(limit===n?'三份排程都无法再直接腾出时段。':'下一步同时检查哪些时段可以腾空。'):'')
  else caption=raceKeys.map((key,j)=>{
    const k=graphs[id][4+j][0],left=k-Math.max(0,Math.min(t,sample[key].length)-n)
    return methods[j]+' 从 '+k+' 场排到 '+left+' 场'
  }).join('，')+'。'
  if(t===3 && id===tutorialId)caption='WP 和 DSATUR 前两步都选 J、A。第三步，WP 按总冲突数选 C。DSATUR 发现 F 已经有两场不能去，C 只被挡了一场，于是先选 F。'
  if(t===limit && id===tutorialId)caption='按编号排到 J 时，Greedy 开了第 4 场。WP 和 DSATUR 都把冲突最多的 J 放在第一步，直接排成 3 场。Greedy 再挪动 C、E、G，三种排法就都达到了最优。'
  if(t===limit && id===recoveryId)caption='WP 直接排成 4 场，DSATUR 靠 CCE 从 5 场追到 4 场。Greedy 从 6 场降到 5 场，仍多一场。这是 200 张十门课样本中 DSATUR 初排唯一没达到最优的图。'
  if(t===limit && id===blockedId)caption='WP 用 5 场就排完，DSATUR 用了 6 场。两个方案都无法直接清空一场。现在可以肯定，DSATUR 的这份排程还有改进空间。'
  $('difference').textContent=caption
  if(t===limit)pauseRace()
}
function runRace(){
  if(raceTimer){pauseRace();return}
  stop()
  const range=$('raceProgress')
  if(range.value===range.max)raceFrame(0)
  $('runRace').textContent='暂停'
  raceTimer=setInterval(()=>raceFrame(+range.value+1),n===10?1500:600)
}
function initGuide(){
  const showChapter=i=>{
    document.querySelectorAll('[data-page]').forEach(el=>el.hidden=+el.dataset.page!==i)
    document.querySelectorAll('[data-talk]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.talk===i)))
  }
  document.querySelectorAll('[data-talk]').forEach(el=>el.onclick=()=>showChapter(+el.dataset.talk))
  showChapter(0)
  document.querySelectorAll('[data-link]').forEach(el=>el.onclick=()=>{
    const key=el.dataset.link
    stop()
    pauseRace()
    if(key==='three'){
      showSample(tutorialId,2,3)
      raceFrame(3)
      $('lanes').scrollIntoView({block:'center'})
    }else if(key==='clique'){
      showSample(tutorialId,0,11)
      witness()
    }else if(key==='open')showSample(tutorialId,0,10)
    else if(key==='blocked')showSample(blockedId,2,30)
    else location.hash=key
  })
  document.querySelectorAll('[data-scene]').forEach(button=>button.onclick=()=>{
    const j=+button.dataset.scene
    showSample(tutorialId,j,j===0?10:3)
  })
  $('guide').onclick=()=>{
    if(method<3&&step===n&&!$('cce').checked){$('cce').checked=true;prepare();return}
    seek(step===frames.length-1?0:step+1)
  }
  $('easy').onclick=()=>showSample(tutorialId,0,10)
  $('hard').onclick=()=>showSample(recoveryId,2,10)
  $('stuck').onclick=()=>showSample(blockedId,2,30)
  $('witness').onclick=witness
  $('runRace').onclick=runRace
  $('raceProgress').oninput=e=>{pauseRace();raceFrame(+e.target.value)}
  showResults()
}

let lastView={}
function saveChipPositions(){
  document.querySelectorAll('.travelling').forEach(e=>e.remove())
  const rects=new Map()
  if(lastView.id===id && lastView.method===method && lastView.step===step-1 && step>n && !matchMedia('(prefers-reduced-motion: reduce)').matches){
    $('slots').querySelectorAll('.slot:not(.empty) .chips span').forEach(el=>rects.set(el.textContent,el.getBoundingClientRect()))
  }
  lastView={id,method,step}
  return rects
}
function moveChips(origins,previous,moving){
  if(!origins.size||moving<0)return
  const parent=$('slots').getBoundingClientRect()
  previous.forEach((slot,v)=>{
    if(slot!==moving)return
    const start=origins.get(label(v))
    const el=Array.from($('slots').querySelectorAll('.chips span')).find(chip=>chip.textContent===label(v))
    if(!el||!start)return
    const finish=el.getBoundingClientRect()
    if(Math.min(start.top,finish.top)<parent.top-2||Math.max(start.bottom,finish.bottom)>parent.bottom+2)return
    const ghost=document.createElement('div')
    ghost.className='travelling'
    ghost.textContent=label(v)
    ghost.setAttribute('aria-hidden','true')
    Object.assign(ghost.style,{left:start.left+'px',top:start.top+'px',width:start.width+'px',height:start.height+'px'})
    document.body.append(ghost)
    const timing={duration:Math.min(950,1150/parseFloat($('speed').value)),easing:'ease-in-out'}
    const dx=finish.left-start.left,dy=finish.top-start.top
    el.animate([{opacity:0},{opacity:0,offset:.87},{opacity:1}],timing)
    ghost.animate([{backgroundColor:color(slot)},{transform:'translate('+dx+'px,'+dy+'px)',backgroundColor:getComputedStyle(el).backgroundColor}],timing).finished.then(()=>ghost.remove())
  })
}
