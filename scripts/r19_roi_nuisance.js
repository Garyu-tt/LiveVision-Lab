'use strict';
function r19(mode, committed) {
  // Synthetic development fixture only. Pixel arrays are deterministic; no source media.
  const W=64,H=48,N=32, threshold=8;
  const conditions=["clean","camera","operator_outside","combined","illumination","occlusion_inside","local_parallax"];
  function rng(seed){let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}}
  const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
  const round=x=>Math.round(x*1e6)/1e6;
  function fixture(c,k,moving){
    const r=rng(190000+c*10000+k*17);
    const bg=Array.from({length:W*H},()=>35+Math.floor(r()*100));
    const obj=Array.from({length:120},()=>145+Math.floor(r()*75));
    const hand=Array.from({length:180},()=>90+Math.floor(r()*145));
    const dx=1+Math.floor(r()*3),dy=1+Math.floor(r()*3);
    const sx=(r()<.5?-1:1)*dx,sy=(r()<.5?-1:1)*dy;
    const d=3+Math.floor(r()*2);
    function render(t){
      const a=bg.slice();
      // A local background plane shifts independently of the anchor.
      if(c===6&&t) for(let y=18;y<37;y++)for(let x=16;x<38;x++)a[y*W+x]=bg[y*W+x-3];
      const paint=(x,y,w,h,texture)=>{for(let j=0;j<h;j++)for(let i=0;i<w;i++)a[(y+j)*W+x+i]=texture[j*w+i]};
      paint(20+(t&&moving?d:0),22,12,10,obj);
      if(c===2||c===3)paint(40-(t?5:0),22+(t?3:0),15,12,hand);
      if(c===5&&t)paint(19,21,15,12,hand);
      const shift=t&&(c===1||c===3||c===4)?[sx,sy]:[0,0];
      const light=t&&c===4?25:0;
      const out=new Array(W*H);
      for(let y=0;y<H;y++)for(let x=0;x<W;x++){
        const xx=x-shift[0],yy=y-shift[1];
        out[y*W+x]=Math.min(255,Math.max(0,(xx>=0&&xx<W&&yy>=0&&yy<H?a[yy*W+xx]:0)+light));
      }
      return out;
    }
    return [render(0),render(1)];
  }
  function estimate(a,b,correctLight){
    const candidates=[];
    for(let dy=-3;dy<=3;dy++)for(let dx=-3;dx<=3;dx++){
      let deltas=[];
      for(let y=5;y<13;y++)for(let x=8;x<56;x++)deltas.push(b[(y+dy)*W+x+dx]-a[y*W+x]);
      const offset=correctLight?mean(deltas):0;
      candidates.push({dx,dy,offset,error:mean(deltas.map(v=>Math.abs(v-offset)))});
    }
    candidates.sort((a,b)=>a.error-b.error||Math.abs(a.dx)+Math.abs(a.dy)-Math.abs(b.dx)-Math.abs(b.dy)||a.dy-b.dy||a.dx-b.dx);
    return candidates[0];
  }
  function diff(a,b,x0,x1,y0,y1,shift={dx:0,dy:0,offset:0}){
    let s=0,n=0;
    for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){s+=Math.abs(b[(y+shift.dy)*W+x+shift.dx]-a[y*W+x]-shift.offset);n++}
    return round(s/n);
  }
  function edge(a){let s=0,n=0;for(let y=20;y<34;y++)for(let x=18;x<34;x++){s+=Math.abs(a[y*W+x]-a[y*W+x+1]);n++}return round(s/n)}
  const methods=["full","roi","registered","registered_light"];
  function id(c,k,m){return "f"+String(c*2*N+k*2+m).padStart(3,"0")}
  if(mode==="predict"){
    let rows=[];
    for(let c=0;c<conditions.length;c++)for(let k=0;k<N;k++)for(let m=0;m<2;m++){
      const [a,b]=fixture(c,k,m);
      const shift=estimate(a,b,false), light=estimate(a,b,true);
      rows.push({id:id(c,k,m),full:diff(a,b,5,59,5,43),roi:diff(a,b,18,35,20,34),registered:diff(a,b,18,35,20,34,shift),registered_light:diff(a,b,18,35,20,34,light),static_edge:edge(a),anchor_residual:round(light.error)});
    }
    // Deterministic shuffle for presentation; IDs encode fixture index, NOT blind.
    const r=rng(191919);for(let i=rows.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[rows[i],rows[j]]=[rows[j],rows[i]]}
    return {scope:"synthetic pixel fixture, no independent blinding",threshold,rows};
  }
  if(mode==="score"){
    if(committed.threshold!==threshold||committed.rows.length!==conditions.length*2*N)throw Error("commitment shape");
    const table=new Map(committed.rows.map(v=>[v.id,v]));if(table.size!==committed.rows.length)throw Error("duplicate ID");
    let results=[],truth=[];
    for(let c=0;c<conditions.length;c++){
      const counts=Object.fromEntries(methods.map(m=>[m,{tp:0,tn:0,fp:0,fn:0}]));
      const pairedStatic=[];
      for(let k=0;k<N;k++){
        for(let m=0;m<2;m++){
          const key=id(c,k,m),v=table.get(key);if(!v)throw Error("missing "+key);
          truth.push({id:key,condition:conditions[c],moving:!!m});
          for(const method of methods){
            if(!Number.isFinite(v[method]))throw Error("nonfinite");
            const pred=v[method]>=threshold;
            counts[method][m?(pred?"tp":"fn"):(pred?"fp":"tn")]++;
          }
        }
        pairedStatic.push(table.get(id(c,k,0)).static_edge===table.get(id(c,k,1)).static_edge);
      }
      results.push({condition:conditions[c],n:2*N,counts,static_identical_pairs:pairedStatic.filter(Boolean).length});
    }
    return {scope:"synthetic, paired fixtures, descriptive only; no physical evidence",threshold,random_expected_accuracy:.5,results,truth};
  }
  throw Error("mode");
}
if(require.main===module){const fs=require('node:fs');const mode=process.argv[2];const out=process.argv[3];const input=mode==='score'?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):undefined;fs.writeFileSync(out,JSON.stringify(r19(mode,input),null,2)+'\n',{flag:'wx'});}
module.exports=r19;
