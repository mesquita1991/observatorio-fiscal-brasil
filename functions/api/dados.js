import handler from "../../lib/legacy-vercel/api/dados.cjs";
export async function onRequestGet({request,env}) {
 const url=new URL(request.url), query=Object.fromEntries(url.searchParams);
 let status=200, body, headers=new Headers({"Content-Type":"application/json; charset=utf-8","X-Content-Type-Options":"nosniff"});
 const res={status(n){status=n;return this},setHeader(k,v){headers.set(k,String(v));return this},json(d){body=d;return d}};
 try {await handler({query,env:{PORTAL_TRANSPARENCIA_API_KEY:env?.PORTAL_TRANSPARENCIA_API_KEY}},res);}
 catch {status=502;body={status:"error",rows:[],reason:"Falha na execução do conector legado"};headers.set("Cache-Control","no-store");}
 return new Response(JSON.stringify(body??{status:"error",rows:[],reason:"Sem resposta"}),{status,headers});
}
