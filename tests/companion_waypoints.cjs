"use strict";
const assert=require("node:assert/strict"),W=require("../docs/companion/waypoints.js");
const a=W.waypoint(" Camp ",0,1);
assert.equal(a.name,"Camp");assert.throws(()=>W.waypoint("",0,0));assert.throws(()=>W.waypoint("bad",91,0));assert.throws(()=>W.waypoint("bad",0,"1"));
const p=W.append([],a);assert.throws(()=>W.append(p,{name:"camp",lat:0,lon:0}));assert.throws(()=>W.append(Array(100).fill(a),a));
const d=W.guidance({lat:0,lon:0},a);assert.equal(d.bearing_deg,90);assert.ok(Math.abs(d.distance_m-111195.08)<1);
assert.equal(W.guidance(null,a),null);assert.equal(W.guidance(a,a).bearing_deg,null);
assert.ok(W.gpx([W.waypoint("A & <B>",0,1)]).includes("A &amp; &lt;B&gt;"));assert.throws(()=>W.gpx([]));
console.log("Waypoint validation, navigation and GPX PASS");
