"use strict";
const VERSION="0.2.70";
const ASSETS=["index.html","aprs.html","radio.html","radio.js","shell.css","pwa-shell.js","manifest.webmanifest","icon-192.png","icon-512.png","satellite.js","sat-session.js","aprs-core.js","aprs-capture.js","aprs-local.js","aprs-server.js","aprs-map.js","aprs-live.js","aprs-gps.js","trip.js","waypoints.js","offline-map.js","local-nav.js","aprs.js","vendor/leaflet/leaflet.js","vendor/leaflet/leaflet.css"];
function keyFor(method,url,scope){
 if(method!=="GET")return null;
 const u=new URL(url),s=new URL(scope);
 if(u.origin!==s.origin||u.search||u.hash||!u.pathname.startsWith(s.pathname))return null;
 const rel=u.pathname.slice(s.pathname.length)||"index.html";
 return ASSETS.includes(rel)?new URL(rel,s).href:null;
}
function cacheName(scope){return "zlink-uvl-shell:"+new URL(scope).pathname+":"+VERSION}
async function checkedResponse(url,asset,fetcher){
 const r=await fetcher(url,{method:"GET",credentials:"same-origin",cache:"reload",redirect:"error"});
 if(!r.ok||r.status!==200||r.redirected||r.url!==url||/\bno-store\b/i.test(r.headers.get("cache-control")||""))throw Error("Static asset unavailable: "+asset);
 const type=(r.headers.get("content-type")||"").toLowerCase();
 if(asset.endsWith(".html")){if(!type.includes("text/html")||!(await r.clone().text()).includes('href="manifest.webmanifest"'))throw Error("Unexpected HTML: "+asset)}
 else if(asset.endsWith(".js")&&!/(javascript|ecmascript)/.test(type))throw Error("Unexpected JS type: "+asset);
 else if(asset.endsWith(".css")&&!type.includes("text/css"))throw Error("Unexpected CSS type: "+asset);
 else if(asset.endsWith(".png")&&!type.includes("image/png"))throw Error("Unexpected icon type: "+asset);
 else if(asset.endsWith(".webmanifest")){const m=await r.clone().json();if(m.name!=="Z-Link UVL Navigator"||m.scope!=="./")throw Error("Unexpected manifest")}
 return r;
}
if(typeof module!=="undefined")module.exports={ASSETS,VERSION,keyFor,cacheName,checkedResponse};
if(typeof self!=="undefined"&&self.registration){
 const scope=self.registration.scope,name=cacheName(scope),prefix=name.slice(0,name.lastIndexOf(":")+1);
 self.addEventListener("install",event=>event.waitUntil((async()=>{const c=await caches.open(name);try{for(const a of ASSETS){const u=new URL(a,scope).href;await c.put(u,await checkedResponse(u,a,fetch))}}catch(e){await caches.delete(name);throw e}})()));
 self.addEventListener("activate",event=>event.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith(prefix)&&k!==name)await caches.delete(k);await self.clients.claim()})()));
 self.addEventListener("fetch",event=>{
  const key=keyFor(event.request.method,event.request.url,scope);
  if(!key)return;
  event.respondWith((async()=>{const c=await caches.open(name),hit=await c.match(key);return hit||fetch(event.request)})());
 });
}
