import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
const base=new URL(process.argv[2]||"https://homologacao-legado.observatorio-fiscal-brasil-2026.pages.dev");
assert.equal(base.protocol,"https:");
assert.ok(base.hostname==="observatorio-fiscal-brasil-2026.pages.dev"||base.hostname.endsWith(".observatorio-fiscal-brasil-2026.pages.dev"));
const read=p=>readFileSync(new URL("../public/"+p,import.meta.url));
const local=p=>JSON.parse(read(p));
const sha=b=>createHash("sha256").update(b).digest("hex");
const req=async p=>fetch(new URL(p,base),{cache:"no-store",signal:AbortSignal.timeout(35000),headers:{"Cache-Control":"no-cache"}});
const json=async p=>{const r=await req(p);return {http:r.status,body:await r.json()};};
const manifest=local("data/manifest.json"),budget=local("data/budget-index.json");
let lastError;
for(let i=0;i<6;i++){
 try{
  for(const p of ["data/manifest.json","data/budget-index.json","legado/dossie-2026/index.html"]){
   const r=await req("/"+p);assert.ok(r.ok,p);assert.equal(sha(Buffer.from(await r.arrayBuffer())),sha(read(p)),p);
  }
  lastError=null;break;
 }catch(e){lastError=e;if(i<5)await new Promise(r=>setTimeout(r,5000));}
}
if(lastError)throw lastError;
console.log("PASS: manifestos e dossiê iguais aos arquivos locais");
for(const p of ["/","/legado/monitor/","/legado/monitor/history.mjs"]){const r=await req(p);assert.ok(r.ok,p);assert.ok((await r.text()).length>100,p);}
for(const [id,v] of Object.entries(manifest.indicators)){
 const r=await json("/api/snapshot?id="+id);
 if(v.status!=="ok"){assert.equal(r.http,503,id);assert.equal(r.body.status,"error");console.log("DEGRADED "+id+": coleta não confirmada");continue;}
 const s=local("data/"+v.latest);
 assert.equal(r.http,200,id);assert.equal(r.body.status,"ok",id);assert.equal(r.body.version,v.sha256,id);assert.equal(r.body.fresh,false,id);assert.deepEqual(r.body.rows,s.rows,id);console.log("PASS snapshot "+id+" "+s.rows.length);
}
const year=String(new Date().getUTCFullYear()), bv=budget.years[year];
if(bv?.status==="ok"){const r=await json("/api/snapshot?id=budget");assert.equal(r.http,200);assert.deepEqual(r.body.rows,local("data/"+bv.latest).rows);console.log("PASS orçamento "+year);}
assert.equal((await json("/api/snapshot?id=dbgg&live=1")).http,503);
assert.equal((await json("/api/dados?id=invalid")).http,400);
for(const id of ["dbgg","juros","selic","imf","imfgdp"]){
 const v=manifest.indicators[id];
 const r=await json("/api/dados?id="+id);
 assert.equal(r.http,200,id);assert.equal(r.body.status,"ok",id);assert.ok(r.body.rows.length,id);
 assert.equal(r.body.version,sha(JSON.stringify(r.body.rows)),id);
 if(v.status==="ok"){
  const s=local("data/"+v.latest);
  if(r.body.sourceMode==="snapshot"){assert.equal(r.body.snapshotSha256,v.sha256,id);assert.equal(r.body.fresh,false,id);assert.deepEqual(r.body.rows,s.rows,id);}
  else if(["dbgg","juros","selic"].includes(id)){assert.ok(r.body.rows.map(x=>x.period).sort().at(-1)>=s.rows.map(x=>x.period).sort().at(-1),id+" regrediu");}
 }
 console.log("PASS legado "+id+" "+r.body.sourceMode+" "+r.body.rows.length);
}
const strict=await json("/api/dados?id=dbgg&live=1");
assert.notEqual(strict.body.sourceMode,"snapshot");
console.log("PASS: live=1 não usa fallback de snapshot");
for(const id of ["pop","tesouro","siop","portal"]){
 const r=await json("/api/dados?id="+id);
 assert.equal(r.http,200,id);assert.ok(["ok","error","blocked"].includes(r.body.status),id);
 assert.ok(Array.isArray(r.body.rows),id);
 console.log("LEGADO "+id+": "+r.body.status+" "+r.body.rows.length);
}
console.log("PASS: smoke HTTP concluído; não substitui testes interativos nem homologação de todas as fontes.");
