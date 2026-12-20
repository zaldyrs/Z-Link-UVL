"use strict";
(() => {
 const ORIGIN="http://127.0.0.1:8766",PATH="/companion-local/v1/snapshot",MAX=512*1024;
 function validate(d){
  if(!d||d.schema!=="zlink.aprs.local.v1"||typeof d.demo!=="boolean"||
     !["ready","connecting","receiving","complete","interrupted","error"].includes(d.phase)||
     !Number.isSafeInteger(d.sequence)||d.sequence<1||!Number.isFinite(Date.parse(d.utc))||
     !/(Z|[+-]\d\d:\d\d)$/.test(d.utc)||d.protocol_verified!==false||d.tx_control!==false||d.flash_allowed!==false||
     !d.positions||d.positions.demo!==d.demo||d.positions.own!==null||
     !Array.isArray(d.positions.positions)||d.positions.positions.length>1000||
     d.positions.positions.some(p=>p.source!==(d.demo?"demo":"unknown")))
    throw Error("Invalid local snapshot");
  for(const k of ["notification_chunks","received_bytes","kiss_frames","data_frame_candidates","invalid_frames"])
   if(!Number.isInteger(d.stats?.[k])||d.stats[k]<0||d.stats[k]>65536)throw Error("Invalid local reception counters");
  if(d.stats.notification_chunks>4096||d.stats.data_frame_candidates>d.stats.kiss_frames||
      (!d.demo&&d.positions.positions.length>d.stats.data_frame_candidates))throw Error("Inconsistent local counts");
  return d;
 }
 async function read(signal){
  const r=await fetch(PATH,{method:"GET",cache:"no-store",credentials:"omit",redirect:"error",
    signal,headers:{"X-ZLink-Local":"1",Accept:"application/json"}});
  if(!r.ok||!/application\/json/i.test(r.headers.get("content-type")||""))throw Error("Local host unavailable");
  if(Number(r.headers.get("content-length"))>MAX||!r.body?.getReader)throw Error("Local response invalid");
  const rd=r.body.getReader(),dec=new TextDecoder("utf-8",{fatal:true});let n=0,s="";
  try{for(;;){const {done,value}=await rd.read();if(done)break;n+=value.byteLength;if(n>MAX)throw Error("Local snapshot too large");s+=dec.decode(value,{stream:true})}return validate(JSON.parse(s+dec.decode()))}
  finally{await rd.cancel().catch(()=>{});rd.releaseLock()}
 }
 function controller({onData,onStatus,fetchSnapshot=read,allowed=()=>location.origin===ORIGIN,interval=2000}){
  let active=false,epoch=0,timer=null,request=null,last=0;
  function stop(message="Local display stopped; last snapshot retained. Terminal controls receiver."){
   active=false;epoch++;clearTimeout(timer);request?.abort();request=null;onStatus(message,false);
  }
  async function tick(id){
   if(!active||epoch!==id)return;
   const abort=new AbortController();request=abort;const timeout=setTimeout(()=>abort.abort(),5000);
   try{
    const d=validate(await fetchSnapshot(abort.signal));if(!active||id!==epoch)return;
    if(d.sequence<last)throw Error("Receiver session changed");
    if(d.sequence!==last){onData(d);last=d.sequence}
    const label=(d.demo?"DEMO · ":"")+"Local receiver "+d.phase+" · "+d.stats.notification_chunks+" notifications · "+d.positions.positions.length+" positions";
    if(["complete","interrupted","error"].includes(d.phase)){stop(label+" · historical snapshot");return}
    onStatus(label,true);timer=setTimeout(()=>tick(id),interval);
   }catch(e){if(active&&id===epoch)stop("Local display stopped: "+(abort.signal.aborted?"timeout":e.message)+". No retry.")}
   finally{clearTimeout(timeout);if(request===abort)request=null}
  }
  function start(){if(active)return;if(!allowed()){onStatus("Open the dedicated 127.0.0.1:8766 host first.",false);return}
   active=true;last=0;const id=++epoch;onStatus("Reading local snapshots; no radio commands.",true);void tick(id)}
  return {start,stop,isActive:()=>active};
 }
 if(typeof module!=="undefined")module.exports={validate,controller};
 else globalThis.ZAprsLocal={controller};
})();
