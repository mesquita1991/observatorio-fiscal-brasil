import handler from "../../lib/legacy-vercel/api/dados.cjs";
import {snapshotResponse} from "../../lib/snapshot-api.mjs";
import {createHash} from "node:crypto";

const compatible={dbgg:["SGS 13762","% PIB","mensal"],juros:["SGS 5760","% PIB","mensal"],selic:["SGS 432","% a.a.","diária"],imf:["GGXWDG_NGDP","% PIB","anual"],imfgdp:["NGDPD","US$ bilhões","anual"]};
const lastPeriod=rows=>rows.reduce((p,r)=>String(r.period)>p?String(r.period):p,"");

export async function onRequestGet({request,env}) {
 const url=new URL(request.url), query=Object.fromEntries(url.searchParams);
 let status=200, body, headers=new Headers({"Content-Type":"application/json; charset=utf-8","X-Content-Type-Options":"nosniff"});
 const res={status(n){status=n;return this},setHeader(k,v){headers.set(k,String(v));return this},json(d){body=d;return d}};
 try {await handler({query,env:{PORTAL_TRANSPARENCIA_API_KEY:env?.PORTAL_TRANSPARENCIA_API_KEY}},res);}
 catch {status=502;body={status:"error",rows:[],reason:"Falha na execução do conector legado"};headers.set("Cache-Control","no-store");}
 // Only equivalent indicators: never substitute the numeric DPF or CGU
 // aggregates for the historical catalog or authenticated paginated API.
 if(status===200 && query.live!=="1" && Object.hasOwn(compatible,query.id) &&
    body?.sourceMode==="snapshot" && env?.ASSETS?.fetch){
  try{
   const read=async path=>{const response=await env.ASSETS.fetch(new Request(new URL("/data/"+path,url.origin)));if(!response.ok)throw Error("asset");return response.json();};
   const r=await snapshotResponse({id:query.id,read,year:new Date().getUTCFullYear()});
   const s=r.body,[code,unit,period]=compatible[query.id];
   const annual=period==="anual";
   if(r.http===200 && s.indicator===query.id && s.code===code && s.unit===unit &&
      s.rows.every(x=>Number.isFinite(x.value)&&(annual?/^\d{4}$/.test(x.period)&&/^[A-Z]{3}$/.test(x.country):/^\d{4}-\d{2}-\d{2}$/.test(x.period))) &&
      s.rows.length>=body.rows.length && lastPeriod(s.rows)>=lastPeriod(body.rows)){
    body={...s,org:s.source,period,kind:s.classification,coverage:s.scope,sourceUpdatedAt:s.collected_at,
     sourceMode:"snapshot",fresh:false,liveStatus:"error",upstreamError:body.upstreamError,
     historicalFallbackVersion:body.version,snapshotSha256:s.sha256,
     version:createHash("sha256").update(JSON.stringify(s.rows)).digest("hex"),
     reason:"Snapshot oficial versionado do coletor GitHub; consulta direta indisponível. Coleta: "+s.collected_at+". Não é dado ao vivo."};
    headers.set("X-Data-Mode","snapshot");headers.set("Cache-Control","no-store");
   }
  }catch{/* retain original immutable fallback */}
 }
 return new Response(JSON.stringify(body??{status:"error",rows:[],reason:"Sem resposta"}),{status,headers});
}
