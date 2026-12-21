// R07: synthetic projection and candidate identity fixture; no real video or external model.
// Node.js: node scripts/r07_projection_fixture.js [predict|score]
function r07(){
  const cfg={seed:7212026,n:80,s:200,cx:640,cy:360,L1:1,L2:.7,tolerance:.06,margin:.02,score_px:5};
  let st=cfg.seed>>>0;
  function rng(){st=(Math.imul(st,1664525)+1013904223)>>>0;return st/4294967296}
  const jitter=()=> (rng()+rng()+rng()+rng()-2)*1.5;
  const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  const add=(a,l,t)=>[a[0]+l*Math.cos(t),a[1]+l*Math.sin(t)];
  const p=(a,h)=>{const d=1+h.kx*a[0]+h.ky*a[1];return [cfg.cx+cfg.s*a[0]/d,cfg.cy+cfg.s*h.q*a[1]/d]};
  const inv=(a,h)=>{const x=(a[0]-cfg.cx)/cfg.s,y=(a[1]-cfg.cy)/(cfg.s*h.q),d=1-h.kx*x-h.ky*y;return d>.1?[x/d,y/d]:null};
  const front={q:1,kx:0,ky:0},tilt={q:.64,kx:.17,ky:-.11};
  const scenarios=[
    {name:"front_clutter",h:front,clutter:3},
    {name:"tilted_clutter",h:tilt,clutter:3},
    {name:"tilted_missing",h:tilt,clutter:3,missing:true},
    {name:"tilted_ambiguous",h:tilt,clutter:0,ambiguous:true},
    {name:"tilted_wrong_calibration",h:tilt,clutter:3,cal:{q:.76,kx:.10,ky:-.05}},
    {name:"tilted_no_clutter",h:tilt,clutter:0}
  ];
  function assign(obs,h){
    const c=obs.map(x=>inv(x.xy,h));const candidates=[];
    for(let i=0;i<c.length;i++)for(let j=0;j<c.length;j++)if(i!==j&&c[i]&&c[j]){
      const e1=Math.abs(Math.hypot(...c[i])-cfg.L1),e2=Math.abs(dist(c[i],c[j])-cfg.L2);
      if(Math.max(e1,e2)<=cfg.tolerance)candidates.push({i,j,cost:Math.hypot(e1,e2)});
    }
    candidates.sort((a,b)=>a.cost-b.cost);
    if(!candidates.length)return {ids:null,reason:"no_consistent_pair"};
    if(candidates.length>1&&candidates[1].cost-candidates[0].cost<cfg.margin)return {ids:null,reason:"ambiguous_pair"};
    return {ids:[obs[candidates[0].i].id,obs[candidates[0].j].id],reason:"accepted"};
  }
  const predictions=[],truth=[];
  for(const s of scenarios)for(let k=0;k<cfg.n;k++){
    const a=add([0,0],cfg.L1,rng()*Math.PI*2),b=add(a,cfg.L2,rng()*Math.PI*2);
    const points=[{tag:"A",xy:p(a,s.h)},{tag:"B",xy:p(b,s.h)}];
    const ideal=points.map(x=>x.xy.slice());
    if(s.missing)points.splice(k%2,1);
    for(let i=0;i<s.clutter;i++)points.push({tag:"D",xy:p([(rng()-.5)*3,(rng()-.5)*3],s.h)});
    if(s.ambiguous){points.push({tag:"D",xy:p([-a[0],-a[1]],s.h)},{tag:"D",xy:p([-b[0],-b[1]],s.h)});}
    for(let i=points.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[points[i],points[j]]=[points[j],points[i]];}
    const obs=points.map((x,i)=>({id:i,xy:[x.xy[0]+jitter(),x.xy[1]+jitter()]}));
    const key=s.name+":"+k;
    predictions.push({key,scenario:s.name,obs,raw:assign(obs,front),rectified:assign(obs,s.cal||s.h)});
    truth.push({key,ideal,ids:["A","B"].map(t=>{const i=points.findIndex(x=>x.tag===t);return i<0?null:i;})});
  }
  // Exact synthetic guards, independent of stochastic fixture score.
  const tests={
    inverse_roundtrip:dist(inv(p([.3,-.4],tilt),tilt),[.3,-.4])<1e-10,
    empty_abstains:assign([],tilt).ids===null,
    single_abstains:assign([{id:0,xy:p([1,0],tilt)}],tilt).ids===null,
    valid_pair:JSON.stringify(assign([{id:3,xy:p([1,0],tilt)},{id:7,xy:p([1.7,0],tilt)}],tilt).ids)==="[3,7]",
    exact_mirror_ambiguity:assign([[1,0],[1.7,0],[-1,0],[-1.7,0]].map((x,i)=>({id:i,xy:p(x,tilt)})),tilt).ids===null
  };
  if(!Object.values(tests).every(Boolean))throw Error("guard failed");
  return {cfg,scenarios,predictions,truth,tests};
}
function scoreR07(run){
  const out={};
  for(let i=0;i<run.predictions.length;i++){
    const p=run.predictions[i],t=run.truth[i];if(p.key!==t.key)throw Error("key mismatch");
    const s=out[p.scenario]??={};
    for(const mode of ["raw","rectified"]){
      const o=s[mode]??={n:0,correct:0,wrong:0,abstain:0,ambiguous:0,missing_false_accept:0};o.n++;
      const v=p[mode];if(v.ids===null){o.abstain++;if(v.reason==="ambiguous_pair")o.ambiguous++;continue}
      const ok=v.ids.every((id,j)=>id===t.ids[j]&&Math.hypot(p.obs[id].xy[0]-t.ideal[j][0],p.obs[id].xy[1]-t.ideal[j][1])<=run.cfg.score_px);
      if(ok)o.correct++;else o.wrong++;
      if(t.ids.includes(null))o.missing_false_accept++;
    }
  }
  return out;
}
if(typeof process!== 'undefined' && process.argv){const r=r07();const mode=process.argv[2]||'predict'; if(mode==='predict'){const {truth,...publicRun}=r;console.log(JSON.stringify(publicRun));}else if(mode==='score'){console.log(JSON.stringify({truth:r.truth,summary:scoreR07(r)}));}else throw Error('unknown mode');}
