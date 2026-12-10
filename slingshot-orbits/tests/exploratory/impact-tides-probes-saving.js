const {sim,run,B,el2,load,set,f,strip,els,AU}=require('../harness');
const RE=4.2635e-5, ME=3.00349e-6, MM=0.0123*ME, KMS=4.74047;
const info=()=>[1,2,3,4].map(i=>strip(els['i-'+i].innerHTML||els['i-'+i].textContent)).join(' | ');
load('impact'); let fr=0; while(!/escape speed/.test(els.hint.textContent)&&fr<3000){run(5);fr+=5;}
console.log('impact after %s h: %s | bodies %d particles %d', f(sim.t*8766,3), els.hint.textContent, sim.bodies.length, sim.dust.length);
// tides time-lapse on the new moon
els.rate.fire('change',{target:{value:'d1'}}); while(sim.t*365.25<60) run(30);
{ const E=B('Early Earth'), m=sim.bodies.filter(b=>b.frag).sort((a,b)=>b.m-a.m)[0]; console.log('  day 60: %s %s Moons at %s Re, Earth day %s h', m.name, f(m.m/MM,2), f(el2(m,E).a/RE,3), f(2*Math.PI/Math.abs(E.w)*8766,3));
  set('o-tide','1e9'); els.rate.fire('change',{target:{value:'d10'}}); run(1800); const m2=sim.bodies.filter(b=>b.frag).sort((a,b)=>b.m-a.m)[0]; console.log('  tides x1e9 for %s more yr: moon at %s Re, Earth day %s h', f(sim.t-60/365.25,3), m2?f(el2(m2,E).a/RE,3):'gone', f(2*Math.PI/Math.abs(E.w)*8766,3)); set('o-tide','1'); }
// Moon stays with Earth through the Sun's old age?
load('inner','d30'); set('o-aging','1e9'); let n=0; while(B('Sun').kind!=='wd'&&n<3000){run(10);n+=10;} { const q=el2(B('Moon'),B('Earth')); console.log('after Sun -> white dwarf: Moon a=%s km e=%s around Earth; Earth a=%s AU', Math.round(q.a*AU), f(q.e,3), f(el2(B('Earth'),B('Sun')).a,4)); } set('o-aging','0');
// ---- probe
load('inner','d30'); run(5);
els.tools.fire('click',{target:{dataset:{tool:'probe'},closest(){return this}}});
const E=B('Earth'),S=B('Sun'); const vx=E.vx-S.vx, vy=E.vy-S.vy, s=Math.hypot(vx,vy), ux=vx/s, uy=vy/s, len=8.8*14;
const c=els.c; c.fire('pointerdown',{clientX:450,clientY:300}); c.fire('pointermove',{clientX:450-ux*len,clientY:300+uy*len}); run(3); c.fire('pointerup');
console.log('probe:', els.hint.textContent); run(13);
console.log('  mission: %s | target=%s | %s | %s', els['m-name'].textContent, sim.bodies.find(b=>String(b.id)===els['m-target'].value)?.name, strip(els['m-fuel'].innerHTML), els['m-pred'].textContent);
const P=B('Probe 1'); { const q=el2(P,S); console.log('  heliocentric orbit: a=%s AU e=%s aphelion=%s AU (Jupiter is at 5.2)', f(q.a,4), f(q.e,3), f(q.a*(1+q.e),4)); }
const J=B('Jupiter'); els['m-target'].fire('change',{target:{value:String(J.id)}}); run(25); console.log('  retarget Jupiter:', els['m-pred'].textContent);
sim.burn('retro',0.1); run(2); console.log('  after 0.1 km/s retro burn:', strip(els['m-fuel'].innerHTML), '|', els['m-pred'].textContent);
// scan launch dates for a real Jupiter arrival using the predictor
els.rate.fire('change',{target:{value:'d30'}});
let bestd=1e9,bestT=0; for(let k=0;k<40;k++){ run(20); const e=B('Earth'),su=B('Sun'); const wx=e.vx-su.vx, wy=e.vy-su.vy, w=Math.hypot(wx,wy), v=Math.sqrt((8.8/KMS)**2+2*sim.G*e.m/0.01); const pr=sim.predict(e.x+wx/w*0.01,e.y+wy/w*0.01,e.vx+wx/w*v,e.vy+wy/w*v,J.id,0); if(pr.best.d<bestd){bestd=pr.best.d;bestT=sim.t;} }
console.log('  scanning launch dates (prograde, 8.8 km/s): best predicted Jupiter pass %s AU when launched at t=%s yr', f(bestd,3), f(bestT,4));
// ---- save / restore / rewind
load('trojans','y1'); run(120); const code=sim.serialize(); const before={n:sim.bodies.length,d:sim.dust.length,x:B('Jupiter').x,t:sim.t};
load('empty'); const ok=sim.restore(code); console.log('save/restore: ok=%s code %d chars | bodies %d->%d particles %d->%d | Jupiter x diff %s | t %s->%s | bad code -> %s', ok, code.length, before.n, sim.bodies.length, before.d, sim.dust.length, Math.abs(B('Jupiter').x-before.x), f(before.t,4), f(sim.t,4), sim.restore('SO2:garbage'));
run(120); const t1=sim.t; els['b-rewind'].fire('pointerdown'); run(60); els['b-rewind'].fire('pointerup'); console.log('rewind: t %s -> %s yr, bodies %d particles %d', f(t1,4), f(sim.t,4), sim.bodies.length, sim.dust.length); run(60);
load('inner'); run(30); const c2=sim.serialize(); sim.restore(c2); run(30); console.log('inner save: %d chars, bodies %d, particles %d, Sun L=%s age=%s', c2.length, sim.bodies.length, sim.dust.length, f(B('Sun').L,4), f(B('Sun').age,4));
console.log('ok');
