"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),R=require("../docs/companion/radio.js");
const d=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
assert.equal(R.validate(d).simulation,true);assert.equal(R.metrics(d).frequency_hz,433525000);
for(const patch of [{tx_control:true},{radio_io:true},{flash_allowed:true},{source:"live"},{simulation:false}])assert.throws(()=>R.validate({...d,...patch}));
const bad=structuredClone(d);bad.samples[0].frequency_hz=-1;assert.throws(()=>R.validate(bad));
const incomplete=structuredClone(d);incomplete.samples=[];Object.assign(incomplete.summary,{received:0,complete:false,error:"timeout",frequency_changes:0});assert.equal(R.metrics(R.validate(incomplete)).frequency_hz,null);
console.log("Radio report contract and rejection fixtures PASS");