"use strict";
(() => {
 const A=typeof module!=="undefined"?require("./aprs-core.js"):globalThis.ZAprs;
 const MAX_POINTS=2000,MAX_AGE=6*3600000;
 function fix(p,now=Date.now()){
  const c=p.coords;
  if(!c||!Number.isFinite(c.accuracy)||c.accuracy<0||c.accuracy>100||!Number.isFinite(p.timestamp)||p.timestamp<now-30000||p.timestamp>now+5000)throw Error("GPS fix stale or accuracy worse than 100 m");
  const own={lat:c.latitude,lon:c.longitude,utc:new Date(p.timestamp).toISOString(),source:"companion-gps"};
  if(Number.isFinite(c.altitude))own.alt_m=c.altitude;
  if(Number.isFinite(c.speed)&&c.speed>=0)own.speed_kmh=c.speed*3.6;
  if(Number.isFinite(c.heading)&&c.heading>=0&&c.heading<=360&&c.speed>=0.5)own.course_deg=c.heading;
  return {own:A.validate({schema:"zlink.aprs.positions.v1",demo:false,own,positions:[]},now).own,accuracy_m:c.accuracy};
 }
 function append(points,f,now=Date.now(),breakBefore=false){
  const t=A.stamp(f.own.utc);
  const kept=points.filter(p=>A.stamp(p.own.utc)>=now-MAX_AGE).slice(-MAX_POINTS);
  const last=kept.at(-1);
  if(last){
   const elapsed=t-A.stamp(last.own.utc);
   if(elapsed<=0)return kept;
   const meters=A.distanceBearing(last.own,f.own).distance_m;
   if(!breakBefore&&(elapsed<5000||(meters<Math.max(10,last.accuracy_m,f.accuracy_m)&&elapsed<60000)))return kept;
  }
  return [...kept,{...f,break_before:breakBefore||!!(last&&(t-A.stamp(last.own.utc)>120000))}].slice(-MAX_POINTS);
 }
 function gpx(points){
  if(!Array.isArray(points)||!points.length||points.length>MAX_POINTS)throw Error("No valid recorded GPS track");
  let last=-Infinity;
  const rows=points.map((f,i)=>{
   const p=f.own,t=A.stamp(p.utc);
   if(t<=last||!Number.isFinite(p.lat)||p.lat< -90||p.lat>90||!Number.isFinite(p.lon)||p.lon< -180||p.lon>180)throw Error("Invalid track point");
   const split=i>0&&(f.break_before||t-last>120000);
   last=t;
   const ele=Number.isFinite(p.alt_m)?"<ele>"+p.alt_m+"</ele>":"";
   return (split?'</trkseg><trkseg>':'')+'<trkpt lat="'+p.lat.toFixed(7)+'" lon="'+p.lon.toFixed(7)+'">'+ele+'<time>'+new Date(t).toISOString()+'</time></trkpt>';
  });
  return '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Z-Link UVL Navigator" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>Z-Link GPS track</name><trkseg>'+rows.join("")+'</trkseg></trk></gpx>\n';
 }
 function controller({onFix,onStatus,geo}){
  let id=null,epoch=0;
  function stop(reason="GPS tracking stopped. Last fix retained."){
   epoch++;if(id!==null)geo.clearWatch(id);id=null;onStatus(reason,false);
  }
  function start(){
   if(id!==null)return;
   if(!geo){onStatus("GPS unavailable in this browser.",false);return}
   const token=++epoch;onStatus("Requesting foreground GPS…",true);
   try{id=geo.watchPosition(p=>{if(token!==epoch)return;try{onFix(fix(p));onStatus("GPS tracking · foreground only",true)}catch(e){onStatus(e.message+" · previous fix retained",true)}},()=>{if(token===epoch)stop("GPS permission denied or fix unavailable.")},{enableHighAccuracy:true,timeout:15000,maximumAge:0})}
   catch(e){stop("GPS unavailable: "+e.message)}
  }
  return {start,stop,isActive:()=>id!==null};
 }
 if(typeof module!=="undefined")module.exports={fix,append,gpx,controller,MAX_POINTS,MAX_AGE};
 else globalThis.ZAprsGps={fix,append,gpx,controller};
})();