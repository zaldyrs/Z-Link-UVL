"use strict";
(() => {
 const A=typeof module!=="undefined"?require("./aprs-core.js"):globalThis.ZAprs;
 const MAX=100;
 function waypoint(name,lat,lon){
  if(typeof name!=="string"||!name.trim()||name.trim().length>40||/[\u0000-\u001f\u007f]/.test(name))throw Error("Waypoint name must contain 1–40 printable characters");
  if(typeof lat!=="number"||!Number.isFinite(lat)||Math.abs(lat)>90||typeof lon!=="number"||!Number.isFinite(lon)||Math.abs(lon)>180)throw Error("Invalid waypoint coordinates");
  return {name:name.trim(),lat,lon};
 }
 function append(points,p){
  if(points.length>=MAX)throw Error("Maximum 100 waypoints");
  const v=waypoint(p.name,p.lat,p.lon);
  if(points.some(q=>q.name.toLowerCase()===v.name.toLowerCase()))throw Error("Waypoint name already exists");
  return [...points,v];
 }
 function guidance(own,target){return own&&target?A.distanceBearing(own,target):null}
 function xml(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]))}
 function gpx(points){if(!points.length||points.length>MAX)throw Error("No waypoint data");return '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Z-Link UVL Navigator" xmlns="http://www.topografix.com/GPX/1/1">'+points.map(p=>{const v=waypoint(p.name,p.lat,p.lon);return '<wpt lat="'+v.lat.toFixed(7)+'" lon="'+v.lon.toFixed(7)+'"><name>'+xml(v.name)+'</name></wpt>'}).join("")+'</gpx>\n'}
 if(typeof module!=="undefined")module.exports={waypoint,append,guidance,gpx,MAX};
 else globalThis.ZWaypoints={waypoint,append,guidance,gpx,MAX};
})();