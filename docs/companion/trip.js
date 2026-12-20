"use strict";
(() => {
 const A=typeof module!=="undefined"?require("./aprs-core.js"):globalThis.ZAprs;
 const GAP=120,MAX_KMH=300;
 function segment(a,b){
  const seconds=(A.stamp(b.own.utc)-A.stamp(a.own.utc))/1000;
  if(b.break_before||seconds<=0||seconds>GAP)return null;
  const m=A.distanceBearing(a.own,b.own).distance_m;
  if(m/seconds*3.6>MAX_KMH)return null;
  const moving=m>=Math.max(10,a.accuracy_m,b.accuracy_m)&&m/seconds*3.6>=1;
  return {seconds,meters:moving?m:0,moving};
 }
 function summarize(points){
  if(!points.length)return null;
  const first=A.stamp(points[0].own.utc),last=A.stamp(points.at(-1).own.utc);
  let distance=0,observed=0,moving=0,gaps=0,maxSpeed=null,minAlt=null,maxAlt=null,profile=[],part=0;
  for(let i=0;i<points.length;i++){
   const p=points[i].own;
   if(i){const s=segment(points[i-1],points[i]);if(s){observed+=s.seconds;distance+=s.meters;if(s.moving)moving+=s.seconds}else{gaps++;part++}}
   if(Number.isFinite(p.speed_kmh)&&p.speed_kmh>=0&&p.speed_kmh<=MAX_KMH)maxSpeed=Math.max(maxSpeed??0,p.speed_kmh);
   if(Number.isFinite(p.alt_m)){
    minAlt=Math.min(minAlt??p.alt_m,p.alt_m);maxAlt=Math.max(maxAlt??p.alt_m,p.alt_m);
    profile.push({seconds:(A.stamp(p.utc)-first)/1000,meters:p.alt_m,part});
   }else part++;
  }
  const elapsed=(last-first)/1000;
  return {distance_m:distance,elapsed_s:elapsed,observed_s:observed,moving_s:moving,average_kmh:observed>0?distance/observed*3.6:null,moving_average_kmh:moving>0?distance/moving*3.6:null,max_speed_kmh:maxSpeed,min_alt_m:minAlt,max_alt_m:maxAlt,profile,gaps,count:points.length};
 }
 if(typeof module!=="undefined")module.exports={segment,summarize,GAP,MAX_KMH};
 else globalThis.ZTrip={summarize};
})();