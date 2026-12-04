import { snapshotResponse } from "../../lib/snapshot-api.mjs";
export async function onRequestGet({request,env}) {
 const url=new URL(request.url);
 const read=async path=>{const asset=new URL("/data/"+path,url.origin);const response=await env.ASSETS.fetch(new Request(asset));if(!response.ok)throw Error("asset");return response.json();};
 const result=await snapshotResponse({id:url.searchParams.get("id")||"",live:url.searchParams.get("live"),read,year:new Date().getUTCFullYear()});
 return new Response(JSON.stringify(result.body),{status:result.http,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store","X-Data-Mode":"snapshot","X-Content-Type-Options":"nosniff"}});
}
