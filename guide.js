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