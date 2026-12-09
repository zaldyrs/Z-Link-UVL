"use strict";
const assert=require("node:assert/strict"),C=require("../docs/companion/aprs-capture.js"),A=require("../docs/companion/aprs-core.js");
const raw={schema:"zlink.aprs.positions.v1",demo:false,own:null,positions:[],ble_observation:{schema:"zlink.ble.kiss_observation.v1",diagnostic_version:"0.2.67",service_uuid:"00000001-ba2a-46c9-ae49-01b0961f68bb",notify_uuid:"00000003-ba2a-46c9-ae49-01b0961f68bb",simulation:false,protocol_verified:false,subscription_completed:true,application_writes:0,tx_control:false,flash_allowed:false,connected_at_observation_end:true,unfinished_frame:false,end_reason:"duration_complete",seconds_requested:120,observed_seconds:120,notification_chunks:0,received_bytes:0,kiss_frames:0,data_frame_candidates:0,other_frames:0,invalid_frames:0,position_candidates:0,unsupported_position_frames:0,invalid_ax25_frames:0,duplicate_timestamp_positions:0,dropped_positions:0}};
assert.equal(C.validate(raw).notifications,0);assert.equal(A.validate(raw).stations.length,0);
assert.equal(C.validate({}),null);
for(const patch of [{application_writes:1},{protocol_verified:true},{position_candidates:1},{observed_seconds:2},{kiss_frames:1},{notification_chunks:-1},{connected_at_observation_end:false}]){
 assert.throws(()=>C.validate({...raw,ble_observation:{...raw.ble_observation,...patch}}));
}
const p=structuredClone(raw);p.positions=[{callsign:"TEST1-2",lat:-6.6,lon:106.8,utc:new Date().toISOString(),source:"unknown"}];Object.assign(p.ble_observation,{notification_chunks:2,received_bytes:40,kiss_frames:1,data_frame_candidates:1,position_candidates:1});
assert.equal(C.validate(p).positions,1);assert.equal(A.validate(p).stations.length,1);
p.positions[0].source="rf";assert.throws(()=>C.validate(p));
console.log("BLE capture consistency and provenance PASS");