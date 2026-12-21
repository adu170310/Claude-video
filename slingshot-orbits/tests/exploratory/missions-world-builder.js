const H=require('../play'); const {sim,run,els,B,f}=H; const RE=4.2635e-5, AU=1.495978707e8;
// trojans again
H.start('trojans',6.6); { const J=B('Jupiter'), S=B('Sun'); const jx=J.x-S.x, jy=J.y-S.y;
  for(const deg of [60,-60,52,68,-66]){ const a=deg*Math.PI/180, x=jx*Math.cos(a)-jy*Math.sin(a)+S.x, y=jx*Math.sin(a)+jy*Math.cos(a)+S.y; H.launch(x,y,-(y-S.y),(x-S.x),1); } }
H.play(3200); console.log('trojans:', H.status());
// crowd with 10 Mars-mass and 10 Earth-mass
for(const mass of ['2','3']){ H.start('crowd',2.4); els.mass.fire('change',{target:{value:mass}}); for(let i=0;i<10;i++){ const r=0.97+i*0.042, a=i*2.4; H.launch(r*Math.cos(a),r*Math.sin(a),-Math.sin(a),Math.cos(a),1); } H.play(1400); console.log('crowd, 10 planets, mass option '+mass+':', H.status(), '| bodies', sim.bodies.length); }
// ring maker: bound orbit dipping inside the Roche limit
for(const [r0,k] of [[3e-4,0.615],[3e-4,0.7],[2e-4,0.75]]){ H.start('ring',0.0009); H.launch(r0,0,0,1,k); let log=''; for(let i=0;i<4;i++){ H.play(1500); log+=` | t=${f(sim.t*365.25,3)}d: ${H.status()}`; } console.log('ring r0=%s km k=%s%s', Math.round(r0*AU), k, log); }
// two moons
H.start('ring',0.0009); H.launch(3e-4,0,0,1,0.7); H.play(1200); H.launch(-3e-4,0,0,-1,0.7); H.play(5000); console.log('ring, two moons:', H.status());
// moon maker
for(const [r0,k,mass] of [[20*RE,0.27,'2'],[20*RE,0.35,'2'],[20*RE,0.2,'2'],[20*RE,0.3,'3'],[12*RE,0.4,'2']]){ H.start('moonmaker',0.0016); els.mass.fire('change',{target:{value:mass}}); H.launch(r0,0,0,1,k); let hit=''; for(let i=0;i<1500&&!hit;i++){ run(2); if(/escape speed|sideswiped|merged/.test(els.hint.textContent)) hit=els.hint.textContent; } H.rate('d1'); H.play(2000); console.log('moonmaker k=%s mass %s: %s\n    -> %s', k, mass, hit, H.status()); }
