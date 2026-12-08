"use strict";
// Fixed same-origin read-only endpoints; never accepts a server URL or token.
(() => {
 const PATHS=["/zlink-api/api/aprs/tracks?hours=0.5","/zlink-api/api/aprs/stations?limit=100"];
 const MAX=4*1024*1024;
 async function read(path,signal,fetcher=fetch){
  if(!PATHS.includes(path))throw Error("Unapproved API path");
  const r=await fetcher(path,{method:"GET",credentials:"same-origin",cache:"no-store",redirect:"error",signal,headers:{Accept:"application/json"}});
  if(!r.ok)throw Error("Server HTTP "+r.status);
  if(!/application\/json/i.test(r.headers.get("content-type")||""))throw Error("Expected JSON; verify authenticated server deployment");
  if(Number(r.headers.get("content-length"))>MAX)throw Error("Server response too large");
  if(!r.body?.getReader)throw Error("Streaming response unavailable");
  const reader=r.body.getReader(),decoder=new TextDecoder("utf-8",{fatal:true});
  let n=0,s="";
  try{for(;;){const {done,value}=await reader.read();if(done)break;n+=value.byteLength;if(n>MAX)throw Error("Server response too large");s+=decoder.decode(value,{stream:true})}s+=decoder.decode();return JSON.parse(s)}
  finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
 }
 async function snapshot(signal,fetcher=fetch){
  // History first, then latest positions, reducing (not eliminating) snapshot race.
  const tracks=await read(PATHS[0],signal,fetcher),stations=await read(PATHS[1],signal,fetcher);
  return {stations,tracks};
 }
 function controller({onData,onStatus,fetcher=fetch,interval=30000,timeout=12000}){
  let active=false,epoch=0,timer=null,request=null;
  function stop(reason="Live feed stopped. Last snapshot retained."){
   active=false;epoch++;clearTimeout(timer);request?.abort();request=null;onStatus(reason,false);
  }
  async function tick(id){
   if(!active||id!==epoch)return;
   const abort=new AbortController();request=abort;
   const limit=setTimeout(()=>abort.abort(),timeout);
   try{const result=await snapshot(abort.signal,fetcher);if(!active||id!==epoch)return;onData(result);onStatus("Server snapshot received · "+new Date().toLocaleTimeString()+" · refresh 30 s",true);timer=setTimeout(()=>tick(id),interval)}
   catch(e){if(active&&id===epoch)stop("Live feed stopped: "+(abort.signal.aborted?"request timed out":e.message)+". Last snapshot is not live.")}
   finally{clearTimeout(limit);if(request===abort)request=null}
  }
  function start(){if(active)return;active=true;const id=++epoch;onStatus("Requesting existing authenticated server data…",true);void tick(id)}
  return {start,stop,isActive:()=>active};
 }
 if(typeof module!=="undefined")module.exports={read,snapshot,controller,PATHS};
 else globalThis.ZAprsLive={controller};
})();