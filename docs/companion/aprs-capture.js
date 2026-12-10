"use strict";
// Local operator reports are not cryptographically attested radio evidence.
(() => {
 function validate(raw){
  const r=raw?.ble_observation;
  if(!r)return null;
  const count=(v,max)=>Number.isInteger(v)&&v>=0&&v<=max;
  if(raw.demo!==false||raw.own!==null||!Array.isArray(raw.positions)||raw.positions.length>1000||
     raw.positions.some(p=>p.source!=="unknown")||
     r.schema!=="zlink.ble.kiss_observation.v1"||r.diagnostic_version!=="0.2.67"||
     r.service_uuid!=="00000001-ba2a-46c9-ae49-01b0961f68bb"||
     r.notify_uuid!=="00000003-ba2a-46c9-ae49-01b0961f68bb"||
     r.simulation!==false||r.protocol_verified!==false||r.subscription_completed!==true||
     r.application_writes!==0||r.tx_control!==false||r.flash_allowed!==false||
     typeof r.connected_at_observation_end!=="boolean"||typeof r.unfinished_frame!=="boolean"||
     !["duration_complete","disconnected","capture_limit"].includes(r.end_reason)||
     !count(r.seconds_requested,180)||r.seconds_requested<5||
     typeof r.observed_seconds!=="number"||!Number.isFinite(r.observed_seconds)||r.observed_seconds<0||
     r.observed_seconds>r.seconds_requested+10||
     (r.end_reason==="duration_complete"&&(!r.connected_at_observation_end||r.observed_seconds<r.seconds_requested-.1))||
     !count(r.notification_chunks,4096)||!count(r.received_bytes,65536)||
     (r.notification_chunks===0&&r.received_bytes!==0))
   throw Error("Invalid BLE capture metadata");
  const fields=["kiss_frames","data_frame_candidates","other_frames","invalid_frames","position_candidates","unsupported_position_frames","invalid_ax25_frames","duplicate_timestamp_positions","dropped_positions"];
  if(fields.some(k=>!count(r[k],65536))||
     r.kiss_frames!==r.data_frame_candidates+r.other_frames||
     r.kiss_frames+r.invalid_frames>r.received_bytes||
     r.position_candidates!==raw.positions.length||
     r.data_frame_candidates!==r.position_candidates+r.unsupported_position_frames+r.invalid_ax25_frames+r.duplicate_timestamp_positions+r.dropped_positions)
   throw Error("Inconsistent BLE capture counts");
  return {seconds:r.observed_seconds,end:r.end_reason,notifications:r.notification_chunks,bytes:r.received_bytes,
          frames:r.kiss_frames,positions:r.position_candidates,unsupported:r.unsupported_position_frames,
          invalid:r.invalid_ax25_frames+r.invalid_frames,duplicates:r.duplicate_timestamp_positions,dropped:r.dropped_positions};
 }
 if(typeof module!=="undefined")module.exports={validate};
 if(typeof globalThis!=="undefined")globalThis.ZAprsCapture={validate};
})();
