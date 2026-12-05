/* Z-Link browser satellite preparation v0.1.2. No radio writes. */
(function(root){
"use strict";
const H=3600000,D=24*H,C=299792458,DEG=180/Math.PI;
function fail(s){throw new Error(s)}
function gridCenter(value){
 const g=value.trim().toUpperCase();
 if(!/^[A-R]{2}[0-9]{2}([A-X]{2}([0-9]{2})?)?$/.test(g))fail("Grid must have 4, 6 or 8 characters");
 let lon=-180+(g.charCodeAt(0)-65)*20+Number(g[2])*2,lat=-90+(g.charCodeAt(1)-65)*10+Number(g[3]),w=2,h=1;
 if(g.length>=6){w/=24;h/=24;lon+=(g.charCodeAt(4)-65)*w;lat+=(g.charCodeAt(5)-65)*h}
 if(g.length===8){w/=10;h/=10;lon+=Number(g[6])*w;lat+=Number(g[7])*h}
 return {latitude_deg:lat+h/2,longitude_deg:lon+w/2,grid:g};
}
function stamp(v){if(typeof v!=="string"||!/(Z|[+-]\d\d:\d\d)$/.test(v))fail("Missing UTC offset");const t=Date.parse(v);if(!Number.isFinite(t))fail("Invalid timestamp");return t}
function iso(t){return new Date(t).toISOString()}
function checksum(s){return typeof s==="string"&&s.length===69&&/^\d$/.test(s[68])&&[...s.slice(0,68)].reduce((n,c)=>n+(c==="-"?1:/^\d$/.test(c)?Number(c):0),0)%10===Number(s[68])}
function tleEpoch(m){
 const [a,b]=m.tle||[];
 if(!checksum(a)||!checksum(b)||!a.startsWith("1 ")||!b.startsWith("2 ")||a.slice(2,7)!==b.slice(2,7)||Number(a.slice(2,7))!==m.norad)fail("TLE checksum / NORAD mismatch");
 const yy=Number(a.slice(18,20)),year=yy>=57?1900+yy:2000+yy,day=Number(a.slice(20,32));
 const jan=Date.UTC(year,0,1),n=(Date.UTC(year+1,0,1)-jan)/D;
 if(!(day>=1&&day<n+1))fail("Invalid TLE epoch");
 const epoch=jan+(day-1)*D;if(Math.abs(epoch-stamp(m.epoch_utc))>1000)fail("TLE epoch mismatch");
 return epoch;
}
function profile(grid,lat,lon,alt){
 const p=grid?gridCenter(grid):{latitude_deg:Number(lat),longitude_deg:Number(lon),grid:null};
 if(!grid&&(String(lat).trim()===""||String(lon).trim()===""))fail("Enter both coordinates");
 p.altitude_m=Number(alt);if(String(alt).trim()===""||!Number.isFinite(p.altitude_m)||p.altitude_m< -500||p.altitude_m>10000||!(Math.abs(p.latitude_deg)<90)||!(Math.abs(p.longitude_deg)<=180))fail("Invalid observer location or altitude");
 return p;
}
function band(f){return Number.isInteger(f)&&((f>=136000000&&f<=174000000)||(f>=400000000&&f<=470000000))}
function qualify(m,now){
 if(!["FM","APRS"].includes(m.mode)||(m.mode==="APRS"&&m.baud!==1200)||!band(m.rx_hz)||!band(m.tx_hz))fail("Unsupported mode or RX/TX band");
 const heard=stamp(m.activity.last_heard_utc);if(!(m.activity.heard_reports>0&&heard<=now&&now-heard<=7*D))fail("No recent mode-specific report");
 const epoch=tleEpoch(m);if(now-epoch>72*H||epoch-now>6*H)fail("Stale or future TLE");
 return Math.min(epoch+72*H,heard+7*D);
}
function plan(lib,catalog,p,now,hours,minEl,enabledModes){
 if(catalog.schema!=="zlink.fm-aprs.v1")fail("Unsupported catalog");
 const gen=stamp(catalog.generated_utc);if(gen>now||now-gen>12*H)fail("Catalog stale or clock incorrect");
 if(![6,12,24].includes(hours)||![5,10,15,20,30].includes(minEl))fail("Invalid prediction options");
 const end=now+hours*H,site={latitude:p.latitude_deg/DEG,longitude:p.longitude_deg/DEG,height:p.altitude_m/1000};
 const passes=[],excluded=[...(catalog.excluded||[])],selected=[];
 for(const m of catalog.modes){
   if(!enabledModes.includes(m.mode))continue;
   try{
     const valid=Math.floor(Math.min(end,gen+30*H,qualify(m,now))/1000)*1000;
     if(valid<=now)fail("Expired source");
     const sat=lib.twoline2satrec(...m.tle);
     function pos(t){
       const date=new Date(t),pv=lib.propagate(sat,date);
       if(!pv||!pv.position||!pv.velocity||sat.error)fail("SGP4 propagation failed");
       const ecf=lib.eciToEcf(pv.position,lib.gstime(date)),look=lib.ecfToLookAngles(site,ecf);
       if(![look.azimuth,look.elevation,look.rangeSat].every(Number.isFinite)||look.rangeSat<=0)fail("Invalid geometry");
       return {az_deg:(look.azimuth*DEG+360)%360,el_deg:look.elevation*DEG,range_km:look.rangeSat};
     }
     function point(t){
       const q=pos(t),rate=(pos(t+500).range_km-pos(t-500).range_km)*1000;
       if(!Number.isFinite(rate)||Math.abs(rate)>20000)fail("Invalid range rate");
       return {utc:Math.round(t/1000),az_deg:Math.round(q.az_deg*100)%36000/100,el_deg:Math.round(q.el_deg*100)/100,range_km:Math.round(q.range_km*100)/100,range_rate_m_s:Math.round(rate),rx_corrected_hz:m.rx_hz+Math.round(-m.rx_hz*rate/C),tx_corrected_hz:m.tx_hz+Math.round(m.tx_hz*rate/C)};
     }
     function crossing(a,b,rising){
       while(b-a>1000){const mid=Math.floor((a+b)/2000)*1000;if(mid<=a||mid>=b)break;const above=pos(mid).el_deg>=minEl;if(above===rising)b=mid;else a=mid}
       return rising?b:a;
     }
     let prev=now,above=pos(now).el_deg>=minEl,start=above?now:null,clipped=above;
     const local=[];
     function emit(a,b,cs,ce){
       if(b-a<1000)return;
       const pts=[];for(let t=a;t<b;t+=15000)pts.push(point(t));pts.push(point(b));
       let peak=pts.reduce((best,q)=>q.el_deg>best.el_deg?q:best,pts[0]);
       // Refine maximum near the best 15-second sample to 1-second resolution.
       for(let t=Math.max(a,peak.utc*1000-15000),last=Math.min(b,peak.utc*1000+15000);t<=last;t+=1000){const q=point(t);if(q.el_deg>peak.el_deg)peak=q}
       if(!pts.some(q=>q.utc===peak.utc)){pts.push(peak);pts.sort((x,y)=>x.utc-y.utc)}
       if(peak.el_deg<minEl)return;
       local.push({mode_id:m.id,norad:m.norad,mode:m.mode,rx_hz:m.rx_hz,tx_hz:m.tx_hz,tx_ctcss_hz:m.tx_ctcss_hz,aos_utc:iso(a),los_utc:iso(b),window_clipped_start:cs,window_clipped_end:ce,max_el_deg:peak.el_deg,culmination_utc:iso(peak.utc*1000),points:pts});
     }
     for(let t=Math.min(now+15000,valid);t>prev;t=Math.min(t+15000,valid)){
       const next=pos(t).el_deg>=minEl;
       if(next&&!above){start=crossing(prev,t,true);clipped=false}
       if(!next&&above&&start!==null){emit(start,crossing(prev,t,false),clipped,false);start=null}
       above=next;prev=t;
     }
     if(start!==null)emit(start,valid,clipped,true);
     if(!local.length)fail("No sampled pass above threshold in valid window");
     selected.push({m,valid});passes.push(...local);
   }catch(e){excluded.push({id:m.id,reason:e.message})}
 }
 const validity=selected.length?Math.min(...selected.map(x=>x.valid)):now;
 const usable=passes.filter(x=>stamp(x.los_utc)<=validity).sort((a,b)=>stamp(a.aos_utc)-stamp(b.aos_utc));
 return {schema:"zlink.browser.observer.v1",observer:p,generated_utc:iso(now),valid_until_utc:iso(validity),min_el:minEl,requested_hours:hours,attribution:catalog.attribution,factory_tyt_upload_supported:false,modes:selected.map(x=>x.m).filter(m=>usable.some(q=>q.mode_id===m.id)),passes:usable,excluded};
}
const api={gridCenter,profile,stamp,checksum,tleEpoch,qualify,plan};
if(typeof module==="object"&&module.exports)module.exports=api;else root.ZLinkCore=api;
})(typeof globalThis!=="undefined"?globalThis:this);
