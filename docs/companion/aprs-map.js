"use strict";
(() => {
 const $=id=>document.getElementById(id);
 let map=null,overlay=null,lastOwn=null,lastStation=null,enabled=false,pack=null,packGeneration=0;
 const layers={street:{url:"https://tile.openstreetmap.org/{z}/{x}/{y}.png",max:19,credit:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',label:"OSM street map"},topo:{url:"https://tile.opentopomap.org/{z}/{x}/{y}.png",max:17,credit:'Map data: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, SRTM | Map style: &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>)',label:"OpenTopoMap · experimental topographic map"}};
 function render(own,stations,selected,ownTrack=[],waypoints=[],target=null){
  lastOwn=own;lastStation=stations.find(s=>s.callsign===selected);
  if(!map)return;
  overlay.clearLayers();
  const segments=[];for(const f of ownTrack){if(!segments.length||f.break_before)segments.push([]);segments.at(-1).push([f.own.lat,f.own.lon])}for(const line of segments)if(line.length>1)L.polyline(line,{color:"#145bd2",weight:3}).addTo(overlay);
  if(own)L.circleMarker([own.lat,own.lon],{radius:7,color:"#fff",weight:2,fillColor:"#145bd2",fillOpacity:1}).addTo(overlay).bindTooltip("Own position");
  for(const s of stations){
   const node=document.createElement("span");node.textContent=s.callsign;
   L.circleMarker([s.latest.lat,s.latest.lon],{radius:s===lastStation?8:5,color:"#fff",weight:1,fillColor:s===lastStation?"#a34012":"#226e46",fillOpacity:1}).addTo(overlay).bindTooltip(node);
  }
  if(lastStation&&lastStation.track.length>1)L.polyline(lastStation.track.map(f=>[f.lat,f.lon]),{color:"#166d91",weight:3,dashArray:"4 3"}).addTo(overlay);
  for(const w of waypoints){const n=document.createElement("span");n.textContent=w.name;L.circleMarker([w.lat,w.lon],{radius:w===target?8:5,color:"#fff",weight:2,fillColor:"#7c3aed",fillOpacity:1}).addTo(overlay).bindTooltip(n)}
  $("recenter").disabled=!lastOwn&&!lastStation;
 }
 let latest=[null,[],""];
 function update(own,stations,selected,ownTrack=[],waypoints=[],target=null){latest=[own,stations,selected,ownTrack,waypoints,target];render(...latest)}
 function follow(own){if(map&&own&&Math.abs(own.lat)<=85&&$("follow").checked)map.panTo([own.lat,own.lon],{animate:false})}
 function stop(){$("follow").checked=false;enabled=false;if(map)map.remove();map=null;overlay=null;$("geo-map").hidden=true;$("recenter").disabled=true;$("map-toggle").textContent=$("map-layer").value==="local"?"Enable offline map":"Enable online map";$("map-note").textContent="Map off. Relative plot stays available."}
 $("map-layer").addEventListener("change",stop);
 $("map-toggle").addEventListener("click",()=>{
  if(enabled){stop();return}
  const isLocal=$("map-layer").value==="local";
  if(isLocal&&!pack){$("map-note").textContent="Import an authorized local map package first.";return}
  const center=isLocal?{lat:pack.center[0],lon:pack.center[1]}:latest[0]||latest[1].find(s=>s.callsign===latest[2])?.latest;
  if(!center){$("map-note").textContent="Import a position or use companion GPS first.";return}
  if(Math.abs(center.lat)>85){$("map-note").textContent="Map unavailable near poles; use relative plot.";return}
  try{
   const layer=isLocal?{max:pack.max,min:pack.min,label:pack.name,credit:globalThis.ZOfflineMap.credit(pack)}:layers[$("map-layer").value];if(!layer)throw Error("Invalid map layer");
   $("geo-map").hidden=false;map=L.map("geo-map",{maxZoom:layer.max,minZoom:layer.min??0,worldCopyJump:true}).setView([center.lat,center.lon],isLocal?pack.max:13);
   overlay=L.layerGroup().addTo(map);
   const tiles=isLocal?new (L.GridLayer.extend({createTile:function(c,done){const tile=document.createElement("img");tile.alt="";tile.width=256;tile.height=256;const src=pack.tiles.get(c.z+"/"+c.x+"/"+c.y);if(!src){const blank=document.createElement("div");blank.style.background="#dce0d3";blank.style.color="#415047";blank.style.fontSize="12px";blank.textContent="Outside imported coverage";setTimeout(()=>done(null,blank),0);return blank}tile.onload=()=>done(null,tile);tile.onerror=()=>done(Error("Unreadable PNG"),tile);tile.src=src;return tile}}))({maxZoom:layer.max,minZoom:layer.min,attribution:layer.credit,updateWhenIdle:true,keepBuffer:1,noWrap:true}):L.tileLayer(layer.url,{maxZoom:layer.max,attribution:layer.credit,updateWhenIdle:true,keepBuffer:1});
   tiles.on("tileerror",()=>{$("map-note").textContent="Some map tiles unavailable. Relative plot remains usable."});
   tiles.addTo(map);enabled=true;$("map-toggle").textContent=isLocal?"Disable offline map":"Disable online map";$("map-note").textContent=layer.label+" · North up · "+(isLocal?"local tiles only; missing areas blank.":"online only.");
   render(...latest);map.invalidateSize();
  }catch(e){stop();$("map-note").textContent="Map unavailable: "+e.message}
 });
 $("recenter").addEventListener("click",()=>{const c=lastOwn||lastStation?.latest;if(map&&c)map.setView([c.lat,c.lon],map.getZoom())});
 $("offline-load").addEventListener("click",async()=>{
  const token=++packGeneration;
  if(!$("offline-rights").checked){$("offline-note").textContent="Confirm permission to use the tiles offline.";return}
  const f=$("offline-pack").files[0];
  if(!f||f.size>16*1024*1024){$("offline-note").textContent="Select a JSON package up to 16 MiB.";return}
  try{const next=globalThis.ZOfflineMap.validate(JSON.parse(await f.text()));if(token!==packGeneration)return;
   stop();pack=next;$("map-layer").value="local";stop();$("offline-note").textContent=pack.name+" · "+pack.tiles.size+" imported tiles · zoom "+pack.min+"–"+pack.max+" · "+pack.attribution+" | "+pack.license;
  }catch(e){if(token===packGeneration)$("offline-note").textContent="Import rejected: "+e.message}
 });
 $("offline-clear").addEventListener("click",()=>{packGeneration++;stop();pack=null;$("offline-pack").value="";$("offline-rights").checked=false;$("map-layer").value="street";stop();$("offline-note").textContent="Local map unloaded."});
 globalThis.ZAprsMap={update,stop,follow};
})();