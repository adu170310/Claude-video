const {sim,run,B,el2,load,set,f,strip,els,AU}=require('../harness');
const info=()=>[1,2,3,4].map(i=>strip(els['i-'+i].innerHTML||els['i-'+i].textContent)).join(' | ');
// Moon: real-strength readout, then time-lapse x1e6 against tides off
load('moon','d10'); sim.follow(B('Moon').id); run(600); console.log('Moon info:', info());
sim.follow(B('Earth').id); run(24); console.log('Earth info:', info());
function moonA(tide){ load('moon','y1'); set('o-tide',tide); let acc=0,n=0,day0=2*Math.PI/B('Earth').w*365.25*24; for(let i=0;i<1200;i++){ run(1); if(i>=1080){acc+=el2(B('Moon'),B('Earth')).a;n++;} } return {a:acc/n*AU,t:sim.t,day:2*Math.PI/B('Earth').w*365.25*24,day0}; }
const a0=moonA('0'), a6=moonA('1e6');
console.log('Moon after %s yr: tides off a=%s km, tides x1e6 a=%s km -> %s km/yr at a million times real = %s cm/yr real (measured: 3.8) | Earth day %s h -> %s h', f(a0.t,3), Math.round(a0.a), Math.round(a6.a), f((a6.a-a0.a)/a6.t,3), f((a6.a-a0.a)/a6.t/1e6*1e5,3), f(a6.day0,5), f(a6.day,5));
set('o-tide','1');
// Io heating
load('galilean','d1'); sim.follow(B('Io').id); run(3000); console.log('Io info after %s d:', f(sim.t*365.25,3), info());
sim.follow(B('Europa').id); run(1200); console.log('Europa info:', info());
// Trojans
load('trojans','y10'); run(1800); { const J=B('Jupiter'),S=B('Sun'); const aj=Math.atan2(J.y-S.y,J.x-S.x); let near=0; for(const d of sim.dust){ let a=Math.atan2(d.y-S.y,d.x-S.x)-aj; a=Math.atan2(Math.sin(a),Math.cos(a)); if(Math.abs(Math.abs(a)-Math.PI/3)<0.6) near++; } console.log('trojans t=%s yr | %d of 260 left, %d within 35 deg of L4/L5', f(sim.t,4), sim.dust.length, near); }
// neutron stars
load('neutron'); console.log('NS tip:', els.hint.textContent); let fr=0; const sep0=Math.hypot(sim.bodies[0].x-sim.bodies[1].x,sim.bodies[0].y-sim.bodies[1].y)*AU; while(sim.bodies.length>1&&fr<20000){run(10);fr+=10;}
console.log('NS merged after %s min of sim time, %d frames (%s s real) from %s km | Peters formula for a circular start: 14.7 min | %s | remnant %s %s Msun', f(sim.t*365.25*1440,4), fr, Math.round(fr/60), Math.round(sep0), els.hint.textContent, sim.bodies[0].name, f(sim.bodies[0].m,4));
