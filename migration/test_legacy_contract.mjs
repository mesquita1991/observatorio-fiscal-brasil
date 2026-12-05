import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {onRequestGet} from "../functions/api/dados.js";
import {mergeHistory} from "../public/legado/monitor/history.mjs";
const require=createRequire(import.meta.url);
const original=require("../migration/legacy-source/dpl_CQnHivMLYtFBiDJhYRvJ4CKiDjx3/src/api/dados.js");
const rawLegacy=require("../migration/legacy-source/dpl_CQnHivMLYtFBiDJhYRvJ4CKiDjx3/src/lib/legacy.js");
const call=async (q,env={})=>{let r=await onRequestGet({request:new Request("https://example.invalid/api/dados?"+q),env});return {http:r.status,body:await r.json(),headers:r.headers};};
const orig=async (q,handler=original)=>{let http=200,body;await handler({query:Object.fromEntries(new URLSearchParams(q))},{status(n){http=n;return this},setHeader(){return this},json(d){body=d;return d}});return {http,body};};
const cases=[]; const test=async(name,fn)=>{await fn();cases.push(name);console.log("PASS",name)};
await test("invalid parameters",async()=>{for(const q of ["id=bad","id=siop&org=abc","id=siop&year=1999","id=portal&page=0","id=selic&month=13"]){let n=await call(q),o=await orig(q);assert.equal(n.http,o.http);assert.deepEqual(n.body,o.body)}});
const realFetch=globalThis.fetch;
try {
 globalThis.fetch=async()=>{throw Error("synthetic outage")};
 await test("reproduce original lost response bug",async()=>{let o=await orig("id=dbgg");assert.equal(o.body.reason,"Sem resposta do conector");});
 await test("all five historical fallback snapshots",async()=>{for(const id of ["dbgg","juros","selic","imf","imfgdp"]){let n=await call("id="+id);assert.equal(n.http,200);assert.equal(n.body.status,"ok");assert.equal(n.body.sourceMode,"snapshot");assert.equal(n.body.fresh,false);assert.equal(n.body.liveStatus,"error");assert.ok(n.body.rows.length);assert.equal(n.body.version,createHash("sha256").update(JSON.stringify(n.body.rows)).digest("hex"));}});
 await test("strict live=1 does not silently fallback",async()=>{let n=await call("id=dbgg&live=1");assert.equal(n.body.status,"error");assert.deepEqual(n.body.rows,[])});
 await test("CGU without secret returns blocked",async()=>{let n=await call("id=portal&year=2026&org=36000&page=1");assert.equal(n.body.status,"blocked");assert.deepEqual(n.body.rows,[])});
 await test("missing source does not become zero",async()=>{let n=await call("id=tesouro");assert.equal(n.body.status,"error");assert.deepEqual(n.body.rows,[])});
 globalThis.fetch=async (url,opts)=>{if(String(url).includes("bcdata.sgs"))return Response.json([{data:"01/10/2025",valor:"83,70"}]);throw Error("unexpected fixture request")};
 await test("live success and original row hash",async()=>{let n=await call("id=dbgg&live=1"),o=await orig("id=dbgg&live=1",rawLegacy);assert.equal(n.http,200);assert.equal(n.body.sourceMode,"api");assert.equal(n.body.fresh,true);assert.deepEqual(n.body.rows,o.body.rows);assert.equal(n.body.version,o.body.version);assert.equal(n.body.rows[0].value,83.7)});
 let calls=[];globalThis.fetch=async (url,opts)=>{calls.push([String(url),opts.headers["chave-api-dados"]]);return Response.json(calls.length===1?[{fixture:1}]:[])};
 await test("CGU request-local optional binding and pagination",async()=>{let n=await call("id=portal&year=2026&org=36000&page=1",{PORTAL_TRANSPARENCIA_API_KEY:"fixture-only"});assert.equal(n.body.status,"ok");assert.equal(n.body.pagination.complete,true);assert.equal(calls[0][1],"fixture-only");assert.ok(calls[0][0].includes("orgaoSuperior=36000"));assert.equal((await call("id=portal")).body.status,"blocked")});
} finally {globalThis.fetch=realFetch;}
await test("historical source integrity",async()=>{let m=JSON.parse(readFileSync(new URL("../migration/legacy-source/recovery-manifest.json",import.meta.url)));let verified=m.attempts.filter(x=>x.status==="verified");assert.equal(verified.length,27);for(let x of verified){let b=readFileSync(new URL("../migration/legacy-source/"+x.deployment+"/"+x.path,import.meta.url));assert.equal(createHash("sha1").update(b).digest("hex"),x.uid);assert.equal(createHash("sha256").update(b).digest("hex"),x.sha256);assert.equal(b.length,x.bytes)}});
await test("dossier exact bytes and local monitor link",async()=>{let a=readFileSync(new URL("../public/legado/dossie-2026/index.html",import.meta.url));let b=readFileSync(new URL("../migration/legacy-source/dpl_ETJHe74sBPSr2UdpWfmrdCTBz7g2/src/index.html",import.meta.url));assert.deepEqual(a,b);let html=readFileSync(new URL("../public/legado/monitor/index.html",import.meta.url),"utf8");assert.ok(html.includes("/legado/dossie-2026/"));assert.ok(!html.includes("vercel.app"));});
await test("local history import verifies hashes and does not replace prior versions",async()=>{let rows=[{period:"2026",value:1}];let v={status:"ok",rows,version:createHash("sha256").update(JSON.stringify(rows)).digest("hex"),retrievedAt:"2026-12-01T00:00:00Z",url:"https://example.invalid/"};let m=await mergeHistory({dbgg:[v]},{dbgg:[v]});assert.equal(m.dbgg.length,1);await assert.rejects(()=>mergeHistory({}, {dbgg:[{...v,rows:[{value:2}]}]}));await assert.rejects(()=>mergeHistory({}, {dbgg:[{...v,url:"javascript:alert(1)"}]}));});

await test("local history import accepts authenticated CGU with valid empty rows",async()=>{let rows=[];let v={status:"ok",rows,version:createHash("sha256").update(JSON.stringify(rows)).digest("hex"),retrievedAt:"2026-12-01T00:00:00Z",url:"https://api.portaldatransparencia.gov.br/api-de-dados/despesas/"};let m=await mergeHistory({}, {portal:[v]});assert.equal(m.portal.length,1);assert.deepEqual(m.portal[0].rows,[]);await assert.rejects(()=>mergeHistory({}, {portal:[{...v,version:"0".repeat(64)}]}));await assert.rejects(()=>mergeHistory({}, {dbgg:[v]}));});

await test("versioned fallback preserves newest official observations and legacy row hash",async()=>{
 const manifest=JSON.parse(readFileSync(new URL("../public/data/manifest.json",import.meta.url)));
 const env={ASSETS:{async fetch(req){const path=new URL(req.url).pathname;return new Response(readFileSync(new URL("../public"+path,import.meta.url)));}}};
 const old=globalThis.fetch;globalThis.fetch=async()=>{throw Error("synthetic outage")};
 try{
  for(const id of ["dbgg","juros","selic","imf","imfgdp"]){
   const n=await call("id="+id,env), v=manifest.indicators[id], s=JSON.parse(readFileSync(new URL("../public/data/"+v.latest,import.meta.url)));
   assert.equal(n.http,200);assert.equal(n.body.sourceMode,"snapshot");assert.equal(n.body.fresh,false);
   assert.equal(n.body.snapshotSha256,v.sha256);assert.equal(n.body.version,createHash("sha256").update(JSON.stringify(s.rows)).digest("hex"));assert.deepEqual(n.body.rows,s.rows);
   assert.equal(n.body.liveStatus,"error");assert.ok(n.body.historicalFallbackVersion);
  }
  assert.equal((await call("id=dbgg&live=1",env)).body.status,"error");
  assert.equal((await call("id=portal",env)).body.status,"blocked");
  assert.equal((await call("id=tesouro",env)).body.status,"error");
  assert.equal((await call("id=bad",env)).http,400);
  const unavailable={ASSETS:{async fetch(){return new Response("",{status:404});}}};
  assert.equal((await call("id=dbgg",unavailable)).body.snapshotSha256,undefined);
  const corrupt={ASSETS:{async fetch(req){const r=await env.ASSETS.fetch(req);const x=await r.json();if(x.indicator==="dbgg")x.code="wrong";return Response.json(x);}}};
  assert.equal((await call("id=dbgg",corrupt)).body.snapshotSha256,undefined);
 }finally{globalThis.fetch=old;}
});

console.log(cases.length+" grupos de testes aprovados (fixtures; sem rede)");
