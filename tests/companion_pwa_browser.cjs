"use strict";
const assert=require("node:assert/strict"),http=require("node:http"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright-core");
const root=path.resolve("docs/companion");
const types={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".css":"text/css; charset=utf-8",".webmanifest":"application/manifest+json",".png":"image/png"};
const requests=[];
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
  await page.goto(base+"aprs.html");await page.waitForSelector("#demo");await page.locator("#demo").click();await until(async()=>await page.locator("#stations tr").count()===3,"demo stations");
  assert.ok(requests.includes("/zlink-api/api/aprs/stations?limit=100"));assert.deepEqual(errors,[]);
  console.log("Mobile Chromium smoke PASS: navigation, theme, import, map, mocked server/GPS, GPX and offline shell. No physical device or live server.");
  await ctx.close();
 }finally{if(browser)await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
