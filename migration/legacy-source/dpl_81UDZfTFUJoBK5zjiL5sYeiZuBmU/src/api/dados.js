const crypto=require('node:crypto');
const currentYear=()=>new Date().getUTCFullYear();
const bcb='https://api.bcb.gov.br/dados/serie/bcdata.sgs.';
const defs={
dbgg:{org:'Banco Central',name:'Dívida bruta do governo geral',unit:'% PIB',url:bcb+'13762/dados/ultimos/120?formato=json',period:'mensal',kind:'observado',code:'SGS 13762'},
juros:{org:'Banco Central',name:'Juros nominais — setor público consolidado, 12 meses',unit:'% PIB',url:bcb+'5760/dados/ultimos/120?formato=json',period:'mensal',kind:'observado',code:'SGS 5760'},
selic:{org:'Banco Central',name:'Meta Selic',unit:'% a.a.',url:bcb+'432/dados/ultimos/365?formato=json',period:'diária',kind:'observado',code:'SGS 432'},
pop:{org:'IBGE',name:'População residente estimada',unit:'pessoas',url:'https://apisidra.ibge.gov.br/values/t/6579/n1/1/v/all/p/last%2010',period:'anual',kind:'estimativa oficial',code:'SIDRA 6579'},
imf:{org:'FMI',name:'Dívida bruta do governo geral',unit:'% PIB',url:'https://www.imf.org/external/datamapper/api/v1/GGXWDG_NGDP',period:'anual',kind:'histórico e projeções WEO',code:'GGXWDG_NGDP'},
imfgdp:{org:'FMI',name:'PIB nominal',unit:'US$ bilhões',url:'https://www.imf.org/external/datamapper/api/v1/NGDPD',period:'anual',kind:'histórico e projeções WEO',code:'NGDPD'},
tesouro:{org:'Tesouro Nacional',name:'Estoque da Dívida Pública Federal — recursos oficiais',unit:'metadados e arquivos',url:'https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=0998f610-bc25-4ce3-b32c-a873447500c2',period:'mensal',kind:'catálogo, não extração numérica',code:'CKAN 0998f610-bc25-4ce3-b32c-a873447500c2'},
siop:{org:'SIOP',name:'Execução orçamentária por órgão',unit:'R$',url:'https://www1.siop.planejamento.gov.br/sparql/',period:'exercício, carga de execução',kind:'dotação e execução',code:'RDF loa:ItemDespesa'},
portal:{org:'Portal da Transparência',name:'Despesas anuais por órgão — consulta autenticada',unit:'dados de execução',url:'https://api.portaldatransparencia.gov.br/api-de-dados/despesas/por-orgao',period:'anual',kind:'execução do Poder Executivo Federal',code:'despesas/por-orgao'}
};
const countries=['BRA','USA','CHN','JPN','GBR','FRA','ITA','DEU','IND','CAN','MEX','AUS','KOR','IDN','RUS','ARG','SAU','TUR','ZAF'];
function num(v){if(v===null||v===undefined||v===''||v==='-'||v==='...')return null;const n=Number(String(v).replace(',','.'));return Number.isFinite(n)?n:null}
async function fetchJSON(url,opt={},timeout=8500){let r=await fetch(url,{...opt,headers:{Accept:'application/json',...(opt.headers||{})},signal:AbortSignal.timeout(timeout)});if(!r.ok)throw Error('HTTP '+r.status);return r.json()}
function hash(rows){return crypto.createHash('sha256').update(JSON.stringify(rows)).digest('hex')}
function result(d,rows,extra={}){if(!rows.length)throw Error('Resposta sem registros válidos');return {...d,status:'ok',retrievedAt:new Date().toISOString(),version:hash(rows),rows,...extra}}
async function portal(d,year,org,page){
if(!process.env.PORTAL_TRANSPARENCIA_API_KEY)return {...d,status:'blocked',reason:'Chave gratuita não configurada. Consulte https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email',rows:[]};
const query=(p)=>d.url+'?'+new URLSearchParams({ano:String(year),orgaoSuperior:org,pagina:String(p)}).toString();
const started=Date.now(),rows=[],seen=new Set(),pages=[];let complete=false,reason=null,p=page;
for(;p<page+5;p++){
const left=10500-(Date.now()-started);if(left<500){reason='Limite de tempo; continue pela próxima página.';break}
try{const raw=await fetchJSON(query(p),{headers:{'chave-api-dados':process.env.PORTAL_TRANSPARENCIA_API_KEY}},Math.min(6500,left));if(!Array.isArray(raw)||raw.some(r=>!r||typeof r!=='object'||Array.isArray(r)))throw Error('Formato inesperado da CGU');
if(!raw.length){complete=true;break}
const h=hash(raw);if(seen.has(h))throw Error('Página repetida; paginação interrompida');seen.add(h);rows.push(...raw);pages.push(p);
}catch(e){reason=String(e.message).slice(0,180);if(!pages.length)throw e;break}
}
return {...d,url:query(page),status:'ok',retrievedAt:new Date().toISOString(),version:hash(rows),rows,year,orgaoSuperior:org,pagination:{firstPage:page,pagesRead:pages,complete:complete&&page===1,endReached:complete,nextPage:complete?null:p,warning:reason},scope:complete&&page===1?'Consulta anual completa para o órgão superior selecionado, não é total nacional.':'Recorte paginado; não é total do órgão. Consulte pagination.nextPage quando disponível.',...(reason?{warning:reason}:{})};
}
async function get(id,year,month,org,page){let d=defs[id];try{
if(['dbgg','juros','selic'].includes(id)){let raw=await fetchJSON(d.url);return result(d,raw.map(x=>({period:x.data.split('/').reverse().join('-'),value:num(x.valor)})).filter(x=>x.value!==null).sort((a,b)=>a.period.localeCompare(b.period)))}
if(id==='pop'){let raw=await fetchJSON(d.url);let rows=raw.slice(1).map(x=>({period:x.D3C||x.D3N,value:num(x.V),variable:x.D2N,unit:x.MN})).filter(x=>x.value!==null);return result(d,rows)}
if(id==='imf'||id==='imfgdp'){let raw=await fetchJSON(d.url+'/'+countries.join('/'));let v=raw.values?.[d.code];if(!v)throw Error('Esquema inesperado');let rows=Object.entries(v).flatMap(([country,series])=>Object.entries(series).map(([period,value])=>({country,period,value:num(value)}))).filter(x=>x.value!==null).sort((a,b)=>a.country.localeCompare(b.country)||a.period.localeCompare(b.period));return result({...d,url:d.url+'/'+countries.join('/')},rows,{classification:'O DataMapper reúne anos observados, estimativas e projeções; não classifica cada ponto nesta resposta. Consulte a edição WEO.'})}
if(id==='tesouro'){let raw=await fetchJSON(d.url);if(!raw.success)throw Error('CKAN sem sucesso');let z=raw.result;return result(d,z.resources.map(x=>({name:x.name,format:x.format,url:x.url,modified:x.last_modified||x.metadata_modified||null,id:x.id})),{sourceUpdatedAt:z.metadata_modified,description:z.title})}
if(id==='siop'){let query='PREFIX loa: <http://vocab.e.gov.br/2013/09/loa#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> SELECT ?cod ?nome ?data (SUM(?a) AS ?inicial) (SUM(?b) AS ?atual) (SUM(?c) AS ?empenhado) (SUM(?e) AS ?liquidado) (SUM(?f) AS ?pago) WHERE { GRAPH <http://orcamento.dados.gov.br/'+year+'/> { ?i a loa:ItemDespesa ; loa:temExercicio ?ex ; loa:temUnidadeOrcamentaria ?uo ; loa:valorDotacaoInicial ?a ; loa:valorLeiMaisCredito ?b ; loa:valorEmpenhado ?c ; loa:valorLiquidado ?e ; loa:valorPago ?f . ?ex loa:dataUltimaAtualizacao ?data . ?uo loa:temOrgao ?o . ?o loa:codigo ?cod ; rdfs:label ?nome . } } GROUP BY ?cod ?nome ?data ORDER BY ?cod';
let raw=await fetchJSON(d.url,{method:'POST',headers:{Accept:'application/sparql-results+json','Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({query}).toString()});let rows=raw.results.bindings.map(x=>({period:String(year),code:x.cod.value,name:x.nome.value,updated:x.data.value,inicial:num(x.inicial.value),atual:num(x.atual.value),empenhado:num(x.empenhado.value),liquidado:num(x.liquidado.value),pago:num(x.pago.value)}));return result(d,rows,{query,sourceUpdatedAt:rows[0]?.updated})}
if(id==='portal')return await portal(d,year,org,page);
}catch(e){return {...d,status:'error',reason:String(e.message).slice(0,180),retrievedAt:new Date().toISOString(),rows:[]}}}
module.exports=async(req,res)=>{const id=String(req.query.id||'');const y=Number(req.query.year||currentYear()),m=Number(req.query.month||1),o=String(req.query.org||'36000'),p=Number(req.query.page||1);if(!Object.hasOwn(defs,id)||!Number.isInteger(y)||y<2000||y>currentYear()+1||!Number.isInteger(m)||m<1||m>12||!/^\d{5}$/.test(o)||!Number.isInteger(p)||p<1||p>1000){return res.status(400).json({error:'Parâmetros inválidos',ids:Object.keys(defs)})}const data=await get(id,y,m,o,p);res.setHeader('Cache-Control',data.status==='ok'?'public, s-maxage=3600, stale-while-revalidate=600':'no-store');res.setHeader('X-Content-Type-Options','nosniff');res.status(200).json(data)};