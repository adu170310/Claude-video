const {sim,run,B,el2,load,set,f,strip,els,AU}=require('../harness');
let T0=Date.now();
run(900); let e=el2(B('Earth'),B('Sun')), m=el2(B('Moon'),B('Earth'));
console.log('inner  date=%s | Earth P=%s d | Moon a=%s km P=%s d | drift %s | bodies %s | %s ms/frame', els['s-time'].textContent, f(e.period*365.25), Math.round(m.a*AU), f(m.period*365.25,4), els['s-energy'].textContent, els['s-bodies'].textContent, ((Date.now()-T0)/900).toFixed(2));
// Mercury precession with relativity on vs off
function prec(rel){ load('inner','y1'); set('o-rel',rel); const xs=[],ys=[]; let prev=null,off=0;
  for(let i=0;i<6000;i++){ run(1); const q=el2(B('Mercury'),B('Sun')); let w=q.w; if(prev!==null){ while(w+off-prev>Math.PI) off-=2*Math.PI; while(w+off-prev<-Math.PI) off+=2*Math.PI; } prev=w+off; xs.push(sim.t); ys.push(prev); }
  const n=xs.length, mx=xs.reduce((a,b)=>a+b)/n, my=ys.reduce((a,b)=>a+b)/n; let sxy=0,sxx=0; for(let i=0;i<n;i++){sxy+=(xs[i]-mx)*(ys[i]-my); sxx+=(xs[i]-mx)**2;}
  return {rate: sxy/sxx*100*206265, yrs: sim.t}; }
T0=Date.now(); const on=prec(true), off=prec(false);
console.log('Mercury perihelion advance over %s yr: relativity on %s"/century, off %s"/century, difference %s" (real: 43.0) | %s ms/frame', f(on.yrs,4), f(on.rate,5), f(off.rate,5), f(on.rate-off.rate,4), ((Date.now()-T0)/12000).toFixed(2));
set('o-rel',true);
T0=Date.now(); load('outer','y10'); run(600); console.log('outer  t=%s yr | Jupiter P=%s | Neptune P=%s | drift %s | %s ms/frame | %s', f(sim.t,4), f(el2(B('Jupiter'),B('Sun')).period,4), f(el2(B('Neptune'),B('Sun')).period,4), els['s-energy'].textContent, ((Date.now()-T0)/600).toFixed(2), sim.bodies.map(b=>b.name).join(','));
// Halley
load('inner','y1'); let best=1e9,bt=''; for(let i=0;i<64*60;i++){ run(1); const h=B("Halley's Comet"),s=B('Sun'); if(!h){console.log('Halley gone at',sim.t);break;} const d=Math.hypot(h.x-s.x,h.y-s.y); if(sim.t>30&&d<best){best=d;bt=els['s-time'].textContent;} }
console.log('Halley next perihelion: %s AU around %s (real: 0.59 AU, mid 2061) | dust left %d', f(best,3), bt, sim.dust.length);
