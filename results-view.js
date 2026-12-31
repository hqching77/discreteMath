function showResults(){
  const samples=Object.values(graphs)
  const tiny=samples.filter(g=>g[3]>0)
  const average=(fn,rows=samples)=>rows.reduce((s,g)=>s+fn(g),0)/rows.length
  const rows=Array.from({length:6},(_,i)=>({
    name:methods[i%3]+(i>=3?' + CCE':''),
    slots:average(g=>g[i+4][0]),cpu:average(g=>g[i+4][1]),
    optimal:tiny.filter(g=>g[i+4][0]===g[3]).length
  }))
  const improvements=methods.slice(0,3).map((name,i)=>{
    const delta=samples.map(g=>g[i+4][0]-g[i+7][0])
    const saved=delta.reduce((a,b)=>a+b,0)
    const hits=delta.filter(x=>x>0).length
    return {name,hits,saved,old:rows[i],after:rows[i+3]}
  })
  $('verdict').innerHTML='如果想把考试排得最紧，<strong>DSATUR 加 CCE</strong> 平均只要 '+rows[5].slots.toFixed(3)+' 场。如果想让程序最快交出一份可用排程，<strong>Greedy</strong> 平均只要 '+rows[0].cpu.toFixed(3)+' 微秒。这里的平均值是把 600 张图的结果加起来再除以 600，每一张具体的排程都用了整数个时段。'
  function rank(metric){
    document.querySelectorAll('[data-rank]').forEach(b=>b.classList.toggle('active',+b.dataset.rank===metric))
    const value=r=>metric?r.cpu:r.slots
    const sorted=rows.slice().sort((a,b)=>value(a)-value(b))
    $('ranking').innerHTML=sorted.map((r,i)=>'<div class="rankLine"><span>'+r.name+'</span><div><em style="width:'+value(r)/value(sorted.at(-1))*100+'%;background:'+(i?'#b3b8d5':'#644ae3')+'"></em></div><strong>'+value(r).toFixed(3)+(metric?' μs':' 场')+'</strong></div>').join('')
    const behind=samples.filter(g=>g[7][0]>g[6][0]).length
    const ahead=samples.filter(g=>g[7][0]<g[6][0]).length
    $('paired').textContent=metric?'单用 DSATUR 比加上 CCE 平均少花 '+(rows[5].cpu-rows[2].cpu).toFixed(3)+' 微秒。600 张图里有 '+(samples.length-improvements[2].hits)+' 张，两者用的场数相同。':'Greedy 加 CCE 省得最多。可在同图比较中，它比单用 DSATUR 多用时段的有 '+behind+' 张，持平的有 '+(samples.length-ahead-behind)+' 张，更省的只有 '+ahead+' 张。'
  }
  document.querySelectorAll('[data-rank]').forEach(b=>b.onclick=()=>rank(+b.dataset.rank))
  rank(0)
  $('effects').innerHTML=improvements.map(({name,hits,saved,old,after})=>
    `<article><h3>${name}</h3><p>平均时段</p><strong>${old.slots.toFixed(3)} → ${after.slots.toFixed(3)}</strong>
    <div class="meter"><em style="width:${hits/samples.length*100}%"></em></div>
    <b>${hits} / ${samples.length} 张省了时段（${(hits/samples.length*100).toFixed(2)}%）</b>
    <p>合计省下 ${saved} 个时段。平均每张图省 ${(saved/samples.length).toFixed(3)} 个。</p>
    <p>平均用时从 ${old.cpu.toFixed(3)} 增至 ${after.cpu.toFixed(3)} 微秒。</p></article>`).join('')
  // The bound only needs degrees and is independent of the experiment timings.
  const bounds=ids.map(key=>{
    const degree=Array(graphs[key][0]).fill(0)
    for(const [v,w] of window.traces[key].edges){degree[v]++;degree[w]++}
    return 1+Math.max(...degree.sort((a,b)=>b-a).map((d,i)=>Math.min(i,d)))
  })
  const equal=ids.filter((key,i)=>graphs[key][5][0]===bounds[i]).length
  const within=ids.filter((key,i)=>graphs[key][5][0]<=bounds[i]).length
  $('bound').textContent='开场的十门课，按文献公式算出最多用 '+bounds[ids.indexOf(tutorialId)]+' 场就够。WP 实际只用 '+graphs[tutorialId][5][0]+' 场。我们逐图核对，'+within+' 张都没有超过这个上界，其中 '+equal+' 张刚好达到。上界告诉你照这个顺序排最多用几场，最少需要几场还得另找证据。'
  const better=samples.filter(g=>g[6][0]<g[5][0]).length
  const worse=samples.filter(g=>g[6][0]>g[5][0]).length
  $('dsLiterature').textContent='Brélaz 提出的饱和度数的是冲突课占了几种颜色。我们沿用这个规则。在同图初排中，DSATUR 比 WP 更省时段的有 '+better+' 张，持平 '+(samples.length-better-worse)+' 张，多用时段 '+worse+' 张。这些是本文重新跑出的数字。'
}
