"use strict";
const assert=require("node:assert/strict"),http=require("node:http"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright-core");
const root=path.resolve("docs/companion");
const types={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".css":"text/css; charset=utf-8",".webmanifest":"application/manifest+json",".png":"image/png"};
const requests=[];
function testTile(){
 const zlib=require("node:zlib");
 function crc(buf){let v=0xffffffff;for(const b of buf){v^=b;for(let i=0;i<8;i++)v=(v>>>1)^((v&1)?0xedb88320:0)}return (v^0xffffffff)>>>0}
 function chunk(type,data){const p=Buffer.concat([Buffer.from(type),data]),head=Buffer.alloc(4),tail=Buffer.alloc(4);head.writeUInt32BE(data.length);tail.writeUInt32BE(crc(p));return Buffer.concat([head,p,tail])}
 const ihdr=Buffer.alloc(13);ihdr.writeUInt32BE(256,0);ihdr.writeUInt32BE(256,4);ihdr[8]=8;ihdr[9]=2;
 const raw=Buffer.alloc(256*(1+256*3));for(let y=0;y<256;y++)for(let x=0;x<256;x++){const i=y*769+1+x*3;raw[i]=220;raw[i+1]=236;raw[i+2]=200}
 return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk("IHDR",ihdr),chunk("IDAT",zlib.deflateSync(raw)),chunk("IEND",Buffer.alloc(0))]).toString("base64");
}
async function until(check,label,timeout=20000){const end=Date.now()+timeout;while(Date.now()<end){if(await check())return;await new Promise(r=>setTimeout(r,100))}throw Error("Timed out: "+label)}
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,"http://localhost");
 if(req.method!=="GET"){res.writeHead(405).end();return}
 requests.push(u.pathname+u.search);
 if(u.pathname==="/zlink-api/api/aprs/tracks"&&u.search==="?hours=0.5"){res.writeHead(200,{"Content-Type":"application/json","Cache-Control":"no-store"}).end(JSON.stringify({tracks:{}}));return}
 if(u.pathname==="/zlink-api/api/aprs/stations"&&u.search==="?limit=100"){res.writeHead(200,{"Content-Type":"application/json","Cache-Control":"no-store"}).end(JSON.stringify({stations:[{full_callsign:"TEST1-1",latitude:0.01,longitude:0.01,last_heard:new Date().toISOString(),source_type:"APRSIS"}]}));return}
 if(!u.pathname.startsWith("/companion/")){res.writeHead(404).end();return}
 const rel=u.pathname.slice("/companion/".length)||"index.html",f=path.resolve(root,rel);
 if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile()){res.writeHead(404).end();return}
 res.writeHead(200,{"Content-Type":types[path.extname(f)]||"application/octet-stream"});fs.createReadStream(f).pipe(res);
});
(async()=>{
 let browser;
 try{
  await new Promise(r=>server.listen(0,"127.0.0.1",r));
  const base="http://127.0.0.1:"+server.address().port+"/companion/";
  browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,args:["--no-sandbox"]});
  const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,acceptDownloads:true,geolocation:{latitude:0,longitude:0,accuracy:8},permissions:["geolocation"]});
  const page=await ctx.newPage(),errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("console",msg=>{if(msg.type()==="error"&&/content security policy/i.test(msg.text()))errors.push(msg.text())});
  await ctx.route("https://tile.openstreetmap.org/**",r=>r.fulfill({status:200,contentType:"image/png",body:fs.readFileSync(root+"/icon-192.png")}));
  await ctx.route("https://tile.opentopomap.org/**",r=>r.fulfill({status:200,contentType:"image/png",body:fs.readFileSync(root+"/icon-192.png")}));
  await page.goto(base);await until(()=>page.locator(".app-nav").evaluate(e=>getComputedStyle(e).position==="fixed"),"fixed navigation");
  assert.equal(await page.locator('.app-nav a[aria-current]').innerText().then(s=>s.trim().split("\n").at(-1)),"SAT");
  const now=new Date(),t0=new Date(now.getTime()-60000).toISOString(),t1=new Date(now.getTime()+60000).toISOString();
  const sample={schema:"zlink.companion.readiness.v1",radio_io:false,flash_allowed:false,generated_utc:t0,evaluated_utc:now.toISOString(),valid_until_utc:t1,passes:[],offline_replay:null};
  await page.locator("#file").setInputFiles({name:"report.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(sample))});
  await until(async()=> (await page.locator("#status").innerText()).includes("Imported local report"),"satellite import");
  const at=s=>new Date(now.getTime()+s*1000).toISOString(),baseHz=437800000;
  const sessionReport={schema:"zlink.sat.session.v1",session_kind:"operator_usb",simulation:false,radio_io:true,usb_opened:true,flash_allowed:false,tx_control:false,rf_reception_verified:false,started_utc:at(-90),finished_utc:at(-28),package_valid_until_utc:at(300),plan:{mode_id:"ISS-FM",aos_utc:at(-30),los_utc:at(1),first_utc:at(-30),last_utc:at(0),base_rx_hz:baseHz,min_rx_hz:baseHz-100,max_rx_hz:baseHz+100,max_el_deg:20,remaining_samples:31,within_standby_limit:true},samples:[{utc:at(-30),target_hz:baseHz+100,verified_hz:baseHz+100,changed:true,az_deg:350,el_deg:20,offset_hz:100,readback_kind:"operator_usb",host_received_utc:at(-29)}],summary:{status:"stopped",verified_samples:1,requested_samples:31,tune_attempts:1,verified_tunes:1,last_verified_hz:baseHz+100,error:"Synthetic browser test",retry_sent:false,restore_manually_hz:baseHz,check_radio_display:true}};
  // Align the synthetic scheduled timestamps to whole seconds.
  const aligned=s=>new Date(Math.floor(Date.parse(s)/1000)*1000).toISOString();
  for(const k of ["aos_utc","los_utc","first_utc","last_utc"])sessionReport.plan[k]=aligned(sessionReport.plan[k]);sessionReport.samples[0].utc=aligned(sessionReport.samples[0].utc);
  await page.locator("#file").setInputFiles({name:"synthetic-session.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(sessionReport))});
  await until(async()=>(await page.locator("#status").innerText()).includes("IMPORTED USB SESSION"),"satellite session import");
  assert.equal(await page.locator("#session-count").innerText(),"1 / 31");
  assert.ok((await page.locator("#usb-readback").innerText()).includes("437.800100 MHz"));
  await page.locator("#clear-sat").click();assert.equal(await page.locator("#session-panel").isHidden(),true);
  assert.equal(await page.locator("#frequency").innerText(),"—");
  await page.locator("#theme").click();assert.ok(await page.locator("body").evaluate(e=>e.classList.contains("light")));
  await page.locator('.app-nav a[data-screen="map"]').click();
  await page.waitForURL("**/aprs.html#map-screen");
  assert.ok(await page.locator("body").evaluate(e=>e.classList.contains("light")));
  await page.locator('.app-nav a[data-screen="settings"]').click();
  await page.locator("#demo").click();
  await until(async()=>await page.locator("#stations tr").count()===3,"demo stations");
  assert.equal(await page.locator("#map-data circle").count(),4);
  await page.locator('.app-nav a[data-screen="compass"]').click();
  assert.notEqual(await page.locator("#distance").innerText(),"—");
  await page.locator("#map-toggle").click();
  await page.waitForSelector(".leaflet-tile-loaded");
  await page.locator("#map-toggle").click();
  await page.locator("#map-layer").selectOption("topo");
  await page.locator("#map-toggle").click();
  await page.waitForSelector(".leaflet-tile-loaded");
  assert.ok((await page.locator(".leaflet-control-attribution").innerText()).includes("OpenTopoMap"));
  await page.locator("#map-toggle").click();
  await page.locator("#clear").click();
  await page.locator("#live").click();
  await until(async()=> (await page.locator("#status").innerText()).includes("Server snapshot · 1 stations"),"server snapshot");
  await page.locator("#live-stop").click();
  await page.locator("#gps-watch").click();
  await until(async()=> (await page.locator("#own-track-note").innerText()).startsWith("1 recorded"),"GPS fix");
  await page.locator("#gps-stop").click();
  assert.equal(await page.locator("#trip-distance").innerText(),"0 m");
  await page.getByText("Manage waypoints",{exact:true}).click();
  await page.locator("#waypoint-name").fill("Test & point");await page.locator("#waypoint-lat").fill("0.01");await page.locator("#waypoint-lon").fill("0");await page.locator("#waypoint-add").click();
  assert.equal(await page.locator("#waypoint-bearing").innerText(),"True bearing 000°");
  assert.equal(await page.locator("#waypoint-distance").innerText(),"1.11 km");
  const [wpDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#waypoint-export").click()]);assert.ok(fs.readFileSync(await wpDownload.path(),"utf8").includes("Test &amp; point"));
  await page.getByText("Local navigation storage",{exact:true}).click();
  await page.locator("#nav-save").click();assert.ok((await page.locator("#nav-storage-note").innerText()).includes("Saved 1 waypoints and 1 GPS fixes"));
  await page.locator("#waypoint-delete").click();assert.equal(await page.locator("#waypoint-distance").innerText(),"—");
  assert.ok((await page.locator("#trip-note").innerText()).includes("1 retained fixes"));
  const [download]=await Promise.all([page.waitForEvent("download"),page.locator("#track-export").click()]);
  assert.ok(download.suggestedFilename().endsWith(".gpx"));const file=await download.path();assert.ok(fs.readFileSync(file,"utf8").includes('<trkpt lat="0.0000000" lon="0.0000000">'));
  await page.locator("#track-clear").click();assert.equal(await page.locator("#track-export").isDisabled(),true);assert.equal(await page.locator("#trip-distance").innerText(),"—");
  await page.locator("#app-install summary").click();await page.locator("#offline-enable").click();
  await until(()=>page.evaluate(()=>navigator.serviceWorker.controller!==null),"service worker control",30000);
  const keys=await page.evaluate(async()=>{const names=await caches.keys(),out=[];for(const n of names)if(n.startsWith("zlink-uvl-shell:")){const c=await caches.open(n);out.push(...(await c.keys()).map(k=>new URL(k.url).pathname))}return out});
  assert.ok(keys.includes("/companion/index.html"));assert.ok(keys.includes("/companion/aprs.html"));assert.ok(keys.every(k=>k.startsWith("/companion/")&&!k.includes("zlink-api")));
  await ctx.setOffline(true);await page.goto(base+"index.html");await page.waitForSelector(".app-nav");assert.ok((await page.title()).includes("Satellite"));
  await page.goto(base+"aprs.html");await page.waitForSelector("#demo");
  assert.equal(await page.locator("#track-export").isDisabled(),true);
  await page.getByText("Local navigation storage",{exact:true}).click();
  await page.locator("#nav-restore").click();
  assert.ok((await page.locator("#nav-storage-note").innerText()).includes("Restored 1 waypoints and 1 historical fixes"));
  assert.equal(await page.locator("#own-note").innerText(),"Own position unavailable; distance and plot disabled.");
  await page.locator("#nav-delete").click();assert.ok((await page.locator("#nav-storage-note").innerText()).includes("Saved snapshot removed"));
  const pack={schema:"zlink.raster.xyz.v1",name:"Synthetic test map",attribution:"Test fixture",license:"Test only",center:[0,0],tiles:[{z:0,x:0,y:0,png:testTile()}]};
  const network=[];page.on("request",r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
  await page.getByText("Offline map package",{exact:true}).click();
  await page.locator("#offline-pack").setInputFiles({name:"test-map.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(pack))});
  await page.locator("#offline-rights").check();await page.locator("#offline-load").click();
  await until(async()=>(await page.locator("#offline-note").innerText()).includes("1 imported tiles"),"offline pack import");
  await page.locator("#map-toggle").click();
  await page.waitForSelector('img.leaflet-tile-loaded[src^="data:image/png"]');
  assert.ok((await page.locator("#map-note").innerText()).includes("local tiles only"));
  assert.ok((await page.locator(".leaflet-control-attribution").innerText()).includes("Test fixture"));
  assert.deepEqual(network,[]);
  await page.locator("#offline-clear").click();assert.equal(await page.locator("#geo-map").isHidden(),true);
  const captureFixture={schema:"zlink.aprs.positions.v1",demo:false,own:null,positions:[{callsign:"TEST1-2",lat:0.01,lon:0,utc:new Date().toISOString(),source:"unknown"}],ble_observation:{schema:"zlink.ble.kiss_observation.v1",diagnostic_version:"0.2.67",service_uuid:"00000001-ba2a-46c9-ae49-01b0961f68bb",notify_uuid:"00000003-ba2a-46c9-ae49-01b0961f68bb",simulation:false,protocol_verified:false,subscription_completed:true,application_writes:0,tx_control:false,flash_allowed:false,connected_at_observation_end:true,unfinished_frame:false,end_reason:"duration_complete",seconds_requested:120,observed_seconds:120,notification_chunks:2,received_bytes:40,kiss_frames:1,data_frame_candidates:1,other_frames:0,invalid_frames:0,position_candidates:1,unsupported_position_frames:0,invalid_ax25_frames:0,duplicate_timestamp_positions:0,dropped_positions:0}};
  await page.locator("#file").setInputFiles({name:"synthetic-test-capture.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(captureFixture))});
  await until(async()=>(await page.locator("#status").innerText()).includes("IMPORTED BLE CAPTURE"),"capture import");
  assert.equal(await page.locator("#rx-positions").innerText(),"1");assert.equal(await page.locator("#rx-chunks").innerText(),"2");
  assert.ok((await page.locator("#stations").innerText()).includes("TEST1-2"));assert.equal(await page.locator("#distance").innerText(),"—");
  await page.locator("#gps-watch").click();await until(async()=>(await page.locator("#distance").innerText())==="1.11 km","capture distance");
  await page.locator("#gps-stop").click();assert.equal(await page.locator("#bearing").innerText(),"True bearing 000°");
  await page.locator("#demo").click();await until(async()=>await page.locator("#stations tr").count()===3,"demo stations");assert.equal(await page.locator("#capture-screen").isHidden(),true);
  await page.locator('.app-nav a[data-screen="radio"]').click();await page.waitForURL("**/radio.html");
  const nowRadio=new Date().toISOString(),radio={schema:"zlink.radio.readback.v1",target:"TYT UVL-15W",source:"simulation",simulation:true,radio_io:false,flash_allowed:false,tx_control:false,started_utc:nowRadio,finished_utc:nowRadio,nominal_interval_s:1,samples:[{sample:1,frequency_hz:433525000,response_ms:0,utc:nowRadio}],summary:{requested:1,received:1,complete:true,retry_sent:false,error:null,frequency_changes:0}};
  await page.locator("#radio-file").setInputFiles({name:"radio.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(radio))});
  await until(async()=>(await page.locator("#status").innerText()).includes("SIMULATION"),"radio import");
  assert.equal(await page.locator("#frequency").innerText(),"433.525000 MHz");assert.equal(await page.locator("#median").innerText(),"—");
  await page.locator("#clear-radio").click();assert.equal(await page.locator("#frequency").innerText(),"—");
  assert.ok(requests.includes("/zlink-api/api/aprs/stations?limit=100"));assert.deepEqual(errors,[]);
  console.log("Mobile Chromium smoke PASS: navigation, theme, import, map, mocked server/GPS, GPX and offline shell. No physical device or live server.");
  await ctx.close();
 }finally{if(browser)await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
