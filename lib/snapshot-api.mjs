export async function snapshotResponse({id,live,read,year}){
 const allowed=["dbgg","juros","selic","pop","imf","imfgdp","tesouro","siop","portal"];
 const error=(http,reason,extra={})=>({http,body:{status:"error",rows:[],reason,fresh:false,...extra}});
 const budget=id==="budget"||id===String(year);
 if(!allowed.includes(id)&&!budget)return error(400,"Indicador não suportado");
 if(live==="1")return error(503,"Consulta ao vivo indisponível; este serviço usa coleta GitHub versionada",{liveStatus:"unavailable"});
 try{
  const manifest=await read(budget?"budget-index.json":"manifest.json");
  const v=budget?manifest.years?.[String(year)]:manifest.indicators?.[id];
  if(!v||v.status!=="ok")return error(503,"Última coleta não confirmada", {collectorStatus:v?.status??"unknown",last_success:v?.last_success??null,last_valid:v?.latest??null});
  if(typeof v.sha256!=="string"||!/^[a-f0-9]{64}$/.test(v.sha256))return error(502,"Hash declarado inválido");
  const expected=budget?`budget/${year}/${v.sha256}.json`:`snapshots/${id}/${v.sha256}.json`;
  if(v.latest!==expected)return error(502,"Caminho do snapshot inválido");
  const s=await read(expected);
  if(!s||s.sha256!==v.sha256||!Array.isArray(s.rows)||!s.rows.length||s.rows.length!==v.count)return error(502,"Snapshot incompatível com manifesto");
  return {http:200,body:{...s,status:"ok",sourceMode:"snapshot",fresh:false,liveStatus:"not_requested",collectorStatus:v.status,last_success:v.last_success??null,retrievedAt:new Date().toISOString(),version:s.sha256,reason:"Snapshot versionado; não representa consulta ao vivo. Hash declarado conferido, não recalculado nesta rota."}};
 }catch{return error(502,"Falha ao recuperar manifesto ou snapshot");}
}
