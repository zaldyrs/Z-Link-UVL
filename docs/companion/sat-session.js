"use strict";
// Historical, operator-supplied evidence, not an attestation or live radio connection.
(() => {
 const BASE={"SO-50":436795000,"ISS-FM":437800000};
 const finite=(v,min,max)=>typeof v==="number"&&Number.isFinite(v)&&v>=min&&v<=max;
 const count=(v,max)=>Number.isInteger(v)&&v>=0&&v<=max;
 const stamp=s=>{if(typeof s!=="string"||!/(Z|[+-]\d\d:\d\d)$/.test(s)||!Number.isFinite(Date.parse(s)))throw Error("Invalid session time");return Date.parse(s)};
 function validate(d){
  if(!d||d.schema!=="zlink.sat.session.v1"||!["simulation","operator_usb"].includes(d.session_kind)||
   d.simulation!==(d.session_kind==="simulation")||typeof d.radio_io!=="boolean"||typeof d.usb_opened!=="boolean"||
   d.radio_io!==d.usb_opened||(d.simulation&&d.radio_io)||d.flash_allowed!==false||d.tx_control!==false||d.rf_reception_verified!==false)
    throw Error("Invalid session provenance");
  const start=stamp(d.started_utc),finish=stamp(d.finished_utc),expiry=stamp(d.package_valid_until_utc),p=d.plan;
  if(finish<start||finish-start>3600000||expiry<=start||!p||!Object.hasOwn(BASE,p.mode_id)||p.base_rx_hz!==BASE[p.mode_id])
   throw Error("Invalid session window or profile");
  const aos=stamp(p.aos_utc),los=stamp(p.los_utc),first=stamp(p.first_utc),last=stamp(p.last_utc);
  if(!(aos<=first&&start<=first&&first<=last&&last<los&&los<=expiry)||
     first%1000||last%1000||!count(p.remaining_samples,1801)||p.remaining_samples!==(last-first)/1000+1||
     !finite(p.max_el_deg,0,90)||typeof p.within_standby_limit!=="boolean"||
     ![p.min_rx_hz,p.max_rx_hz].every(h=>Number.isInteger(h)&&h%100===0&&Math.abs(h-p.base_rx_hz)<=30000)||
     p.min_rx_hz>p.max_rx_hz)throw Error("Invalid pass plan");
  const s=d.summary,rows=d.samples;
  if(!s||!["complete","stopped","operator_stop"].includes(s.status)||s.retry_sent!==false||
     !Array.isArray(rows)||rows.length>(d.simulation?100:1801)||rows.length>p.remaining_samples||
     (!d.simulation&&!d.usb_opened&&rows.length)||s.restore_manually_hz!==p.base_rx_hz||
     s.check_radio_display!==true||!(s.error===null||typeof s.error==="string"))
   throw Error("Invalid session summary");
  const hasCounts=Object.hasOwn(s,"verified_samples");
  if(hasCounts){
   if(!count(s.verified_samples,p.remaining_samples)||!count(s.requested_samples,p.remaining_samples)||
      s.verified_samples>s.requested_samples||!count(s.tune_attempts,s.requested_samples)||
      !count(s.verified_tunes,s.tune_attempts)||s.verified_tunes>s.verified_samples||
      (s.status==="complete"&&(s.verified_samples!==s.requested_samples||s.error!==null))||
      (!d.simulation&&s.verified_samples!==rows.length)||s.verified_samples<rows.length||
      (rows.length&&s.last_verified_hz!==rows.at(-1).verified_hz)||
      (!s.verified_samples&&s.last_verified_hz!==null))
     throw Error("Inconsistent session counters");
  }else if(d.simulation||s.status==="complete")throw Error("Missing session counters");
  if(d.simulation&&(s.radio_io!==false||s.simulation!==true||s.mode_id!==p.mode_id||s.base_rx_hz!==p.base_rx_hz||
     stamp(s.first_utc)!==first||stamp(s.last_utc)!==last||s.verified_samples!==p.remaining_samples||
     !rows.length||stamp(rows[0].utc)!==first||stamp(rows.at(-1).utc)!==last))
    throw Error("Invalid simulated replay summary");
  let previous=null,changed=0;
  for(const r of rows){
   const t=stamp(r.utc);
   if(t<first||t>last||t%1000||(previous!==null&&(t<=previous||(!d.simulation&&t-previous!==1000)))||
      r.readback_kind!==(d.simulation?"simulated":"operator_usb")||
      !finite(r.az_deg,0,360)||!finite(r.el_deg,0,90)||!Number.isInteger(r.offset_hz)||Math.abs(r.offset_hz)>30000||
      r.target_hz!==p.base_rx_hz+r.offset_hz||r.target_hz%100||r.verified_hz!==r.target_hz||
      r.target_hz<p.min_rx_hz||r.target_hz>p.max_rx_hz||typeof r.changed!=="boolean")
      throw Error("Invalid session sample");
   if(!d.simulation){
    const host=stamp(r.host_received_utc);
    if(host<start||host>finish||host<t-1000)throw Error("Invalid host readback time");
    if(r.changed)changed++;
   }else if(Object.hasOwn(r,"host_received_utc"))throw Error("Simulation cannot claim host readback");
   previous=t;
  }
  if(hasCounts&&!d.simulation&&changed!==s.verified_tunes)throw Error("Inconsistent tuning results");
  return d;
 }
 if(typeof module!=="undefined")module.exports={validate};
 if(typeof globalThis!=="undefined")globalThis.ZSatSession={validate};
})();
