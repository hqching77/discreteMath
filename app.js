const $ = id => document.getElementById(id)
const icons = {
  download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  shuffle:'M3 6h3c5 0 7 12 12 12h3m-3-3 3 3-3 3M3 18h3c2 0 3-2 4-4m4-8h7m-3-3 3 3-3 3',
  reset:'M4 10a8 8 0 1 1 1 7M4 4v6h6',
  next:'M6 5v14l10-7zM19 5v14',
  prev:'M18 5v14L8 12zM5 5v14',
  play:'M7 4v16l13-8z',pause:'M7 5h3v14H7zM15 5h3v14h-3z'
}
function icon(key) {
  return '<svg width="19" height="19" viewBox="0 0 24 24" fill="'+
    (['play','pause','next','prev'].includes(key)?'currentColor':'none')+
    '" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="'+icons[key]+'"/></svg>'
}
document.querySelectorAll('i[data-icon]').forEach(i=>i.innerHTML=icon(i.dataset.icon))
const keys=['G','WP','DS','BT_dynamic','BT_fixed']
const methods=['Greedy','Welsh–Powell','DSATUR','动态回溯','固定回溯']
const {graphs,summary}=window.experiment
const ids=Object.keys(graphs)
ids.forEach(key=>{graphs[key][3]=window.proofs[key].chi})
const palette=['#aa93ff','#55d8b4','#ffae75','#74baff','#f988ad','#e6cd55','#62d6ed','#b1d971']
const color=i=>i<0?'#fff':palette[i] || 'hsl('+((i*137)%360)+' 75% 76%)'
const label=i=>i<26?String.fromCharCode(65+i):label(Math.floor(i/26)-1)+label(i%26)
const count=c=>new Set(c.filter(x=>x>=0)).size
let id='n010_p030_r014',method=0,step=10,timer=null,n,edges,trace,frames,positions,btMeta=[]
let focus=-1
function layout(){
  if(id==='n010_p030_r014') return [[286,201],[131,82],[312,66],[611,155],[97,224],[208,310],[558,292],[465,143],[485,41],[410,268]]
  // Sparse graphs benefit from repulsion. Dense graphs use evenly spaced rows.
  const cols=Math.ceil(Math.sqrt(n*1.8))
  const rows=Math.ceil(n/cols)
  let points=Array.from({length:n},(_,i)=>[55+580*(i%cols)/ (cols-1),36+288*Math.floor(i/cols)/(rows-1)])
  if(edges.length>n*3) return points
  const distance=Math.sqrt(175000/n)
  for(let round=0;round<110;round++){
    const force=points.map(([x,y])=>[(345-x)*.075,(180-y)*.08])
    function shift(i,j,attract){
      const dx=points[i][0]-points[j][0],dy=points[i][1]-points[j][1]
      const d=Math.max(.1,Math.hypot(dx,dy))
      const f=attract?-d/distance:distance*distance/(d*d)
      force[i][0]+=dx*f
      force[i][1]+=dy*f
      force[j][0]-=dx*f
      force[j][1]-=dy*f
    }
    for(let i=0;i<n;i++)for(let j=0;j<i;j++)shift(i,j,false)
    for(const [u,v] of edges)shift(u,v,true)
    points=points.map(([x,y],i)=>{
      const [dx,dy]=force[i]
      const scale=Math.min(.13,(12-round*.1)/Math.max(.01,Math.hypot(dx,dy)))
      return [Math.min(640,Math.max(50,x+dx*scale)),Math.min(320,Math.max(40,y+dy*scale))]
    })
  }
  return points
}
function syncSamplePicker(){
  const curN=graphs[id][0], curP=graphs[id][1]
  $('size').value=curN
  $('prob').value=curP
  const pool=ids.filter(key=>graphs[key][0]===curN && graphs[key][1]===curP)
  $('samplePick').innerHTML=pool.map((key,i)=>{
    const ec=window.traces[key].edges.length
    const chi=window.proofs[key].chi
    return `<option value="${key}">#${String(i).padStart(2,'0')} · ${key} (m=${ec}, χ=${chi})</option>`
  }).join('')
  $('samplePick').value=id
  const globalIdx=ids.indexOf(id)+1
  $('graphIdx').textContent=`第 ${globalIdx} / ${ids.length} 张`
}
function renderAll8Strip(){
  const p=window.proofs[id]
  const names8=['Greedy','WP','DSATUR','G + CCE','WP + CCE','DS + CCE','动态回溯','固定回溯']
  const activeIdx=method<3 ? (method+($('cce').checked?3:0)) : (method+3)
  $('all8Strip').innerHTML=names8.map((name,i)=>{
    const sl=p.slots[i], gap=sl-p.chi, tm=p.time[i]
    const timeStr=tm===null?'超时(>1s)':tm>=1000?(tm/1000).toFixed(2)+' ms':tm.toFixed(2)+' μs'
    const badge=tm===null?'<em class="timeout">超时</em>':gap===0?'<em>★ 最优</em>':`<em class="gap">+${gap} 场</em>`
    return `<button type="button" class="algCard ${i===activeIdx?'active':''}" data-alg8="${i}"><b>${name}</b><strong>${sl} 场</strong>${badge}<span>${timeStr}</span></button>`
  }).join('')
  $('all8Strip').querySelectorAll('[data-alg8]').forEach(btn=>btn.onclick=()=>{
    const idx=+btn.dataset.alg8
    if(idx<6){
      method=idx%3
      $('cce').checked=idx>=3
      step=idx>=3?n:0
    }else{
      method=idx-3
      step=0
    }
    prepare()
    if(method<3 && !$('cce').checked) play()
  })
}
function setup(){
  pauseRace()
  stop()
  n=graphs[id][0]
  edges=window.traces[id].edges
  positions=layout()
  syncSamplePicker()
  $('sample').textContent='样本 '+id+'（χ = '+window.proofs[id].chi+'）'
  $('edgeCount').textContent=edges.length+' 条冲突边'
  const radius=n===10?24:n===30?16:12
  $('network').innerHTML=edges.map(([u,v])=>{
    const [x,y]=positions[u],[a,b]=positions[v]
    return '<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="#99a2bb" stroke-width="'+(n===10?1.9:1.1)+'"/>'
  }).join('')+positions.map(([x,y],i)=>`<g transform="translate(${x} ${y})">
    <circle class="pulse" r="${radius+7}" fill="none" stroke-width="3"/>
    <circle r="${radius}" stroke-width="${n===10?2:1.2}"/>
    <text text-anchor="middle" dy=".35em" font-size="${n===10?19:n===30?13:10}">${label(i)}</text></g>`).join('')
  const lines=$('network').querySelectorAll('line')
  const nodes=$('network').querySelectorAll('g')
  function highlight(v){
    focus=v
    const near=new Set([v])
    edges.forEach(([u,w],j)=>{
      const on=u===v || w===v
      if(on){near.add(u);near.add(w)}
      lines[j].style.opacity=v<0?(n===10?.91:Math.min(.65,48/edges.length)):on?1:.07
      lines[j].style.stroke=on?'#6452d5':'#99a2bb'
    })
    nodes.forEach((g,i)=>g.style.opacity=v<0||near.has(i)?1:.24)
  }
  nodes.forEach((g,i)=>{
    g.onmouseenter=()=>highlight(i)
    g.onmouseleave=()=>highlight(-1)
  })
  highlight(-1)
  syncStudy()
  prepare()
}
function prepare(){
  stop()
  document.querySelectorAll('[data-method]').forEach(b=>b.classList.toggle('active',b.dataset.method===keys[method]))
  $('cceToggle').classList.toggle('disabled',method>=3)
  btMeta=[]
  const p=window.proofs[id]
  if(method<3){
    trace=window.traces[id][keys[method]]
    frames=[Array(n).fill(-1)]
    for(const [v,x] of trace.slice(0,n)){
      const c=frames.at(-1).slice()
      c[v]=x
      frames.push(c)
    }
    if($('cce').checked)frames.push(...trace.slice(n))
    $('progress').max=frames.length-1
    const row=graphs[id], a=row[4+method], b=row[7+method]
    const final=$('cce').checked?b:a
    const gap=final[0]-p.chi
    $('compare').innerHTML=`<span>初始排程 <strong>${a[0]} 个时段</strong></span><span>最终排程 <strong>${final[0]} 个时段</strong>${gap===0?'（★ 精确最优）':'（比最优多 '+gap+' 场）'}</span><span>精确色数 χ <strong>${p.chi} 场</strong></span><span>CPU 时间 <strong>${final[1].toFixed(3)} μs</strong></span><a href="#figures">查看实验结果图 ↓</a>`
    explainProof(final[0])
  }else if(method===3){
    // Dynamic Backtracking: replay max clique + search moves + verified optimal schedule
    const [low,high,tries,wall]=p.runs.BT_dynamic
    const empty=Array(n).fill(-1)
    const clqFrame=empty.slice()
    p.clique.forEach((v,i)=>clqFrame[v]=i)
    frames=[empty,clqFrame]
    btMeta=[
      {stage:'初始化 · 准备精确求解',detail:`先由 DS+CCE 得到上界 ${high} 场，再求最大团得到下界 ${low} 场。`,why:'若上下界相等则直接证明最优，否则从下界起逐一试排。',selected:[]},
      {stage:`固定最大团（大小 ${p.clique.length}）`,detail:`团顶点 ${listNames(p.clique)} 两两冲突，先各占 1..${p.clique.length} 场以消除对称性。`,why:tries.length?`上下界存在差距（${low}..${high}），即将开始动态回溯。`:'上下界直接相等，无需递归即证最优！',selected:p.clique}
    ]
    const sf=window.searchFrames[id]
    if(tries.length && sf && sf.length){
      // Replay the last (proving) attempt up to 120 moves on the main conflict graph
      const attIdx=tries.length-1
      const [k,res,nodes,undos]=tries[attIdx]
      const actions=sf[attIdx]?sf[attIdx][0]:[]
      const cur=clqFrame.slice()
      const maxMoves=Math.min(actions.length/2,120)
      for(let m=0;m<maxMoves;m++){
        const v=actions[2*m], x=actions[2*m+1]
        const prevSlot=cur[v]
        cur[v]=x===255?-1:x
        frames.push(cur.slice())
        btMeta.push({
          stage:x===255?`回溯撤销 ${label(v)}（试 ${k} 场）`:`试排 ${label(v)} → 时段 ${x+1}（试 ${k} 场）`,
          detail:x===255?`前向检验发现死路，撤回 ${label(v)} 原先的第 ${prevSlot+1} 场安排。`:`按最大饱和度/剩余度选中 ${label(v)}，尝试放入第 ${x+1} 场。`,
          why:`本轮 k=${k} 共访问 ${nodes.toLocaleString()} 节点、回溯 ${undos.toLocaleString()} 次（结果：${res==='yes'?'找到可行解':'证明不可行'}）。`,
          selected:[v],focus:v
        })
      }
    }
    frames.push(p.plan.slice())
    btMeta.push({
      stage:`动态回溯证明完毕 · χ(G) = ${p.chi}`,
      detail:`已验证最少只需 ${p.chi} 个时段。总计尝试 ${tries.length} 轮，CPU 中位耗时 ${niceTime(p.time[6])}。`,
      why:'每条冲突边两端异色且已排除更少时段的可能，保证 100% 精确最优。',
      selected:p.clique
    })
    $('progress').max=frames.length-1
    step=Math.min(step,frames.length-1)
    $('compare').innerHTML=`<span>最大团下界 <strong>${low} 场</strong></span><span>DS+CCE 上界 <strong>${high} 场</strong></span><span>精确最优 χ(G) <strong>${p.chi} 场（★ 已证明）</strong></span><span>CPU 耗时 <strong>${niceTime(p.time[6])}</strong></span><a href="#proof">展开详细试排记录 ↓</a>`
    explainProof(p.chi)
  }else{
    // Fixed-Order Backtracking
    const [low,high,tries,wall]=p.runs.BT_fixed
    const solved=p.time[7]!==null
    const dsTrace=window.traces[id].DS
    const dsFrames=[Array(n).fill(-1)]
    for(const [v,x] of dsTrace.slice(0,n)){const c=dsFrames.at(-1).slice();c[v]=x;dsFrames.push(c)}
    const dsCceFrame=dsTrace.length>n?dsTrace.at(-1).slice():dsFrames.at(-1).slice()
    const totalNodes=tries.reduce((s,a)=>s+a[2],0)
    const totalUndo=tries.reduce((s,a)=>s+a[3],0)
    frames=[Array(n).fill(-1),dsCceFrame,solved?p.plan.slice():dsCceFrame]
    btMeta=[
      {stage:'固定顺序回溯 · 初始化',detail:`先按度降序贪心求团下界 L=${low}，并以 DS+CCE 作为初始上界 K=${high}。`,why:'固定顺序回溯不动态调整选点，按预排度数顺序逐点试色（限时 1 秒）。',selected:[]},
      {stage:`初始上界（DS+CCE）：${high} 场`,detail:`进入固定度降序搜索：共尝试 ${tries.length} 轮，累计访问 ${totalNodes.toLocaleString()} 节点、回溯 ${totalUndo.toLocaleString()} 次。`,why:solved?'在 1 秒时限内完成搜索并证明最优。':'在 1 秒时限内未能穷尽分支，触发超时中断！',selected:[]},
      {stage:solved?`固定回溯完成 · χ(G) = ${p.chi}`:`固定回溯超时 · 保留上界 ${p.slots[7]} 场`,detail:solved?`耗时 ${niceTime(p.time[7])} 完成最优性证明。`:`限时 1 秒内未完成证明（首次运行 ${niceTime(wall)}），保留当前最好可行解（距最优差 ${p.slots[7]-p.chi} 场）。`,why:'对比动态回溯可见：缺少动态选点与前向检验时，大图高密度下分支数会指数爆炸。',selected:[]}
    ]
    $('progress').max=frames.length-1
    step=Math.min(step,frames.length-1)
    $('compare').innerHTML=`<span>贪心团下界 <strong>${low} 场</strong></span><span>最终保留 <strong>${p.slots[7]} 场</strong></span><span>状态 <strong>${solved?'★ 已证明最优':'超时（1s 上限）'}</strong></span><span>CPU 耗时 <strong>${niceTime(p.time[7])}</strong></span><a href="#proof">对比动态回溯 ↓</a>`
    explainProof(p.slots[7])
  }
  renderAll8Strip()
  render()
}
// Renumbering can leave a moved course with its old numeric label.
// Recover the selected class from the original conflicts and tie rule.
function removedSlot(before,pairs){
  const k=count(before)
  const adjacent=before.map(()=>new Set())
  for(const [u,v] of pairs){
    adjacent[u].add(before[v])
    adjacent[v].add(before[u])
  }
  const sizes=Array(k).fill(0)
  before.forEach((x,i)=>{
    sizes[x]++
    if(adjacent[i].size===k-1) sizes[x]=Infinity
  })
  const smallest=Math.min(...sizes)
  return smallest===Infinity?-1:sizes.indexOf(smallest)
}
function render(){
  step=Math.max(0,Math.min(frames.length-1,step))
  const c=frames[step], k=count(c), previous=frames[step-1]
  const current=method<3 ? (step>0 && step<=n?trace[step-1][0]:-1) : (btMeta[step]?.focus??-1)
  const origins=saveChipPositions()
  const moving=method<3 && step>n?removedSlot(previous,edges):-1
  $('network').querySelectorAll('g').forEach((g,v)=>{
    const [halo,node,text]=g.children
    const fill=color(c[v])
    halo.setAttribute('stroke',current===v || moving>=0 && previous[v]===moving ? '#5943be':'transparent')
    node.setAttribute('fill',fill)
    node.setAttribute('stroke',c[v]<0?'#adb5c9':current===v?'#433b68':'#22234a33')
    text.setAttribute('fill',c[v]<0?'#8991a8':'#24223e')
  })
  const coloredCount=c.filter(x=>x>=0).length
  $('total').textContent='已排 '+coloredCount+' / '+n+' 门（'+k+' 场）'
  const slots=[]
  for(let x=0;x<Math.max(4,k);x++){
    const fill=color(x)
    const chips=c.map((y,i)=>y===x?`<span class="${(moving>=0?previous[i]===moving:previous?.[i]!==y)?'new':''}">${label(i)}</span>`:'').join('')
    slots.push(`<div class="slot ${chips?'':'empty'}" style="--color:${fill};--bg:${fill}19;--outline:${fill}6a;--text:#282540"><b>时段 ${x+1}</b><div class="chips">${chips||'<span>暂未使用</span>'}</div></div>`)
  }
  $('slots').innerHTML=slots.join('')
  if(current>=0){
    const slotsBox=$('slots')
    const row=slotsBox.children[c[current]]
    const gap=row.getBoundingClientRect().top-slotsBox.getBoundingClientRect().top
    if(gap<0) slotsBox.scrollTop+=gap
    else if(gap+row.offsetHeight>slotsBox.clientHeight)
      slotsBox.scrollTop+=gap+row.offsetHeight-slotsBox.clientHeight
  }
  narrate(c,previous,current,moving)
  moveChips(origins,previous,moving)
  $('progress').value=step
  $('step').textContent=step+' / '+(frames.length-1)
  $('prev').disabled=!step
  $('next').disabled=step===frames.length-1
  if($('next').disabled)stop()
}
function stop(){
  clearInterval(timer)
  timer=null
  $('play').innerHTML=icon('play')
  $('play').setAttribute('aria-label','播放')
}
function play(){
  pauseRace()
  if(timer){stop();return}
  if(step===frames.length-1){step=0;render()}
  $('play').innerHTML=icon('pause')
  $('play').setAttribute('aria-label','暂停')
  timer=setInterval(()=>{step++;render()},2600/parseFloat($('speed').value))
}
$('play').onclick=play
$('speed').onchange=()=>{if(timer){stop();play()}}
function seek(to){stop();step=to;render()}
$('progress').oninput=e=>seek(+e.target.value)
$('prev').onclick=()=>seek(step-1)
$('next').onclick=()=>seek(step+1)
$('reset').onclick=()=>seek(0)
$('cce').onchange=()=>{step=n;prepare()}
document.querySelectorAll('[data-method]').forEach(b=>b.onclick=()=>{
  method=keys.indexOf(b.dataset.method)
  step=0
  prepare()
  play()
})
function shuffle(){
  const pool=ids.filter(key=>key!==id && graphs[key][0]===+$('size').value && graphs[key][1]===+$('prob').value)
  id=pool[Math.floor(Math.random()*pool.length)]
  step=method<3?1:frames.length-1
  setup()
}
function pickGroupFirst(){
  const pool=ids.filter(key=>graphs[key][0]===+$('size').value && graphs[key][1]===+$('prob').value)
  if(pool.length){
    id=pool[0]
    step=method<3?n:0
    setup()
  }
}
$('shuffle').onclick=shuffle
$('size').onchange=$('prob').onchange=pickGroupFirst
$('samplePick').onchange=e=>{id=e.target.value;step=method<3?n:0;setup()}
$('prevGraph').onclick=()=>{const i=(ids.indexOf(id)-1+ids.length)%ids.length;id=ids[i];step=method<3?n:0;setup()}
$('nextGraph').onclick=()=>{const i=(ids.indexOf(id)+1)%ids.length;id=ids[i];step=method<3?n:0;setup()}
// Figure zoom lightbox
document.querySelectorAll('.figCard img').forEach(img=>img.onclick=()=>{
  $('figModalImg').src=img.src
  $('figModal').hidden=false
})
$('figClose').onclick=()=>$('figModal').hidden=true
$('figModal').onclick=e=>{if(e.target===$('figModal'))$('figModal').hidden=true}
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('figModal').hidden=true})
let size=60,prob=.3
function chart(){
  function filters(node,values,current,change,prefix){
    $(node).innerHTML=values.map(v=>`<button class="${v===current?'active':''}">${prefix}${v}</button>`).join('')
    Array.from($(node).children).forEach((b,i)=>b.onclick=()=>{change(values[i]);chart()})
  }
  filters('sizes',[10,30,60],size,v=>size=v,'n = ')
  filters('probabilities',[.1,.3,.5,.7],prob,v=>prob=v,'p = ')
  const rows=summary.filter(r=>r.n===size && r.p===prob)
  function bars(node,field){
    const max=Math.max(...rows.map(r=>r[field]))
    $(node).innerHTML=rows.map((r,i)=>`<div class="bar">${['G','WP','DS'][i%3]}${i>=3?' + CCE':''}<span style="width:${100*r[field]/max}%;background:${color(i%3)}"></span><b>${r[field].toFixed(2)}</b></div>`).join('')
  }
  bars('quality','mean_colors')
  bars('cost','mean_cpu_us')
  $('finding').textContent='在这 50 张图上，CCE 让 '+rows.slice(3).map((r,i)=>methods[i]+' 的 '+Math.round(r.success*50)+' 张图').join('、')+' 减少了考试时段。'
}
let two=false
function path(){
  if(!$('path').children.length)$('path').innerHTML=Array.from({length:6},(_,i)=>`<span style="--color:${color(i%(two?2:3))};--text:#222">${i+1}</span>`).join('<em></em>')
  $('path').querySelectorAll('span').forEach((el,i)=>{
    el.style.setProperty('--color',color(i%(two?2:3)))
    el.textContent=String.fromCharCode(65+i)
    el.style.transitionDelay=two?i*100+'ms':'0ms'
  })
  $('counter').textContent=two?'A 到 F 轮流用两色，每条边两端都不同。至少有一对课冲突，两场就是最少。':'B 挨着 A 和 C，另外两场它都去不了。C 和 D 也一样。三个时段各有一门课搬不走，CCE 只好停下。试着让多场一起换。'
  $('alternate').textContent=two?'返回三色排法':'查看两色排法'
}
$('alternate').onclick=()=>{two=!two;path()}
function navigation(){
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash===(location.hash||'#simulation')))
}
window.onhashchange=navigation
navigation()
initGuide()
setup()
initProofs()
chart()
path()
