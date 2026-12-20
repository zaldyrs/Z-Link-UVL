"use strict";
(() => {
 const A=typeof module!=="undefined"?require("./aprs-core.js"):globalThis.ZAprs;
 const W=typeof module!=="undefined"?require("./waypoints.js"):globalThis.ZWaypoints;
 const MAX=1024*1024;
 function validate(p,now=Date.now()){
  if(!p||p.schema!=="zlink.local.navigation.v1"||!Array.isArray(p.waypoints)||!Array.isArray(p.track)||p.track.length>2000)throw Error("Invalid saved navigation snapshot");
  const saved=A.stamp(p.saved_utc);if(saved>now+5000)throw Error("Snapshot time is in the future");
  let waypoints=[];for(const w of p.waypoints)waypoints=W.append(waypoints,w);
  let last=-Infinity;
  const track=p.track.map(f=>{
   if(!f||!f.own||f.own.source!=="companion-gps"||!Number.isFinite(f.accuracy_m)||f.accuracy_m<0||f.accuracy_m>100||typeof f.break_before!=="boolean")throw Error("Invalid recorded fix");
   const t=A.stamp(f.own.utc);if(t<=last||t>saved+5000)throw Error("Invalid track ordering or timestamp");last=t;
   const own=A.validate({schema:"zlink.aprs.positions.v1",demo:false,own:f.own,positions:[]},now).own;
   return {own,accuracy_m:f.accuracy_m,break_before:f.break_before};
  });
  return {schema:p.schema,saved_utc:p.saved_utc,waypoints,track};
 }
 function serialize(waypoints,track,now=Date.now()){
  const p=validate({schema:"zlink.local.navigation.v1",saved_utc:new Date(now).toISOString(),waypoints,track},now);
  const s=JSON.stringify(p);if(s.length>MAX)throw Error("Navigation snapshot too large");return s;
 }
 function parse(s,now=Date.now()){if(typeof s!=="string"||s.length>MAX)throw Error("No valid saved snapshot");return validate(JSON.parse(s),now)}
 if(typeof module!=="undefined")module.exports={serialize,parse,validate,MAX};
 else globalThis.ZLocalNav={serialize,parse,MAX};
})();