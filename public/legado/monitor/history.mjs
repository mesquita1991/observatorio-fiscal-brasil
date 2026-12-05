// Importação explícita de histórico exportado de outro domínio. Não sobrescreve versões existentes.
export async function mergeHistory(existing,incoming){
 const validKey=k=>/^(dbgg|juros|selic|pop|imf|imfgdp|tesouro|portal|siop:[0-9]{4})$/.test(k);
 if(!incoming||typeof incoming!=="object"||Array.isArray(incoming))throw Error("Arquivo de histórico inválido");
 const result=Object.assign(Object.create(null),existing);
 for(const [key,rows] of Object.entries(incoming)){
  if(!validKey(key)||!Array.isArray(rows)||rows.length>10)throw Error("Chave ou quantidade de versões inválida");
  for(const d of rows){
   if(!d||d.status!=="ok"||!Array.isArray(d.rows)||(!d.rows.length&&key!=="portal")||!(/^[a-f0-9]{64}$/.test(d.version||""))||!Number.isFinite(Date.parse(d.retrievedAt)))throw Error("Versão inválida");
   if(d.url && !/^https:\/\//i.test(d.url))throw Error("URL de fonte inválida");
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(JSON.stringify(d.rows))))).map(x=>x.toString(16).padStart(2,"0")).join("");
   if(hash!==d.version)throw Error("Hash de versão divergente");
  }
  const merged=new Map();for(const d of [...(result[key]||[]),...rows]){if(!merged.has(d.version))merged.set(d.version,d);}
  if(merged.size>10)throw Error("Mais de 10 versões: exporte e preserve os dois históricos separadamente; nada importado");
  result[key]=[...merged.values()].sort((a,b)=>Date.parse(b.retrievedAt)-Date.parse(a.retrievedAt));
 }
 return result;
}
