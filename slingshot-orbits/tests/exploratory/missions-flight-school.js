const H=require('../play'); const {sim,run,els,B,f}=H;
// First orbit
H.start('orbit',2.4); H.launch(1,0,0,1,1); H.play(800); console.log('orbit:', H.status(), '| hint pill:', els.hint.textContent);
H.start('orbit',2.4); H.launch(1,0,0,1,1.2); H.play(1200); console.log('orbit, sloppier launch:', H.status());
// Goldilocks
H.start('zone',2.4); H.launch(1.0,0,0,1,1); H.launch(0,1.14,-1,0,1); H.launch(-1.28,0,0,-1,1); H.play(1700); console.log('zone:', H.status());
// Crowded house: 8 Mars-mass planets
H.start('crowd',2.4); for(let i=0;i<8;i++){ const r=0.975+i*0.052, a=i*2.4; H.launch(r*Math.cos(a),r*Math.sin(a),-Math.sin(a),Math.cos(a),1); } H.play(1400); console.log('crowd (8 Mars-mass):', H.status(), '| bodies', sim.bodies.length);
// same with Earth mass, to see that it is harder
H.start('crowd',2.4); els.mass.fire('change',{target:{value:'3'}}); for(let i=0;i<8;i++){ const r=0.975+i*0.052, a=i*2.4; H.launch(r*Math.cos(a),r*Math.sin(a),-Math.sin(a),Math.cos(a),1); } H.play(1400); console.log('crowd (8 Earth-mass):', H.status(), '| bodies', sim.bodies.length);
// A moon of your own
H.start('moon',0.005); for(const r of [0.0012,0.0021,0.0033]) H.launch(r,0,0,1,1); H.rate('d10'); H.play(900); console.log('moon:', H.status());
// Trojans
H.start('trojans',6.6); { const J=B('Jupiter'), S=B('Sun'); const jx=J.x-S.x, jy=J.y-S.y; let k=0;
  for(const deg of [60,-60,52,68,-66]){ const a=deg*Math.PI/180, x=jx*Math.cos(a)-jy*Math.sin(a)+S.x, y=jx*Math.sin(a)+jy*Math.cos(a)+S.y; H.launch(x,y,-(y-S.y),(x-S.x),1); } }
H.play(3300); console.log('trojans:', H.status());
