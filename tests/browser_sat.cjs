const assert=require("node:assert/strict"),fs=require("node:fs");
const core=require("../docs/sat/core.js"),lib=require("../docs/sat/vendor/satellite.min.js");
assert.deepEqual(core.gridCenter("AA00"),{latitude_deg:-89.5,longitude_deg:-179,grid:"AA00"});
assert.ok(Math.abs(core.gridCenter("JJ00AA").latitude_deg-1/48)<1e-10);
assert.throws(()=>core.gridCenter("ZZ00"));assert.throws(()=>core.profile("", "", "1","0"));
const data=JSON.parse(fs.readFileSync("sat/data/fm-aprs.json","utf8"));
const p=core.profile("OI33","","","250");
const now=Math.ceil(Date.parse(data.generated_utc)/1000)*1000;
const plan=core.plan(lib,data,p,now,24,5,["FM","APRS"]);
assert.ok(plan.passes.length>0,"expected actual catalog passes at public test grid");
for(const q of plan.passes){
 assert.ok(q.max_el_deg>=5);assert.ok(Date.parse(q.los_utc)<=Date.parse(plan.valid_until_utc));
 assert.ok(q.points.length>=2);
 for(let i=0;i<q.points.length;i++){
  const s=q.points[i];assert.ok(s.az_deg>=0&&s.az_deg<360);assert.ok(s.range_km>0);
  assert.ok(Math.abs(s.rx_corrected_hz-q.rx_hz+s.range_rate_m_s*q.rx_hz/299792458)<3);
  assert.ok(Math.abs(s.tx_corrected_hz-q.tx_hz-s.range_rate_m_s*q.tx_hz/299792458)<3);
  if(i)assert.ok(s.utc>q.points[i-1].utc);
 }
}
const fm=core.plan(lib,data,p,now,24,5,["FM"]);assert.ok(fm.passes.every(x=>x.mode==="FM"));
assert.throws(()=>core.plan(lib,data,p,now+13*3600000,24,5,["FM"]));
const bad=structuredClone(data);bad.modes[0].tle[0]=bad.modes[0].tle[0].slice(0,68)+"x";
assert.throws(()=>core.tleEpoch(bad.modes[0]));
console.log(JSON.stringify({modes:plan.modes.map(m=>m.id),passes:plan.passes.length,points:plan.passes.reduce((a,q)=>a+q.points.length,0),grid:p.grid,valid_until:plan.valid_until_utc},null,2));
console.log("Browser core tests PASS");
