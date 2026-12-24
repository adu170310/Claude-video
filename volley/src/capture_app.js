// Real app.athlo.site home screen, captured whole, then swiping the sport picker to Football. Usage: node capture_app.js OUTDIR
const {chromium,devices}=require('playwright');const o=process.argv[2];
(async()=>{const b=await chromium.launch();
const c=await b.newContext({...devices['iPhone 14 Pro'],viewport:{width:430,height:873},screen:{width:430,height:932}});
const p=await c.newPage();await p.goto('https://app.athlo.site/',{waitUntil:'load',timeout:25000});await p.waitForTimeout(4500);
// bookings are not live yet, so the one sentence that promises them is left out; everything else is the live page
await p.evaluate(()=>{for(const e of document.querySelectorAll('p'))if(/^Book courts, round up/.test(e.textContent.trim()))e.remove()});
await p.waitForTimeout(400);const io=x=>x<.5?4*x**3:1-(-2*x+2)**3/2;let k=0;const snap=()=>p.screenshot({path:`${o}/${String(k++).padStart(3,'0')}.png`});
await snap();
for(let i=1;i<=20;i++){await p.evaluate(x=>{const f=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()=='Football');let s=f.parentElement;while(s&&s.scrollWidth<=s.clientWidth+2)s=s.parentElement;s.style.scrollSnapType='none';s.style.scrollBehavior='auto';s.scrollLeft=x},215*io(i/20));await p.waitForTimeout(40);await snap()}
console.log(k,await p.evaluate(()=>JSON.stringify([...document.querySelectorAll('button')].find(e=>e.textContent.trim()=='Football').getBoundingClientRect())));
await b.close()})()
