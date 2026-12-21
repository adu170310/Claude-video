const {sim,run,B,el2,load,set,f,strip,els,AU}=require('../harness');
let T0=Date.now(); load('inner','y1'); run(600); console.log('inner at 1 yr/s: %s yr in 10 s, %s ms/frame, drift %s', f(sim.t,4), ((Date.now()-T0)/600).toFixed(2), els['s-energy'].textContent);
T0=Date.now(); load('outer','y10'); run(600); console.log('outer at 10 yr/s: %s yr in 10 s, %s ms/frame, drift %s', f(sim.t,4), ((Date.now()-T0)/600).toFixed(2), els['s-energy'].textContent);
T0=Date.now(); load('inner','d30'); run(600); console.log('inner at 30 d/s: %s ms/frame', ((Date.now()-T0)/600).toFixed(2));
T0=Date.now(); load('galilean','d1'); run(600); console.log('galilean at 1 d/s: %s d in 10 s, %s ms/frame', f(sim.t*365.25,4), ((Date.now()-T0)/600).toFixed(2));
