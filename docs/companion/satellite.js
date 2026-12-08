"use strict";
const MAX_FILE=4*1024*1024;
const num=(x,min,max)=>typeof x==="number"&&Number.isFinite(x)&&x>=min&&x<=max;
const date=s=>{if(typeof s!=="string"||!/(Z|[+-]\d\d:\d\d)$/.test(s)||!Number.isFinite(Date.parse(s)))throw Error("Invalid report timestamp");return Date.parse(s)};
function validate(d){
  if(!d||d.schema!=="zlink.companion.readiness.v1"||d.radio_io!==false||d.flash_allowed!==false||!Array.isArray(d.passes)||d.passes.length>2000)throw Error("Expected offline Z-Link readiness report");
  const generated=date(d.generated_utc),evaluated=date(d.evaluated_utc),expiry=date(d.valid_until_utc);
  if(!(generated<=evaluated&&evaluated<expiry&&expiry-generated<=108000000))throw Error("Invalid validity window");
  for(const p of d.passes){
    if(!p||typeof p.mode_id!=="string"||p.mode_id.length>80||!["FM","APRS"].includes(p.mode)||!num(p.max_el_deg,0,90)||!num(p.base_rx_hz,136000000,470000000)||typeof p.rx_controller_profile!=="boolean"||!(date(p.aos_utc)<date(p.los_utc)))throw Error("Invalid pass");
  }
  const r=d.offline_replay;
  if(r!==null){
    if(!r||r.radio_io!==false||r.simulation!==true||!Array.isArray(r.snapshots)||!r.snapshots.length||r.snapshots.length>100||!["SO-50","ISS-FM"].includes(r.mode_id)||!num(r.base_rx_hz,400000000,470000000))throw Error("Invalid replay; regenerate report with v0.2.53");
    let last=-Infinity;
    for(const s of r.snapshots){
      const t=date(s.utc);
      if(t<=last||s.readback_kind!=="simulated"||!num(s.az_deg,0,360)||!num(s.el_deg,0,90)||!num(s.offset_hz,-30000,30000)||s.target_hz!==r.base_rx_hz+s.offset_hz||s.verified_hz!==s.target_hz)throw Error("Invalid simulated sample");
      last=t;
    }
  }
  return d;
}
function polar(az,el){const a=az*Math.PI/180,r=130*(90-el)/90;return [160+r*Math.sin(a),160-r*Math.cos(a)]}
const wib=t=>new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jakarta",dateStyle:"medium",timeStyle:"medium"}).format(date(t));
const mhz=n=>(n/1e6).toFixed(6);
function start(){
  const $=id=>document.getElementById(id);
  let data=null,samples=[];
  const put=(id,v)=>{$(id).textContent=v};
  function clear(){
    data=null;samples=[];$("passes").replaceChildren();$("track").removeAttribute("points");$("marker").setAttribute("visibility","hidden");$("seek").disabled=true;$("seek").value=0;
    for(const id of ["frequency","az","el","doppler","sampletime"])put(id,"—");
    put("sat","No replay selected");put("base","Reference —");put("validity","");put("empty","No report loaded.");put("replaynote","Replay is simulation only. No commands are sent to the radio.");
  }
  function renderSample(){
    const s=samples[Number($("seek").value)];if(!s)return;
    const [x,y]=polar(s.az_deg,s.el_deg);
    $("marker").setAttribute("cx",x);$("marker").setAttribute("cy",y);$("marker").setAttribute("visibility","visible");
    put("frequency",mhz(s.target_hz)+" MHz");put("az",s.az_deg.toFixed(1)+"°");put("el",s.el_deg.toFixed(1)+"°");put("doppler",(s.offset_hz>=0?"+":"")+(s.offset_hz/1000).toFixed(1)+" kHz");put("sampletime",wib(s.utc)+" WIB · simulated sample");
  }
  function table(){
    const tbody=$("passes");tbody.replaceChildren();if(!data)return;
    const selected=$("filter").value;let n=0;
    for(const p of data.passes){
      if(selected!=="all"&&selected!==p.mode)continue;
      const tr=document.createElement("tr");for(const text of [p.mode_id,wib(p.aos_utc)+" – "+wib(p.los_utc),p.max_el_deg.toFixed(1)+"°",mhz(p.base_rx_hz),p.rx_controller_profile?"RX profile · unverified live":"Plan only"]){
        const td=document.createElement("td");td.textContent=text;tr.append(td);
      }tbody.append(tr);n++;
    }put("empty",n?n+" predicted passes":"No matching passes");
  }
  let generation=0;
  $("file").addEventListener("change",async()=>{
    const token=++generation;clear();const file=$("file").files[0];if(!file){put("status","No report selected.");return}
    try{
      if(file.size>MAX_FILE)throw Error("Report exceeds 4 MiB");
      const parsed=validate(JSON.parse(await file.text()));if(token!==generation)return;data=parsed;
      const expired=Date.now()>=date(data.valid_until_utc);
      put("status",expired?"Historical replay — expired report. Do not use for live tracking.":"Imported local report — offline planning and replay only.");
      put("validity","Generated "+wib(data.generated_utc)+" WIB · valid until "+wib(data.valid_until_utc)+" WIB");
      table();const r=data.offline_replay;
      if(r){samples=r.snapshots;$("seek").max=samples.length-1;$("seek").value=0;$("seek").disabled=samples.length<2;put("sat",r.mode_id+" · simulated RX");put("base","Reference "+mhz(r.base_rx_hz)+" MHz");$("track").setAttribute("points",samples.map(s=>polar(s.az_deg,s.el_deg).join(",")).join(" "));renderSample();put("replaynote","Virtual radio result: "+String(r.status)+" · "+String(r.verified_samples)+" simulated samples. No measured RF reception or live control.")}
    }catch(e){if(token!==generation)return;clear();put("status","Import rejected: "+e.message)}
  });
  $("seek").addEventListener("input",renderSample);$("filter").addEventListener("change",table);$("theme").addEventListener("click",()=>document.body.classList.toggle("light"));
}
if(typeof module!=="undefined")module.exports={validate,polar,wib};
if(typeof document!=="undefined")start();
