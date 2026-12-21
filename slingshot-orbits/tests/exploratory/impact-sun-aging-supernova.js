const {sim,run,B,el2,load,set,f,strip,els,AU}=require('../harness');
const RE=4.2635e-5, ME=3.00349e-6, MM=0.0123*ME;
const info=()=>[1,2,3,4].map(i=>strip(els['i-'+i].innerHTML||els['i-'+i].textContent)).join(' | ');
// ---- Moon-forming impact
load('impact'); let fr=0; while(!/hit|sideswiped/.test(els.hint.textContent)&&fr<3000){run(5);fr+=5;}
console.log('impact after %s h (%d frames): %s', f(sim.t*8766,3), fr, els.hint.textContent);
console.log('  right after: bodies %d, particles %d', sim.bodies.length, sim.dust.length);
els.rate.fire('change',{target:{value:'d1'}});
let T0=Date.now();
for(const days of [10,30,60,120]){ while(sim.t*365.25<days) run(30); const E=B('Early Earth'); const moons=sim.bodies.filter(b=>b.frag); 
  console.log('  day %d: %d orbiting pieces [%s] | ring particles %d | Earth day %s h', days, moons.length, moons.sort((a,b)=>b.m-a.m).slice(0,4).map(m=>{const q=el2(m,E);return m.name+' '+f(m.m/MM,2)+' Moons at '+f(q.a/RE,3)+' Re e='+f(q.e,2)}).join('; '), sim.dust.length, f(2*Math.PI/Math.abs(E.w)*8766,3)); }
console.log('  %s ms/frame', ((Date.now()-T0)/(120*60)).toFixed(2));
// ---- Sun's old age
load('inner','d30'); set('o-aging','1e9'); let lastHint='', frames=0; const S=()=>sim.bodies.find(b=>b.name==='Sun');
while(S()&&S().kind!=='wd'&&frames<20000){ run(10); frames+=10; const h=els.hint.textContent; if(h!==lastHint){ lastHint=h; const s=S(); console.log('  [%s s] age %s Gyr R=%s AU L=%s M=%s | %s', Math.round(frames/60), f(s.age/1e9,5), f(s.R,3), f(s.L,4), f(s.m,3), h); } }
run(600); { const s=S(); console.log('  end: Sun %s age %s Gyr M=%s R=%s km L=%s T=%s K | survivors: %s', s.kind, f(s.age/1e9,5), f(s.m,3), Math.round(s.R*AU), f(s.L,3), Math.round(s.T), sim.bodies.filter(b=>b.kind==='planet').map(b=>{const q=el2(b,s);return b.name+' a='+f(q.a,3)+' e='+f(q.e,2)}).join(', ')); }
set('o-aging','0');
// ---- massive star to supernova
load('massive'); set('o-aging','1e6'); frames=0; while(sim.bodies[0]&&sim.bodies.find(b=>b.kind==='star')&&frames<6000){run(10);frames+=10;}
console.log('massive: after %s s -> %s | %s', Math.round(frames/60), sim.bodies.map(b=>b.name+' '+b.kind).join(', '), els.hint.textContent); set('o-aging','0');
