"use strict";
(() => {
 const A=globalThis.ZAprs,$=id=>document.getElementById(id),put=(id,v)=>{$(id).textContent=v},NS="http://www.w3.org/2000/svg";
 let capture=null,data=null,selected="",generation=0,ownTrack=[],newSegment=true,waypoints=[],targetName="";
 const el=(name,attrs={},text)=>{const n=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!=null)n.textContent=text;return n};
 const distance=x=>x==null?"—":x<1000?Math.round(x)+" m":(x/1000).toFixed(2)+" km";
 const bearing=x=>x==null?"—":String(Math.round(x)%360).padStart(3,"0")+"°";
 const time=s=>new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jakarta",dateStyle:"medium",timeStyle:"medium"}).format(A.stamp(s));
 const fmt=(v,u)=>v==null?"—":Math.round(v)+" "+u;
 const duration=s=>[Math.floor(s/3600),Math.floor(s/60)%60,Math.floor(s)%60].map(v=>String(v).padStart(2,"0")).join(":");
 function renderTrip(){
  const t=globalThis.ZTrip.summarize(ownTrack);
  const values=t?[distance(t.distance_m),duration(t.elapsed_s),duration(t.moving_s),t.average_kmh==null?"—":t.average_kmh.toFixed(1)+" km/h",t.moving_average_kmh==null?"—":t.moving_average_kmh.toFixed(1)+" km/h",t.max_speed_kmh==null?"—":t.max_speed_kmh.toFixed(1)+" km/h"]:Array(6).fill("—");
  ["trip-distance","trip-elapsed","trip-moving","trip-avg","trip-moving-avg","trip-max"].forEach((id,i)=>put(id,values[i]));
  put("trip-note",t?t.count+" retained fixes · observed "+duration(t.observed_s)+" · "+t.gaps+" excluded gaps":"Start GPS tracking to calculate trip metrics from retained fixes.");
  put("trip-alt",t?.min_alt_m!=null?"Min "+Math.round(t.min_alt_m)+" m · Max "+Math.round(t.max_alt_m)+" m · GPS estimates":"No GPS altitude data.");
  const plot=$("trip-plot");plot.replaceChildren();if(!t?.profile.length)return;
  const min=t.min_alt_m,max=t.max_alt_m,span=Math.max(1,max-min),total=Math.max(1,t.elapsed_s);
  plot.append(el("path",{d:"M36 10V110H310",stroke:"currentColor",opacity:.4,fill:"none"}));
  plot.append(el("text",{x:32,y:16,"text-anchor":"end","font-size":10,fill:"currentColor"},Math.round(max)+"m"));
  plot.append(el("text",{x:32,y:110,"text-anchor":"end","font-size":10,fill:"currentColor"},Math.round(min)+"m"));
  plot.append(el("text",{x:36,y:126,"font-size":10,fill:"currentColor"},"0"));
  plot.append(el("text",{x:310,y:126,"text-anchor":"end","font-size":10,fill:"currentColor"},duration(t.elapsed_s)));
  let prev=null;for(const p of t.profile){const x=36+p.seconds/total*274,y=max===min?60:110-(p.meters-min)/span*100;
   if(prev&&prev.part===p.part)plot.append(el("line",{x1:prev.x,y1:prev.y,x2:x,y2:y,stroke:"var(--accent)","stroke-width":2}));
   plot.append(el("circle",{cx:x,cy:y,r:2,fill:"var(--accent)"}));prev={x,y,part:p.part};
  }
 }
 function renderWaypoints(own){
  const target=waypoints.find(w=>w.name===targetName);
  const s=$("waypoint-select");s.replaceChildren();const empty=document.createElement("option");empty.value="";empty.textContent="No waypoint";s.append(empty);
  for(const w of waypoints){const o=document.createElement("option");o.value=w.name;o.textContent=w.name;s.append(o)}
  s.value=targetName;s.disabled=!waypoints.length;$("waypoint-delete").disabled=!target;$("waypoint-export").disabled=!waypoints.length;
  $("waypoint-own").disabled=!own||own.source!=="companion-gps";
  const d=globalThis.ZWaypoints.guidance(own,target);
  put("waypoint-distance",distance(d?.distance_m));put("waypoint-bearing","True bearing "+bearing(d?.bearing_deg));
  return target;
 }
 function renderCapture(){
  $("capture-screen").hidden=!capture;
  if(!capture)return;
  const c=capture;
  put("capture-note",(c.end==="duration_complete"?"Observation complete":c.end==="disconnected"?"Observation interrupted":"Capture limit reached")+(c.notifications===0?" · No notifications received":c.positions===0?" · No supported positions decoded":" · Imported decoded positions")+". Not live.");
  for(const [id,value] of [["rx-duration",c.seconds.toFixed(1)+" s"],["rx-chunks",c.notifications],["rx-bytes",c.bytes],["rx-frames",c.frames],["rx-positions",c.positions],["rx-unsupported",c.unsupported],["rx-invalid",c.invalid],["rx-dropped",c.duplicates+c.dropped]])put(id,String(value));
 }
 function render(){
  renderCapture();
  const now=Date.now(),own=data?.own,stations=data?.stations??[],station=stations.find(s=>s.callsign===selected);
  const range=Number($("range").value),courseUp=$("orientation").value==="course"&&own?.course_deg!=null,heading=courseUp?own.course_deg:0;
  $("orientation").disabled=!own||own.course_deg==null;
  const labels=$("map-labels");labels.replaceChildren();
  for(const [dir,az] of [["N",0],["E",90],["S",180],["W",270]]){const a=(az-heading)*Math.PI/180;labels.append(el("text",{x:160+151*Math.sin(a),y:164-151*Math.cos(a)},dir))}
  const g=$("map-data");g.replaceChildren();
  put("plot-note",(courseUp?"Course up":"North up")+" · "+distance(range)+" radius · relative plot, no base map or terrain.");
  put("speed",fmt(own?.speed_kmh,"km/h"));put("alt",fmt(own?.alt_m,"m"));put("course",bearing(own?.course_deg));
  put("own-note",own?"Own position · "+own.source+" · "+A.age(own.utc,now)+" old · "+own.lat.toFixed(5)+", "+own.lon.toFixed(5):"Own position unavailable; distance and plot disabled.");
  if(own){
   if(station){
    let prev=null;
    for(const fix of station.track){const pt=A.plot(own,fix,range,heading);if(prev?.inside&&pt.inside)g.append(el("line",{x1:prev.x,y1:prev.y,x2:pt.x,y2:pt.y,stroke:"#166d91","stroke-width":2,"stroke-dasharray":"4 3"}));prev=pt}
   }
   for(const w of waypoints){const p=A.plot(own,w,range,heading);if(p.inside)g.append(el("rect",{x:p.x-4,y:p.y-4,width:8,height:8,fill:"#7c3aed",stroke:"white","stroke-width":1}))}
   g.append(el("circle",{cx:160,cy:160,r:7,fill:"#145bd2",stroke:"white","stroke-width":2}));
   if(own.course_deg!=null)g.append(el("path",{d:"M160 146L166 157 154 157Z",fill:"#145bd2",transform:"rotate("+(own.course_deg-heading)+" 160 160)"}));
   for(const s of stations){
    const p=A.plot(own,s.latest,range,heading);if(!p.inside)continue;
    g.append(el("circle",{cx:p.x,cy:p.y,r:s===station?7:5,fill:s===station?"#a34012":"#226e46",stroke:"#fff","stroke-width":1.5}));
    const x=Math.max(30,Math.min(290,p.x)),y=Math.max(22,Math.min(310,p.y+16));
    g.append(el("text",{x,y,fill:"#20382d","font-size":10,"font-weight":"bold","text-anchor":"middle","paint-order":"stroke",stroke:"#e7ebd4","stroke-width":3},s.callsign));
   }
  }
  const tbody=$("stations");tbody.replaceChildren();
  const sorted=stations.map(s=>({s,d:own?A.distanceBearing(own,s.latest):null})).sort((a,b)=>(a.d?.distance_m??Infinity)-(b.d?.distance_m??Infinity)||a.s.callsign.localeCompare(b.s.callsign));
  for(const {s,d} of sorted){
   const tr=document.createElement("tr"),cell=document.createElement("td"),b=document.createElement("button");b.textContent=s.callsign;b.setAttribute("aria-pressed",String(s===station));b.addEventListener("click",()=>{selected=s.callsign;$("selected").value=selected;render()});cell.append(b);tr.append(cell);
   for(const t of [distance(d?.distance_m),bearing(d?.bearing_deg),A.age(s.latest.utc,now),s.latest.source]){const td=document.createElement("td");td.textContent=t;tr.append(td)}tbody.append(tr)
  }
  const d=own&&station?A.distanceBearing(own,station.latest):null;
  put("distance",distance(d?.distance_m));put("bearing","True bearing "+bearing(d?.bearing_deg));
  $("needle").setAttribute("visibility",d?.bearing_deg==null?"hidden":"visible");
  if(d?.bearing_deg!=null)$("needle").setAttribute("transform","rotate("+d.bearing_deg+" 110 110)");
  put("station-note",station?station.callsign+" · "+A.age(station.latest.utc,now)+" old · reported "+station.latest.source+(now-A.stamp(station.latest.utc)>900000?" · stale (>15 min)":""):"No station selected.");
  const waypointTarget=renderWaypoints(own);
  globalThis.ZAprsMap?.update(own,stations,selected,ownTrack,waypoints,waypointTarget);
  renderTrip();
  $("track-export").disabled=!ownTrack.length;
  const ownHistory=$("own-history");ownHistory.replaceChildren();
  put("own-track-note",ownTrack.length+" recorded fixes · memory only · newest 100 shown");
  for(const f of ownTrack.slice(-100).reverse()){const tr=document.createElement("tr");for(const t of [time(f.own.utc),f.own.lat.toFixed(5),f.own.lon.toFixed(5),Math.round(f.accuracy_m)+" m"]){const td=document.createElement("td");td.textContent=t;tr.append(td)}ownHistory.append(tr)}
  const history=$("history");history.replaceChildren();
  put("track-note",station?station.track.length+" imported positions · newest first":"Select a station to inspect imported positions.");
  if(station)for(const f of station.track.slice().reverse()){const tr=document.createElement("tr");for(const t of [time(f.utc),f.lat.toFixed(5),f.lon.toFixed(5),f.source]){const td=document.createElement("td");td.textContent=t;tr.append(td)}history.append(tr)}
 }
 function load(d,preserve=false){if(!preserve)globalThis.ZAprsMap?.stop();data=d;selected=preserve&&d?.stations.some(s=>s.callsign===selected)?selected:d?.stations[0]?.callsign??"";const s=$("selected");s.replaceChildren();const empty=document.createElement("option");empty.value="";empty.textContent="No station";s.append(empty);for(const st of d?.stations??[]){const o=document.createElement("option");o.value=st.callsign;o.textContent=st.callsign;s.append(o)}s.value=selected;s.disabled=!d?.stations.length;render()}
 const live=globalThis.ZAprsLive.controller({onData:({stations,tracks})=>{
  capture=null;
  const result=globalThis.ZAprsServer.adapt(stations,tracks,data?.demo?null:data?.own??null);
  load(result.normalized,true);
  put("status","Server snapshot · "+result.normalized.stations.length+" stations · "+result.omitted+" without coordinates omitted. Reported sources only.");
 },onStatus:(msg,active)=>{put("live-note",msg);$("live").disabled=active;$("live-stop").disabled=!active}});
 const watch=globalThis.ZAprsGps.controller({geo:navigator.geolocation,onFix:f=>{
  if(data?.demo)throw Error("Clear demo before GPS");
  data={demo:false,stations:data?.stations??[],own:f.own};
  const updated=globalThis.ZAprsGps.append(ownTrack,f,Date.now(),newSegment);
  if(updated.at(-1)?.own.utc===f.own.utc)newSegment=false;ownTrack=updated;render();globalThis.ZAprsMap?.follow(f.own);
 },onStatus:(msg,active)=>{put("gps-note",msg);$("gps-watch").disabled=active;$("gps-stop").disabled=!active;$("gps").disabled=active}});
 const local=globalThis.ZAprsLocal.controller({onData:d=>{
  capture=null;
  if(d.demo){watch.stop();ownTrack=[];newSegment=true;}
  const raw={...d.positions,own:d.demo?null:data?.demo?null:data?.own??null};
  load(A.validate(raw),true);
  put("status",(d.demo?"DEMO ONLY":"LOCAL RECEIVER · reported source unknown")+" · "+d.phase+" · "+d.positions.positions.length+" positions · no radio control.");
 },onStatus:(msg,active)=>{put("local-note",msg);$("local-start").disabled=active;$("local-stop").disabled=!active;}});
 function resetSources(){capture=null;local.stop();live.stop();watch.stop();ownTrack=[];newSegment=true;}
 $("local-start").addEventListener("click",()=>{
  if(location.origin!=="http://127.0.0.1:8766"){put("local-note","Open the dedicated 127.0.0.1:8766 host first.");return;}
  if(document.hidden)return;
  resetSources();generation++;load(null);local.start();
 });
 $("local-stop").addEventListener("click",()=>local.stop());
 $("live").addEventListener("click",()=>{
  if(data?.demo){put("live-note","Clear demo before live server access.");return}
  if(document.hidden){put("live-note","Keep this page visible.");return}
  local.stop();generation++;live.start();
 });
 $("live-stop").addEventListener("click",()=>live.stop());
 $("gps-watch").addEventListener("click",()=>{
  if(data?.demo||document.hidden){put("gps-note","Clear demo and keep the page visible.");return}
  generation++;newSegment=true;globalThis.ZAprsMap?.stop();watch.start();
 });
 $("gps-stop").addEventListener("click",()=>watch.stop());
 $("track-clear").addEventListener("click",()=>{ownTrack=[];newSegment=true;render()});
 $("track-export").addEventListener("click",()=>{if(!ownTrack.length)return;const xml=globalThis.ZAprsGps.gpx(ownTrack);const u=URL.createObjectURL(new Blob([xml],{type:"application/gpx+xml"}));const a=document.createElement("a");a.href=u;a.download="zlink-gps-track-"+new Date().toISOString().replace(/[:.]/g,"-")+".gpx";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)});
 document.addEventListener("visibilitychange",()=>{if(document.hidden){generation++;if(local.isActive())local.stop("Local display paused: page hidden. Receiver terminal is independent.");if(live.isActive())live.stop("Live feed paused: page hidden. Restart manually.");if(watch.isActive())watch.stop("GPS stopped: page hidden. Restart manually.")}});
 window.addEventListener("pagehide",()=>{generation++;local.stop();live.stop();watch.stop()});
 $("demo").addEventListener("click",()=>{resetSources();generation++;$("file").value="";load(A.validate(A.demo()));put("status","DEMO ONLY — fictional stations and illustrative own position.")});
 $("clear").addEventListener("click",()=>{resetSources();generation++;$("file").value="";load(null);put("status","Cleared. No data loaded.")});
 $("file").addEventListener("change",async()=>{resetSources();const token=++generation;load(null);const f=$("file").files[0];if(!f){put("status","No file selected.");return}try{if(f.size>4*1024*1024)throw Error("File exceeds 4 MiB");const raw=JSON.parse(await f.text()),parsed=A.validate(raw),observed=globalThis.ZAprsCapture.validate(raw);if(token!==generation)return;capture=observed;load(parsed);put("status",(observed?"IMPORTED BLE CAPTURE · not live":parsed.demo?"DEMO ONLY":"IMPORTED · source not independently verified")+" · "+parsed.stations.length+" stations. No radio control.")}catch(e){if(token!==generation)return;load(null);put("status","Import rejected: "+e.message)}});
 $("server-import").addEventListener("click",async()=>{
  resetSources();const token=++generation;load(null);$("file").value="";
  try{
   const st=$("server-stations").files[0],tr=$("server-tracks").files[0];
   if(!st||st.size>4*1024*1024||(tr&&tr.size>4*1024*1024))throw Error("Select station JSON; each file must be at most 4 MiB");
   const result=globalThis.ZAprsServer.adapt(JSON.parse(await st.text()),tr?JSON.parse(await tr.text()):{tracks:{}});
   if(token!==generation)return;load(result.normalized);
   put("status","Imported ZLINK-V11 snapshot · "+result.normalized.stations.length+" stations · "+result.omitted+" without position omitted. Not live.");
  }catch(e){if(token!==generation)return;load(null);put("status","Server import rejected: "+e.message)}
 });
 $("gps").addEventListener("click",()=>{
  if(data?.demo||document.hidden){put("gps-note","Clear demo data and keep this page visible before using real GPS.");return}
  if(!navigator.geolocation){put("gps-note","Location is unavailable in this browser.");return}
  const token=++generation;put("gps-note","Requesting device location…");
  navigator.geolocation.getCurrentPosition(p=>{
   if(token!==generation)return;
   try{
    const c=p.coords,own={lat:c.latitude,lon:c.longitude,utc:new Date(p.timestamp).toISOString(),source:"companion-gps"};
    if(Number.isFinite(c.altitude))own.alt_m=c.altitude;
    if(Number.isFinite(c.speed))own.speed_kmh=c.speed*3.6;
    if(Number.isFinite(c.heading))own.course_deg=c.heading;
    const raw={schema:"zlink.aprs.positions.v1",demo:false,own,positions:(data?.stations??[]).flatMap(s=>s.track)};
    const next=A.validate(raw);globalThis.ZAprsMap?.stop();data=next;render();
    put("gps-note","Companion position captured once · estimated accuracy "+Math.round(c.accuracy)+" m. Online map disabled until enabled again.");
   }catch(e){put("gps-note","GPS rejected: "+e.message)}
  },()=>{if(token===generation)put("gps-note","Location permission denied or fix unavailable.");},{enableHighAccuracy:true,timeout:10000,maximumAge:0});
 });
 $("waypoint-own").addEventListener("click",()=>{const own=data?.own;if(own?.source!=="companion-gps")return;$("waypoint-lat").value=own.lat;$("waypoint-lon").value=own.lon;put("waypoint-note","Copied last companion GPS fix; check its age before adding.")});
 $("waypoint-add").addEventListener("click",()=>{
  try{const lat=$("waypoint-lat").value,lon=$("waypoint-lon").value;if(!lat.trim()||!lon.trim())throw Error("Enter both coordinates");
   const w=globalThis.ZWaypoints.waypoint($("waypoint-name").value,Number(lat),Number(lon));
   waypoints=globalThis.ZWaypoints.append(waypoints,w);targetName=w.name;render();put("waypoint-note","Added "+w.name+" · session only.");
  }catch(e){put("waypoint-note",e.message)}
 });
 $("waypoint-select").addEventListener("change",()=>{targetName=$("waypoint-select").value;render()});
 $("waypoint-delete").addEventListener("click",()=>{waypoints=waypoints.filter(w=>w.name!==targetName);targetName="";render();put("waypoint-note","Selected waypoint deleted.")});
 $("waypoint-export").addEventListener("click",()=>{if(!waypoints.length)return;const u=URL.createObjectURL(new Blob([globalThis.ZWaypoints.gpx(waypoints)],{type:"application/gpx+xml"}));const a=document.createElement("a");a.href=u;a.download="zlink-waypoints.gpx";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000)});
 const storageKey="zlink-uvl-nav-v1:"+new URL("./",location.href).pathname;
 $("nav-save").addEventListener("click",()=>{
  try{if(data?.demo)throw Error("Clear demo before saving personal navigation data");const value=globalThis.ZLocalNav.serialize(waypoints,ownTrack);localStorage.setItem(storageKey,value);put("nav-storage-note","Saved "+waypoints.length+" waypoints and "+ownTrack.length+" GPS fixes locally. No upload.")}
  catch(e){put("nav-storage-note","Save failed: "+e.message)}
 });
 $("nav-restore").addEventListener("click",()=>{
  try{const saved=globalThis.ZLocalNav.parse(localStorage.getItem(storageKey));if((waypoints.length||ownTrack.length)&&!window.confirm("Replace current waypoints and track with saved data?"))return;
   generation++;resetSources();waypoints=saved.waypoints;targetName="";ownTrack=saved.track;newSegment=true;load(null);
   put("status","Restored historical local navigation snapshot. No live position or station data restored.");
   put("nav-storage-note","Restored "+waypoints.length+" waypoints and "+ownTrack.length+" historical fixes · "+time(saved.saved_utc)+" WIB. Next GPS recording starts a new segment.");
  }catch(e){put("nav-storage-note","Restore failed: "+e.message)}
 });
 $("nav-delete").addEventListener("click",()=>{try{localStorage.removeItem(storageKey);put("nav-storage-note","Saved snapshot removed. Current in-memory data unchanged.")}catch(e){put("nav-storage-note","Delete failed: "+e.message)}});
 $("selected").addEventListener("change",()=>{selected=$("selected").value;render()});
 $("range").addEventListener("change",render);$("orientation").addEventListener("change",render);
 
 render();
})();