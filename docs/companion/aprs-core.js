"use strict";
// Local normalized APRS positions, not a raw packet decoder or radio interface.
const R=6371008.8, rad=x=>x*Math.PI/180, deg=x=>x*180/Math.PI;
const finite=(v,min,max)=>typeof v==="number"&&Number.isFinite(v)&&v>=min&&v<=max;
const delta=(a,b)=>((b-a+540)%360)-180;
const stamp=s=>{if(typeof s!=="string"||!/(Z|[+-]\d\d:\d\d)$/.test(s)||!Number.isFinite(Date.parse(s)))throw Error("Timestamp needs UTC offset");return Date.parse(s)};
const SOURCES=["rf","internet","satellite-rf","satellite-internet","unknown","demo"];
function position(p,now){
 if(!p||!finite(p.lat,-90,90)||!finite(p.lon,-180,180)||stamp(p.utc)>now+300000)throw Error("Invalid position or future timestamp");
 const out={lat:p.lat,lon:p.lon,utc:p.utc};
 for(const [key,min,max] of [["alt_m",-500,30000],["speed_kmh",0,2000],["course_deg",0,360]]){
  if(p[key]!=null){if(!finite(p[key],min,max))throw Error("Invalid "+key);out[key]=p[key]===360&&key==="course_deg"?0:p[key]}
 }return out
}
function validate(d,now=Date.now()){
 if(!d||d.schema!=="zlink.aprs.positions.v1"||typeof d.demo!=="boolean"||!Array.isArray(d.positions)||d.positions.length>10000)throw Error("Expected normalized APRS positions v1");
 const own=d.own==null?null:position(d.own,now);
 if(own){if(!["companion-gps","manual","demo","unknown"].includes(d.own.source)||((d.own.source==="demo")!==d.demo))throw Error("Invalid own position source");own.source=d.own.source}
 const map=new Map();
 for(const p of d.positions){
  if(!p||typeof p.callsign!=="string"||!/^[A-Z0-9]{1,6}(?:-(?:[0-9]|1[0-5]))?$/.test(p.callsign)||!SOURCES.includes(p.source)||(p.source==="demo")!==d.demo)throw Error("Invalid station or source");
  const fix={...position(p,now),callsign:p.callsign,source:p.source};
  let list=map.get(fix.callsign);if(!list){list=[];map.set(fix.callsign,list)}list.push(fix)
 }
 const stations=Array.from(map,([callsign,list])=>{
  list.sort((a,b)=>stamp(a.utc)-stamp(b.utc));
  // Same-time duplicate reports are allowed only if position/source/telemetry agree.
  const track=[];for(const f of list){const last=track[track.length-1];if(last&&stamp(last.utc)===stamp(f.utc)){if(JSON.stringify(last)!==JSON.stringify(f))throw Error("Conflicting station reports");continue}track.push(f)}
  return {callsign,latest:track[track.length-1],track};
 });
 return {demo:d.demo,own,stations};
}
function distanceBearing(a,b){
 const p1=rad(a.lat),p2=rad(b.lat),dl=rad(delta(a.lon,b.lon)),dp=p2-p1;
 const h=Math.sin(dp/2)**2+Math.cos(p1)*Math.cos(p2)*Math.sin(dl/2)**2;
 const distance=2*R*Math.asin(Math.sqrt(Math.max(0,Math.min(1,h))));
 const y=Math.sin(dl)*Math.cos(p2),x=Math.cos(p1)*Math.sin(p2)-Math.sin(p1)*Math.cos(p2)*Math.cos(dl);
 return {distance_m:distance,bearing_deg:Math.hypot(x,y)<1e-12?null:(deg(Math.atan2(y,x))+360)%360};
}
function plot(center,p,range,heading=0){
 // Azimuthal equidistant relative plot, no terrain or base-map claim.
 const v=distanceBearing(center,p),a=rad((v.bearing_deg??0)-heading),r=v.distance_m/range*140;
 return {x:160+r*Math.sin(a),y:160-r*Math.cos(a),inside:r<=140};
}
function age(utc,now=Date.now()){const sec=Math.floor((now-stamp(utc))/1000);return sec<0?"Future clock":sec<60?sec+"s":sec<3600?Math.floor(sec/60)+"m":Math.floor(sec/3600)+"h"}
function demo(now=Date.now()){
 const at=s=>new Date(now-s*1000).toISOString();
 return {schema:"zlink.aprs.positions.v1",demo:true,own:{lat:-6.6,lon:106.8,utc:at(3),source:"demo",alt_m:286,speed_kmh:24,course_deg:45},positions:[
 {callsign:"DEMO1-1",lat:-6.61,lon:106.78,utc:at(300),source:"demo"},
 {callsign:"DEMO1-1",lat:-6.59,lon:106.78,utc:at(50),source:"demo"},
 {callsign:"DEMO2-2",lat:-6.585,lon:106.825,utc:at(35),source:"demo"},
 {callsign:"DEMO3-3",lat:-6.63,lon:106.82,utc:at(160),source:"demo"}]};
}
if(typeof module!=="undefined")module.exports={validate,distanceBearing,plot,age,demo,stamp};
if(typeof globalThis!=="undefined")globalThis.ZAprs={validate,distanceBearing,plot,age,demo,stamp};
