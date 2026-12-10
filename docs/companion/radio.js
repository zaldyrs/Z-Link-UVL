"use strict";
(() => {
 const finite=(x,min,max)=>typeof x==="number"&&Number.isFinite(x)&&x>=min&&x<=max;
 const stamp=s=>{if(typeof s!=="string"||!/(Z|[+-]\d\d:\d\d)$/.test(s)||!Number.isFinite(Date.parse(s)))throw Error("Invalid timestamp");return Date.parse(s)};
 function validate(d){
  if(!d||d.schema!=="zlink.radio.readback.v1"||d.target!=="TYT UVL-15W"||!["simulation","operator_usb_capture"].includes(d.source)||d.simulation!==(d.source==="simulation")||d.radio_io!==(d.source==="operator_usb_capture")||d.flash_allowed!==false||d.tx_control!==false||!finite(d.nominal_interval_s,.5,5))throw Error("Invalid read-only radio report");
  const start=stamp(d.started_utc),end=stamp(d.finished_utc);
  if(end<start||end-start>1200000||!Array.isArray(d.samples)||d.samples.length>120)throw Error("Invalid report duration or sample count");
  const s=d.summary;
  if(!s||!Number.isInteger(s.requested)||s.requested<1||s.requested>120||s.received!==d.samples.length||s.received>s.requested||typeof s.complete!=="boolean"||s.retry_sent!==false||s.complete!==(s.received===s.requested&&s.error===null)||(!s.complete&&(typeof s.error!=="string"||!s.error.trim())))throw Error("Invalid session summary");
  let last=start,changes=0,prev=null;
  for(let i=0;i<d.samples.length;i++){
   const r=d.samples[i],t=stamp(r.utc);
   if(r.sample!==i+1||!Number.isInteger(r.frequency_hz)||!finite(r.frequency_hz,1,999999999)||!finite(r.response_ms,0,300000)||t<last||t>end)throw Error("Invalid readback sample");
   if(prev!==null&&prev!==r.frequency_hz)changes++;prev=r.frequency_hz;last=t;
  }
  if(s.frequency_changes!==changes)throw Error("Inconsistent frequency changes");
  return d;
 }
 function metrics(d){
  const values=d.samples.map(r=>r.response_ms).sort((a,b)=>a-b),n=values.length;
  return {frequency_hz:d.samples.at(-1)?.frequency_hz??null,median_ms:n?(values[Math.floor((n-1)/2)]+values[Math.ceil((n-1)/2)])/2:null,max_ms:n?values.at(-1):null};
 }
 if(typeof module!=="undefined")module.exports={validate,metrics};
 if(typeof document==="undefined")return;
 const $=id=>document.getElementById(id),put=(id,v)=>{$(id).textContent=v},mhz=n=>(n/1e6).toFixed(6);
 const wib=s=>new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jakarta",dateStyle:"medium",timeStyle:"medium"}).format(stamp(s));
 let epoch=0;
 function clear(){for(const id of ["frequency","capture-source","capture-time","received","median","max-latency","changes","session-result"])put(id,"—");$("readbacks").replaceChildren()}
 $("clear-radio").addEventListener("click",()=>{epoch++;$("radio-file").value="";clear();put("status","No report loaded. Radio connection not open.")});
 $("radio-file").addEventListener("change",async()=>{
  const token=++epoch;clear();const f=$("radio-file").files[0];if(!f){put("status","No report selected.");return}
  try{if(f.size>256*1024)throw Error("Report exceeds 256 KiB");const d=validate(JSON.parse(await f.text()));if(token!==epoch)return;const m=metrics(d);
   put("status",d.simulation?"SIMULATION — no radio access.":"IMPORTED USB CAPTURE — historical operator-supplied readback, not a live connection.");
   put("capture-source",d.simulation?"Simulated":"Reported USB CI-T");
   put("capture-time",wib(d.finished_utc)+" WIB");
   put("frequency",m.frequency_hz===null?"—":mhz(m.frequency_hz)+" MHz");
   put("received",d.summary.received+" / "+d.summary.requested);
   put("median",d.simulation?"—":m.median_ms===null?"—":m.median_ms.toFixed(1)+" ms");
   put("max-latency",d.simulation?"—":m.max_ms===null?"—":m.max_ms.toFixed(1)+" ms");
   put("changes",String(d.summary.frequency_changes));
   put("session-result",d.summary.complete?"Capture complete":"Stopped: "+d.summary.error);
   for(const r of d.samples){const tr=document.createElement("tr");for(const v of [r.sample,wib(r.utc),mhz(r.frequency_hz),d.simulation?"—":r.response_ms.toFixed(1)]){const td=document.createElement("td");td.textContent=String(v);tr.append(td)}$("readbacks").append(tr)}
  }catch(e){if(token===epoch){clear();put("status","Import rejected: "+e.message)}}
 });
 clear();
})();