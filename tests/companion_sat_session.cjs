"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),S=require("../docs/companion/sat-session.js");
const t=1800000000000,at=s=>new Date(t+s*1000).toISOString();
const base=437800000;
const sample={utc:at(60),target_hz:base+100,verified_hz:base+100,changed:true,az_deg:350,el_deg:20,offset_hz:100,readback_kind:"operator_usb",host_received_utc:at(60.05)};
const p={mode_id:"ISS-FM",aos_utc:at(60),los_utc:at(91),first_utc:at(60),last_utc:at(90),base_rx_hz:base,min_rx_hz:base-100,max_rx_hz:base+100,max_el_deg:20,remaining_samples:31,within_standby_limit:true};
const r={status:"stopped",verified_samples:1,requested_samples:31,tune_attempts:1,verified_tunes:1,last_verified_hz:base+100,error:"Mock deadline",retry_sent:false,restore_manually_hz:base,check_radio_display:true};
const d={schema:"zlink.sat.session.v1",session_kind:"operator_usb",simulation:false,radio_io:true,usb_opened:true,flash_allowed:false,tx_control:false,rf_reception_verified:false,started_utc:at(0),finished_utc:at(61),package_valid_until_utc:at(3600),plan:p,samples:[sample],summary:r};
assert.equal(S.validate(d).samples.length,1);
for(const patch of [{rf_reception_verified:true},{radio_io:false},{simulation:true},{usb_opened:false},{plan:{...p,base_rx_hz:145800000}},{samples:[{...sample,verified_hz:base}]},{summary:{...r,verified_samples:2}}])assert.throws(()=>S.validate({...d,...patch}));
const stopped={...d,usb_opened:false,radio_io:false,samples:[],summary:{status:"stopped",error:"Pre-open gate",retry_sent:false,restore_manually_hz:base,check_radio_display:true}};
assert.equal(S.validate(stopped).samples.length,0);
if(process.argv[2]){const replay=S.validate(JSON.parse(fs.readFileSync(process.argv[2],"utf8")));assert.equal(replay.simulation,true);assert.equal(replay.summary.status,"complete");assert.ok(replay.samples.length>0)}
console.log("Satellite session provenance, counters and report validation PASS");
