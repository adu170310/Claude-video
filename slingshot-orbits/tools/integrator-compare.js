// Compares integrators on a Mercury-like orbit: how much false rotation of the orbit each adds per lap, against the
// real relativistic rotation (GR). This is how the sixth-order scheme in the game was chosen.  Run: node tools/integrator-compare.js
// Compare composition schemes on a Mercury-like Kepler orbit: spurious perihelion drift per orbit vs force evaluations per orbit
const G=4*Math.PI*Math.PI, TAU=2*Math.PI;
const schemes={
  leap:[1],
  yoshida4:[1.3512071919596578,-1.7024143839193153,1.3512071919596578],
  suzuki4:[0.4144907717943757,0.4144907717943757,-0.6579630871775028,0.4144907717943757,0.4144907717943757],
  yoshida6:(()=>{const w3=0.784513610477560,w2=0.235573213359357,w1=-1.17767998417887,w0=1-2*(w1+w2+w3);return [w3,w2,w1,w0,w1,w2,w3];})(),
};
function run(ws,stepsPerOrbit,orbits){
  const a=0.3871,e=0.2056,P=Math.sqrt(a*a*a); let x=a*(1-e),y=0,vx=0,vy=Math.sqrt(G*(1+e)/(a*(1-e)));
  const h=P/stepsPerOrbit; let ax=-G*x/Math.pow(x*x+y*y,1.5), ay=-G*y/Math.pow(x*x+y*y,1.5);
  const n=stepsPerOrbit*orbits;
  for(let i=0;i<n;i++) for(const w of ws){const hh=w*h; vx+=ax*hh/2; vy+=ay*hh/2; x+=vx*hh; y+=vy*hh; const r3=Math.pow(x*x+y*y,1.5); ax=-G*x/r3; ay=-G*y/r3; vx+=ax*hh/2; vy+=ay*hh/2;}
  const r=Math.hypot(x,y),hz=x*vy-y*vx,ex=vy*hz/G-x/r,ey=-vx*hz/G-y/r;
  return Math.atan2(ey,ex)/orbits; // rad per orbit
}
const GR=5.02e-7;
for(const [name,ws] of Object.entries(schemes)) for(const spo of [50,100,150,200,400]){
  const d=run(ws,spo,50); console.log(name.padEnd(9),'steps/orbit',String(spo).padStart(4),'evals/orbit',String(spo*ws.length).padStart(5),'drift/orbit',d.toExponential(2),'= x GR',(Math.abs(d)/GR).toExponential(1));
}
