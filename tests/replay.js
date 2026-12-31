const assert=require('node:assert/strict')
const fs=require('node:fs')
global.window=global
require('../results/stats.js')
require('../results/traces.js')
const count=c=>new Set(c).size
let rounds=0
for(const [id,row] of Object.entries(experiment.graphs)){
  const sample=traces[id]
  const n=row[0]
  const expected=fs.readFileSync('data/graphs/'+id+'.txt','utf8').trim().split(/\r?\n/).slice(1)
  assert.deepEqual(sample.edges.map(e=>e.join(' ')),expected)
  for(const [index,method] of ['G','WP','DS'].entries()){
    const trace=sample[method]
    let c=Array(n).fill(-1)
    for(const [v,x] of trace.slice(0,n)){
      assert.equal(c[v],-1)
      c[v]=x
    }
    assert.equal(count(c),row[4+index][0])
    for(const frame of [...trace.slice(n),null]){
      const size=Array(count(c)).fill(0)
      const seen=c.map(x=>new Set([x]))
      for(const [u,v] of sample.edges){
        assert.notEqual(c[u],c[v])
        seen[u].add(c[v])
        seen[v].add(c[u])
      }
      c.forEach((x,v)=>{
        size[x]++
        if(seen[v].size===size.length)size[x]=Infinity
      })
      if(!frame){
        assert.equal(Math.min(...size),Infinity)
        break
      }
      const target=size.indexOf(Math.min(...size))
      const after=c.map((x,v)=>{
        if(x===target){
          x=0
          while(seen[v].has(x))x++
        }
        return x-Number(x>target)
      })
      assert.deepEqual(frame,after)
      rounds++
      c=frame
    }
    assert.equal(count(c),row[7+index][0])
  }
}
console.log('Verified 600 edge lists, 1800 pairs and',rounds,'CCE frames')
