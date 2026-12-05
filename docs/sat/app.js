"use strict";
const $=id=>document.getElementById(id);
const base="https://raw.githubusercontent.com/zaldyrs/Z-Link-UVL/main/sat/data/";
let result=null,device=null,bleReport=null;
function reset(){result=null;$("json").disabled=$("tle").disabled=true;$("modes").replaceChildren();$("passes").replaceChildren();$("excluded").textContent="";$("summary").textContent="No prepared data."}
function options(){return ["method","grid","lat","lon","alt","hours","el","fm","aprs"]}
function change(){reset();$("gridGroup").hidden=$("method").value!=="grid";$("coords").hidden=$("method").value==="grid";$("status").textContent="Observer or filter changed. Calculate again."}
for(const id of options())$(id).addEventListener("change",change);
function text(tag,s,parent){const el=document.createElement(tag);el.textContent=s;parent.append(el);return el}
function download(filename,content,mime){const url=URL.createObjectURL(new Blob([content],{type:mime}));const a=document.createElement("a");a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000)}
function fmt(t){return new Date(t).toLocaleString(undefined,{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false})}
function mhz(f){return (f/1e6).toFixed(6)}
async function fetchBytes(name,max){const r=await fetch(base+name,{cache:"no-store",credentials:"omit",referrerPolicy:"no-referrer",signal:AbortSignal.timeout(25000)});if(!r.ok)throw Error(name+" HTTP "+r.status);const raw=await r.arrayBuffer();if(raw.byteLength>max)throw Error("Oversize data");return raw}
function parse(bytes){return JSON.parse(new TextDecoder().decode(bytes))}
async function load(){
 const m=parse(await fetchBytes("manifest.json",100000)),raw=await fetchBytes("fm-aprs.json",2000000),meta=m.files["fm-aprs.json"];
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",raw))).map(n=>n.toString(16).padStart(2,"0")).join("");
 if(raw.byteLength!==meta.bytes||hash!==meta.sha256)throw Error("Catalog mismatch. Retry after GitHub refresh.");
 return parse(raw)
}
function render(p){
 $("summary").textContent=p.modes.length+" eligible modes · "+p.passes.length+" passes · valid until "+fmt(p.valid_until_utc)+" (local time)";
 for(const m of p.modes){const a=text("article","",$("modes"));text("h3",m.id+" · "+m.mode,a);text("p","RX "+mhz(m.rx_hz)+" MHz  /  TX "+mhz(m.tx_hz)+" MHz"+(m.tx_ctcss_hz?"  /  CTCSS "+m.tx_ctcss_hz+" Hz":""),a);text("small","Last heard "+fmt(m.activity.last_heard_utc)+" · "+m.activity.heard_reports+" reports in 7 days. "+(m.notes||""),a)}
 for(const q of p.passes){const d=text("details","",$("passes"));text("summary",q.mode_id+" · "+fmt(q.aos_utc)+" → "+fmt(q.los_utc)+" · "+q.max_el_deg.toFixed(1)+"°"+(q.window_clipped_start||q.window_clipped_end?" · clipped":""),d);const mid=q.points.reduce((a,b)=>b.el_deg>a.el_deg?b:a,q.points[0]);text("p","Peak azimuth "+mid.az_deg+"° · RX "+mhz(mid.rx_corrected_hz)+" MHz · TX "+mhz(mid.tx_corrected_hz)+" MHz",d)}
 $("excluded").textContent=p.excluded.map(x=>x.id+": "+x.reason).join("\n")||"None";
 $("json").disabled=$("tle").disabled=!p.passes.length;
}
$("prepare").addEventListener("click",async()=>{
 reset();$("prepare").disabled=true;for(const id of options())$(id).disabled=true;
 try{
 if(!window.satellite)throw Error("SGP4 library missing. Use the built web bundle.");
 if(!window.crypto?.subtle)throw Error("Open through HTTPS or localhost.");
 const p=ZLinkCore.profile($("method").value==="grid"?$("grid").value:"",$("lat").value,$("lon").value,$("alt").value);
 if($("method").value==="grid"&&!$("grid").value.trim())throw Error("Enter a Maidenhead grid");
 const enabled=[$("fm").checked?"FM":null,$("aprs").checked?"APRS":null].filter(Boolean);
 if(!enabled.length)throw Error("Select FM or APRS");
 $("status").textContent="Downloading and checking latest catalog…";
 const data=await load();
 $("status").textContent="Calculating local passes…";
 await new Promise(r=>setTimeout(r,20));
 result=ZLinkCore.plan(window.satellite,data,p,Math.floor(Date.now()/1000)*1000,Number($("hours").value),Number($("el").value),enabled);
 render(result);$("status").textContent=result.passes.length?"Ready for preview/export. Radio unchanged.":"No eligible pass before data expiry. Change filters or refresh later.";
 }catch(e){reset();$("status").textContent=e.message}
 finally{$("prepare").disabled=false;for(const id of options())$(id).disabled=false}
});
function current(){if(!result||!result.passes.length||Date.now()>=Date.parse(result.valid_until_utc)){$("status").textContent="Package missing or expired. Recalculate.";$("json").disabled=$("tle").disabled=true;return false}return true}
$("json").onclick=()=>{if(current())download("observer.json",JSON.stringify(result,null,2),"application/json")};
$("tle").onclick=()=>{if(current()){const sats=new Map(result.modes.map(m=>[m.norad,m]));download("selected.tle",[...sats.values()].map(m=>[m.name,...m.tle].join("\n")).join("\n")+"\n","text/plain")}};
function disconnected(){$("disconnect").disabled=true;$("connect").disabled=false;$("ble").textContent+="\nDisconnected."}
$("connect").onclick=async()=>{
 $("connect").disabled=true;bleReport=null;$("report").disabled=true;
 try{
 if(!navigator.bluetooth)throw Error("Web Bluetooth unavailable. Use compatible Chrome/Edge or test Bluefy, or the Windows BLE scanner.");
 const uuids=$("uuids").value.split(",").map(x=>x.trim().toLowerCase()).filter(Boolean);
 if(!uuids.length||uuids.some(x=>!/^([0-9a-f]{4}|[0-9a-f]{8}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/.test(x)))throw Error("Enter service UUID(s) from the scanner.");
 const canonical=uuids.map(x=>x.length===4?"0000"+x+"-0000-1000-8000-00805f9b34fb":x.length===8?x+"-0000-1000-8000-00805f9b34fb":x);
 device=await navigator.bluetooth.requestDevice({acceptAllDevices:true,optionalServices:[...new Set(canonical)]});
 device.addEventListener("gattserverdisconnected",disconnected,{once:true});
 const server=await device.gatt.connect();$("disconnect").disabled=false;
 const services=await server.getPrimaryServices(),rows=[];
 for(const s of services){const ch=await s.getCharacteristics();rows.push({uuid:s.uuid,characteristics:ch.map(c=>({uuid:c.uuid,properties:["read","write","writeWithoutResponse","notify","indicate","broadcast","authenticatedSignedWrites","reliableWrite","writableAuxiliaries"].filter(k=>c.properties[k])}))})}
 bleReport={schema:"zlink.ble.discovery.v1",services:rows,note:"Authorized services only; no characteristic reads or writes; device identifier omitted"};
 $("ble").textContent=(device.name||"Selected device")+"\n"+JSON.stringify(bleReport,null,2);$("report").disabled=false;
 }catch(e){$("ble").textContent=e.message;if(device?.gatt?.connected)device.gatt.disconnect();$("connect").disabled=false;$("disconnect").disabled=true}
};
$("disconnect").onclick=()=>{if(device?.gatt?.connected)device.gatt.disconnect()};
$("report").onclick=()=>{if(bleReport)download("tyt-ble-services.json",JSON.stringify(bleReport,null,2),"application/json")};
