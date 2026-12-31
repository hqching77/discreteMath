const labelsExact=['Greedy','Welsh–Powell','DSATUR','Greedy + CCE','WP + CCE','DSATUR + CCE','动态回溯','固定顺序回溯']
const solverCodes=['BT_dynamic','BT_fixed']
const niceTime=x=>x===null?'超时':x>=1000000?(x/1000000).toFixed(3)+' 秒':x>=1000?(x/1000).toFixed(2)+' ms':x.toFixed(3)+' μs'
const averageOf=a=>a.reduce((s,x)=>s+x,0)/a.length
const mid=a=>a.length%2?a[(a.length-1)/2]:(a[a.length/2-1]+a[a.length/2])/2
const percentage=(x,l)=>(x/l*100).toFixed(2)+'%'
function exactTable(){
  const nFilter=+$('optN').value,pFilter=+$('optP').value
  const rows=ids.filter(g=>(!nFilter||graphs[g][0]===nFilter)&&(!pFilter||graphs[g][1]===pFilter)).map(g=>window.proofs[g])
  const M=rows.length
  $('denom').textContent='本组 '+M+' 张图'
  const metrics=labelsExact.map((name,i)=>{
    const gaps=rows.map(g=>g.slots[i]-g.chi)
    const rawTimes=rows.map(g=>g.time[i])
    const completed=rawTimes.filter(x=>x!=null).length
    const hasTimeout=completed<M
    const allWithFloor=rawTimes.map(x=>x===null?1000000:x).sort((a,b)=>a-b)
    const hits=gaps.filter(x=>x===0).length
    const medVal=mid(allWithFloor)
    return {name,hits,rate:percentage(hits,M),gap:averageOf(gaps),completed,hasTimeout,
      avgText:(hasTimeout?'≥ ':'')+niceTime(averageOf(allWithFloor)),
      medText:medVal>=1000000?'> 1.0 s (超时)':niceTime(medVal)}
  })
  const top=Math.max(...metrics.slice(0,6).map(r=>r.hits))
  $('scoreBody').innerHTML=metrics.map((r,i)=>`<tr class="${i>=6?'solverRow':r.hits===top?'topRow':''}"><th scope="row">${r.name}</th><td>${r.hits} / ${M}</td><td><b>${r.rate}</b></td><td>${r.gap.toFixed(3)}</td><td>${r.avgText}</td><td>${r.medText}</td><td>${r.completed} / ${M}</td></tr>`).join('')
  const ds=metrics[2],cce=metrics[5]
  const yes=rows.filter(r=>r.slots[2]>r.slots[5])
  const diff=cce.hits-ds.hits
  const dsAvg=averageOf(rows.map(g=>g.time[2])), cceAvg=averageOf(rows.map(g=>g.time[5]))
  $('optNote').textContent='DSATUR 加 CCE 后，'+yes.length+' 张图少用了时段。其中 '+diff+' 张刚好省到最少，另有 '+(yes.length-diff)+' 张虽有改善，仍能再省。平均每图多花 '+(cceAvg-dsAvg).toFixed(3)+' 微秒。'
  const fixed=metrics[7]
  $('fixedNote').textContent='固定顺序回溯单图限时 1 秒，本组完成了 '+fixed.completed+' / '+M+' 张的证明，'+(M-fixed.completed)+' 张超时。为避免幸存者偏差，表中平均/中位耗时已将超时样本按 1 秒下界计入（标有 ≥）。'
}
function testDescription(x){
  const [k,status,visits,undo]=x
  const msg=status==='no'?'所有分支都失败':status==='yes'?'找到合法排法':'到达时限，仍未判定'
  return '<li><b>试 '+k+' 场</b><span>'+msg+'。访问 '+visits.toLocaleString()+' 个节点，撤销 '+undo.toLocaleString()+' 次。</span></li>'
}
let moveTimer=null,moveIndex=0
function haltTrace(){
  clearInterval(moveTimer)
  moveTimer=null
  $('branchPlay').textContent='播放试排'
}
function currentProof(){
  return window.proofs[$('proofPick').value]
}
function updateTrials(){
  haltTrace()
  const key=$('proofPick').value, g=currentProof()
  const courseCount=graphs[key][0]
  $('graphCaption').textContent=courseCount+' 门课，最少 '+g.chi+' 场。'+(g.slots[5]===g.chi?'DSATUR 加 CCE 已达到最优。':'DSATUR 加 CCE 用了 '+g.slots[5]+' 场，比最优多 '+(g.slots[5]-g.chi)+' 场。')
  $('trialList').innerHTML=solverCodes.map((alg,i)=>{
    const [a,b,tests,wall]=g.runs[alg]
    const finished=g.time[6+i]!==null
    const reason=tests.length?tests.map(testDescription).join(''):'<li>上下界相遇，直接证明，递归调用 0 次。</li>'
    return `<article><h3>${labelsExact[6+i]}</h3><p>从至少 ${a} 场、至多 ${b} 场出发</p><ol>${reason}</ol>
    <strong>${finished?'最少 '+g.chi+' 场 · CPU '+niceTime(g.time[6+i]):'超时 · 未完成证明'} </strong>
    <p>首次运行经过 ${niceTime(wall)}，含起始排程和下界计算。</p></article>`
  }).join('')
  $('answer').innerHTML=Array.from({length:g.chi},(_,i)=>'<span><b>时段 '+(i+1)+'</b> '+g.plan.flatMap((x,v)=>x===i?[label(v)]:[]).join('、')+'</span>').join('')
  const tries=g.runs.BT_dynamic[2]
  $('trialK').innerHTML=tries.map((a,i)=>'<option value="'+i+'">尝试 '+a[0]+' 个时段</option>').join('')
  $('trialK').hidden=!tries.length
  $('branchPlay').disabled=!tries.length
  $('traceRange').disabled=!tries.length
  $('branchPlay').hidden=!tries.length
  $('traceRange').hidden=!tries.length
  displayMove(0)
}
function displayMove(t){
  const key=$('proofPick').value, g=currentProof(), j=+$('trialK').value
  const frame=window.searchFrames[key][j],test=g.runs.BT_dynamic[2][j]
  const c=g.plan.map(()=>-1)
  g.clique.forEach((v,x)=>c[v]=x)
  const k=test?test[0]:g.chi, actions=frame?frame[0]:[]
  const end=actions.length/2
  moveIndex=Math.min(end,t)
  $('traceRange').max=end
  $('traceRange').value=moveIndex
  let last=-1,reason='团内的 '+g.clique.map(label).join('、')+' 两两冲突，先各占一场。'
  for(let i=0;i<2*moveIndex;i+=2){
    last=actions[i]
    const x=actions[i+1]
    reason=x===255?'这条路走不通。撤掉 '+label(last)+' 在第 '+(c[last]+1)+' 场的安排，退回去换一种排法。':'试着把 '+label(last)+' 放进第 '+(x+1)+' 场。'
    c[last]=x===255?-1:x
  }
  if(!test)reason+='已有的 '+k+' 场方案正好达到下界，省去了搜索。展开下方排程可检查每门课。'
  else if(moveIndex===end){
    reason+=frame[1]>end?'这里展示前 '+end+' 步。该轮共 '+frame[1].toLocaleString()+' 步，完整记录可下载。':test[1]==='no'?'所有选择都试完了，'+k+' 场不够。':'所有课都排进去了，'+k+' 场够用。'
  }
  if(moveIndex===end)haltTrace()
  $('branchPlay').textContent=moveTimer?'暂停':moveIndex===end?'重新播放':'播放试排'
  $('traceReason').textContent=(test?moveIndex+' / '+end+'　':'')+reason
  $('proofChips').innerHTML=c.map((x,v)=>'<span style="background:'+color(x)+'" class="'+(last===v?'latest':'')+'">'+label(v)+'<small>'+(x<0?'·':x+1)+'</small></span>').join('')
}
function initProofs(){
  ids.forEach(key=>graphs[key][3]=window.proofs[key].chi)
  $('optN').onchange=$('optP').onchange=exactTable
  exactTable()
  $('proofPick').innerHTML=ids.map(key=>'<option>'+key+'</option>').join('')
  $('proofPick').onchange=updateTrials
  function pointTo(key){
    $('proofPick').value=key
    updateTrials()
  }
  $('sameGraph').onclick=()=>pointTo(id)
  $('walkCase').onclick=()=>pointTo('n030_p070_r001')
  $('longCase').onclick=()=>pointTo('n060_p070_r006')
  $('quickCase').onclick=()=>pointTo('n010_p030_r014')
  $('trialK').onchange=()=>{haltTrace();displayMove(0)}
  $('traceRange').oninput=e=>{haltTrace();displayMove(+e.target.value)}
  $('branchPlay').onclick=()=>{
    if(moveTimer){haltTrace();return}
    if(moveIndex>=+$('traceRange').max)displayMove(0)
    $('branchPlay').textContent='暂停'
    moveTimer=setInterval(()=>displayMove(moveIndex+1),680)
  }
  pointTo('n030_p070_r001')
}
