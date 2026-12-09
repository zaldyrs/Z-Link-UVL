"use strict";
const assert=require("node:assert/strict"),L=require("../docs/companion/aprs-local.js"),A=require("../docs/companion/aprs-core.js");
const d={schema:"zlink.aprs.local.v1",demo:true,phase:"receiving",sequence:1,utc:new Date().toISOString(),protocol_verified:false,tx_control:false,flash_allowed:false,stats:{notification_chunks:1,received_bytes:0,kiss_frames:0,data_frame_candidates:0,invalid_frames:0},positions:{schema:"zlink.aprs.positions.v1",demo:true,own:null,positions:[{callsign:"DEMO1-2",lat:0.01,lon:0,utc:new Date().toISOString(),source:"demo"}]}};
assert.equal(A.validate(L.validate(d).positions).stations.length,1);
for(const patch of [{tx_control:true},{flash_allowed:true},{protocol_verified:true},{phase:"transmit"},{demo:false}])assert.throws(()=>L.validate({...d,...patch}));
(async()=>{const got=[],status=[];let n=0;const controller=L.controller({allowed:()=>true,interval:5,fetchSnapshot:async()=>({...d,sequence:++n,phase:n===2?"complete":"receiving"}),onData:x=>got.push(x.phase),onStatus:(msg,active)=>status.push(active)});
controller.start();for(let i=0;i<100&&controller.isActive();i++)await new Promise(r=>setTimeout(r,5));assert.deepEqual(got,["receiving","complete"]);assert.equal(controller.isActive(),false);
let touched=false;const denied=L.controller({allowed:()=>false,fetchSnapshot:async()=>{touched=true;return d},onData:()=>{},onStatus:()=>{}});denied.start();assert.equal(touched,false);console.log("Local snapshot validation and lifecycle PASS")})().catch(e=>{console.error(e);process.exitCode=1});
