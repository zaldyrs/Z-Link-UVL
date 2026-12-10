"use strict";
(() => {
 const $=id=>document.getElementById(id),put=(v)=>{$("pwa-status").textContent=v};
 const screen=()=>location.pathname.endsWith("radio.html")?"radio":location.pathname.endsWith("aprs.html")?({"#stations-screen":"stations","#compass-screen":"compass","#tracks-screen":"tracks","#my-track":"tracks","#settings-screen":"settings"}[location.hash]||"map"):"sat";
 const mark=()=>document.querySelectorAll(".app-nav a").forEach(a=>{if(a.dataset.screen===screen())a.setAttribute("aria-current","page");else a.removeAttribute("aria-current")});
 mark();window.addEventListener("hashchange",mark);
 let light=false;try{light=localStorage.getItem("zlink-uvl-theme")==="light"}catch(_){}
 document.body.classList.toggle("light",light);
 $("theme").addEventListener("click",()=>{light=!light;document.body.classList.toggle("light",light);try{localStorage.setItem("zlink-uvl-theme",light?"light":"dark")}catch(_){}});
 let prompt=null;
 window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();prompt=e;$("install-app").disabled=false});
 window.addEventListener("appinstalled",()=>{prompt=null;$("install-app").disabled=true;put("App installed. Offline shell state is shown separately.")});
 $("install-app").addEventListener("click",async()=>{const p=prompt;if(!p)return;prompt=null;$("install-app").disabled=true;try{await p.prompt();await p.userChoice}catch(e){put("Install unavailable: "+e.message)}});
 if(!window.isSecureContext||!("serviceWorker" in navigator)){$("offline-enable").disabled=true;put("Offline app requires HTTPS or localhost and service worker support.");return}
 const state=async()=>{try{const reg=await navigator.serviceWorker.getRegistration("./");if(reg?.active){put(reg.waiting?"Update ready. Close all Navigator tabs and reopen to use it.":"Offline application shell enabled. API and map data are not cached.");$("offline-enable").textContent="Check app update"}else if(reg?.installing){put("Preparing offline application files…")}else put("Offline app not enabled. Enable to cache static application files.")}catch(e){put("Offline status unavailable: "+e.message)}};
 $("offline-enable").addEventListener("click",async()=>{const b=$("offline-enable");b.disabled=true;try{let reg=await navigator.serviceWorker.getRegistration("./");if(reg)await reg.update();else reg=await navigator.serviceWorker.register("sw.js",{scope:"./",updateViaCache:"none"});put("Preparing/checking application files…");const watch=()=>{const worker=reg.installing||reg.waiting;if(worker)worker.addEventListener("statechange",()=>{if(worker.state==="redundant")put("Offline preparation failed. Use online mode and verify hosting.");else void state()});void state()};reg.addEventListener("updatefound",watch);watch()}catch(e){put("Offline preparation failed: "+e.message)}finally{b.disabled=false}});
 navigator.serviceWorker.addEventListener("controllerchange",()=>void state());void state();
})();