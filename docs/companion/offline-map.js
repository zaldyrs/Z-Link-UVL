"use strict";
(() => {
 const LIMIT=16*1024*1024,MAX_TILES=256;
 function validate(p){
  if(!p||p.schema!=="zlink.raster.xyz.v1"||typeof p.name!=="string"||!p.name.trim()||p.name.length>80||typeof p.attribution!=="string"||!p.attribution.trim()||p.attribution.length>300||typeof p.license!=="string"||!p.license.trim()||p.license.length>200)throw Error("Map package needs name, attribution and license");
  if(!Array.isArray(p.tiles)||!p.tiles.length||p.tiles.length>MAX_TILES)throw Error("Map package needs 1–256 PNG tiles");
  const c=p.center;if(!Array.isArray(c)||c.length!==2||!Number.isFinite(c[0])||Math.abs(c[0])>85||!Number.isFinite(c[1])||Math.abs(c[1])>180)throw Error("Invalid map center");
  const tiles=new Map();let bytes=0,min=22,max=0;
  for(const t of p.tiles){
   if(!t||!Number.isInteger(t.z)||t.z<0||t.z>19||!Number.isInteger(t.x)||!Number.isInteger(t.y)||t.x<0||t.y<0||t.x>=2**t.z||t.y>=2**t.z||typeof t.png!=="string"||t.png.length>700000||t.png.length%4||!/^[A-Za-z0-9+/]+={0,2}$/.test(t.png))throw Error("Invalid XYZ tile");
   const raw=atob(t.png);bytes+=raw.length;if(bytes>LIMIT)throw Error("Decoded map exceeds 16 MiB");
   const sig=[137,80,78,71,13,10,26,10];if(raw.length<45||sig.some((b,i)=>raw.charCodeAt(i)!==b)||raw.slice(12,16)!=="IHDR")throw Error("Only PNG tiles accepted");
   const u32=i=>raw.charCodeAt(i)*2**24+raw.charCodeAt(i+1)*2**16+raw.charCodeAt(i+2)*256+raw.charCodeAt(i+3);
   if(u32(8)!==13||u32(16)!==256||u32(20)!==256)throw Error("Tiles must be 256 × 256 PNG");
   const key=t.z+"/"+t.x+"/"+t.y;if(tiles.has(key))throw Error("Duplicate tile "+key);
   tiles.set(key,"data:image/png;base64,"+t.png);min=Math.min(min,t.z);max=Math.max(max,t.z);
  }
  return {name:p.name,attribution:p.attribution,license:p.license,center:[...c],tiles,min,max};
 }
 function credit(p){return (p.attribution+" | "+p.license).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
 if(typeof module!=="undefined")module.exports={validate,credit,LIMIT,MAX_TILES};
 else globalThis.ZOfflineMap={validate,credit,LIMIT};
})();