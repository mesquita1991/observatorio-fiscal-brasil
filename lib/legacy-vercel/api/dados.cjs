'use strict';
const legacy=require('../lib/legacy.cjs');
const snapshots=require('../lib/snapshots.json');
const crypto=require('node:crypto');
module.exports=async(req,res)=>{
 const id=String(req.query.id||'');
 if(!Object.hasOwn(snapshots,id))return legacy(req,res);
 const headers={};let code=200;
 const intercepted={setHeader(k,v){headers[k]=v;return this},status(n){code=n;return this},json(d){return d}};
 let data;
 try{data=await legacy(req,intercepted)}catch(e){data={status:'error',reason:String(e.message||e).slice(0,180),rows:[]}}
 if(code===200&&data&&data.status==='error'&&req.query.live!=='1'){
   const s=snapshots[id],attempt=data.retrievedAt||new Date().toISOString();
   data={...s,status:'ok',sourceMode:'snapshot',liveStatus:'error',fresh:false,classification:s.kind,reason:'BASE DE REFERÊNCIA FIXA — consulta automática indisponível. '+s.coverage+' Fonte publicada em '+s.sourceUpdatedAt+'.',upstreamError:data.reason,sourceVerifiedDate:'2026-11-29',retrievedAt:attempt,version:crypto.createHash('sha256').update(JSON.stringify(s.rows)).digest('hex')};
   headers['Cache-Control']='public, s-maxage=300, stale-while-revalidate=60';headers['X-Data-Mode']='snapshot';
 }else if(data&&data.status==='ok'){
   const fixed=Boolean(data.vintage);data={...data,sourceMode:fixed?'official-edition':'api',fresh:!fixed,liveStatus:fixed?'error':'ok'};if(fixed)data.reason='EDIÇÃO OFICIAL FIXA — '+(data.coverage||data.vintage);headers['X-Data-Mode']=data.sourceMode;
 }
 for(const [k,v] of Object.entries(headers))res.setHeader(k,v);
 res.setHeader('X-Content-Type-Options','nosniff');
 return res.status(code).json(data||{status:'error',rows:[],reason:'Sem resposta do conector'});
};