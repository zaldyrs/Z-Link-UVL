"use strict";
(() => {
 const A=globalThis.ZAprs,$=id=>document.getElementById(id),put=(id,v)=>{$(id).textContent=v},NS="http://www.w3.org/2000/svg";
 let data=null,selected="",generation=0;
 const el=(name,attrs={},text)=>{const n=document.createElementNS(NS,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!=null)n.textContent=text;return n};
 const distance=x=>x==null?"—":x<1000?Math.round(x)+" m":(x/1000).toFixed(2)+" km";
 const bearing=x=>x==null?"—":String(Math.round(x)%360).padStart(3,"0")+"°";
 const time=s=>new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jakarta",dateStyle:"medium",timeStyle:"medium"}).format(A.stamp(s));
 const fmt=(v,u)=>v==null?"—":Math.round(v)+" "+u;
 function render(){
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
  const history=$("history");history.replaceChildren();
  put("track-note",station?station.track.length+" imported positions · newest first":"Select a station to inspect imported positions.");
  if(station)for(const f of station.track.slice().reverse()){const tr=document.createElement("tr");for(const t of [time(f.utc),f.lat.toFixed(5),f.lon.toFixed(5),f.source]){const td=document.createElement("td");td.textContent=t;tr.append(td)}history.append(tr)}
 }
 function load(d){data=d;selected=d?.stations[0]?.callsign??"";const s=$("selected");s.replaceChildren();const empty=document.createElement("option");empty.value="";empty.textContent="No station";s.append(empty);for(const st of d?.stations??[]){const o=document.createElement("option");o.value=st.callsign;o.textContent=st.callsign;s.append(o)}s.value=selected;s.disabled=!d?.stations.length;render()}
 $("demo").addEventListener("click",()=>{generation++;$("file").value="";load(A.validate(A.demo()));put("status","DEMO ONLY — fictional stations and illustrative own position.")});
 $("clear").addEventListener("click",()=>{generation++;$("file").value="";load(null);put("status","Cleared. No data loaded.")});
 $("file").addEventListener("change",async()=>{const token=++generation;load(null);const f=$("file").files[0];if(!f){put("status","No file selected.");return}try{if(f.size>4*1024*1024)throw Error("File exceeds 4 MiB");const parsed=A.validate(JSON.parse(await f.text()));if(token!==generation)return;load(parsed);put("status",(parsed.demo?"DEMO ONLY":"IMPORTED · source not independently verified")+" · "+parsed.stations.length+" stations. No radio control.")}catch(e){if(token!==generation)return;load(null);put("status","Import rejected: "+e.message)}});
 $("selected").addEventListener("change",()=>{selected=$("selected").value;render()});
 $("range").addEventListener("change",render);$("orientation").addEventListener("change",render);
 $("theme").addEventListener("click",()=>document.body.classList.toggle("light"));
 render();
})();