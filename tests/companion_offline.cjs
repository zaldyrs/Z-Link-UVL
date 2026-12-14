"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),O=require("../docs/companion/offline-map.js"),N=require("../docs/companion/local-nav.js"),G=require("../docs/companion/aprs-gps.js");
const png=Buffer.alloc(64);Buffer.from([137,80,78,71,13,10,26,10]).copy(png);png.writeUInt32BE(13,8);png.write("IHDR",12);png.writeUInt32BE(256,16);png.writeUInt32BE(256,20);
const pack={schema:"zlink.raster.xyz.v1",name:"Header-only test fixture",attribution:"A & B",license:"Test only",center:[0,0],tiles:[{z:1,x:1,y:1,png:png.toString("base64")}]};
const parsed=O.validate(pack);assert.equal(parsed.tiles.size,1);assert.equal(parsed.min,1);assert.ok(parsed.tiles.get("1/1/1").startsWith("data:image/png;base64,"));assert.equal(O.credit(parsed),"A &amp; B | Test only");
for(const f of [p=>p.tiles.push({...p.tiles[0]}),p=>p.tiles[0].x=2,p=>p.tiles[0].png="AAAA",p=>p.license="",p=>p.center=[91,0]]){const p=structuredClone(pack);f(p);assert.throws(()=>O.validate(p))}
const t=1800000000000,fix=G.fix({timestamp:t,coords:{latitude:0,longitude:0,accuracy:8,speed:0,heading:0}},t);
const snapshot=N.serialize([{name:"Camp",lat:0,lon:0}],[{...fix,break_before:true}],t);const restored=N.parse(snapshot,t+86400000);
assert.equal(restored.waypoints[0].name,"Camp");assert.equal(restored.track.length,1);assert.equal(restored.track[0].own.source,"companion-gps");assert.throws(()=>N.parse(snapshot,t-10000));assert.throws(()=>N.parse(null,t));const bad=JSON.parse(snapshot);bad.track[0].own.source="demo";assert.throws(()=>N.validate(bad,t));
console.log("Offline tile header/size validation and explicit local navigation snapshot PASS");
