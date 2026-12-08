"use strict";
// ZLINK-V11 stations/tracks GET response adapter. No network or credentials.
const A=typeof module!=="undefined"?require("./aprs-core.js"):globalThis.ZAprs;
function utc(s){
 if(typeof s!=="string")throw Error("Missing server timestamp");
 // Existing server SQLite timestamps are UTC; accept only exact SQL/ISO forms.
 const m=/^(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d:\d\d)(?:\.(\d{1,6}))?$/.exec(s);
 const normalized=m?m[1]+"T"+m[2]+(m[3]?"."+m[3]:"")+"Z":s;
 const t=A.stamp(normalized);return new Date(t).toISOString();
}
function adapt(stations,tracks={tracks:{}},own=null,now=Date.now()){
 if(!stations||!Array.isArray(stations.stations)||stations.stations.length>1000||!tracks||!tracks.tracks||typeof tracks.tracks!=="object"||Array.isArray(tracks.tracks))throw Error("Expected ZLINK-V11 station and track responses");
 const positions=[],seen=new Set();let omitted=0;
 for(const s of stations.stations){
  if(!s||typeof s.full_callsign!=="string"||!/^[A-Z0-9]{1,6}(?:-(?:[0-9]|1[0-5]))?$/.test(s.full_callsign)||seen.has(s.full_callsign))throw Error("Invalid/duplicate server callsign");
  seen.add(s.full_callsign);
  if(s.latitude==null||s.longitude==null){omitted++;continue}
  const latest={callsign:s.full_callsign,lat:s.latitude,lon:s.longitude,utc:utc(s.last_heard),source:s.source_type==="APRS_IS"?"internet":"unknown"};
  for(const [from,to] of [["altitude_m","alt_m"],["speed_kph","speed_kmh"],["course_deg","course_deg"]])if(s[from]!=null)latest[to]=s[from];
  const list=Object.prototype.hasOwnProperty.call(tracks.tracks,s.full_callsign)?tracks.tracks[s.full_callsign]:[];
  if(!Array.isArray(list)||list.length>10000)throw Error("Invalid history");
  for(const p of list){
   if(!p)throw Error("Invalid track point");
   if(p.latitude==null||p.longitude==null)continue;
   const t=utc(p.timestamp_received);
   // Tracks have no source_type; do not infer provenance from the latest packet.
   if(A.stamp(t)>A.stamp(latest.utc))throw Error("History newer than station snapshot; refresh both");
   if(t===latest.utc){if(p.latitude!==latest.lat||p.longitude!==latest.lon)throw Error("Conflicting latest track position");continue}
   positions.push({callsign:s.full_callsign,lat:p.latitude,lon:p.longitude,utc:t,source:"unknown"});
   if(positions.length>=10000)throw Error("Too many positions; use shorter history");
  }
  positions.push(latest);if(positions.length>10000)throw Error("Too many positions");
 }
 const raw={schema:"zlink.aprs.positions.v1",demo:false,own,positions};
 return {raw,normalized:A.validate(raw,now),omitted};
}
if(typeof module!=="undefined")module.exports={adapt,utc};
if(typeof globalThis!=="undefined")globalThis.ZAprsServer={adapt,utc};
