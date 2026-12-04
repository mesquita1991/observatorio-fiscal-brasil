/* MNEH 1.0 — deterministic calculations; data source atlas_dados.json */
export function buildEngine(D) {
 const by=Object.fromEntries(D.series.map(s=>[s.id,s]));const day=86400000;
 const valid=x=>typeof x==="number"&&Number.isFinite(x);
 const yearDate=y=>Date.UTC(y,0,1);
 const date=s=>{const m=/^(\d{2})\/(\d{2})\/(\d{4})$/.exec(s);if(!m)return null;const t=Date.UTC(+m[3],+m[2]-1,+m[1]);const d=new Date(t);return d.getUTCFullYear()===+m[3]&&d.getUTCMonth()===+m[2]-1&&d.getUTCDate()===+m[1]?t:null};
 const endMonth=s=>{const m=/^(\d{4})-(\d{2})$/.exec(s);return m?Date.UTC(+m[1],+m[2],1):null};
 const firstMonth=s=>{const m=/^(\d{4})-(\d{2})$/.exec(s);return m?Date.UTC(+m[1],+m[2]-1,1):null};
 const cutoff=Date.UTC(2026,11,3);
 const record=r=>{const [a,b]=r.periodo.split("–");const start=date(a),end=b==="em exercício"?cutoff:date(b);return {...r,start,end,days:start!==null&&end!==null&&end>start?(end-start)/day:null,ongoing:b==="em exercício"}};
 const records=D.registros.map(record);
 const full=x=>x.inicio===x.ano+"-01"&&x.fim===x.ano+"-12"&&x.status!=="parcial"&&valid(x.valor);
 const series=(id)=>by[id]?.dados||[];
 const observations=(id,rec,partial=false)=>rec.days===null?[]:series(id).filter(x=>valid(x.valor)&&(partial||full(x))&&firstMonth(x.inicio)!==null&&endMonth(x.fim)!==null&&firstMonth(x.inicio)>=rec.start&&endMonth(x.fim)<=rec.end).sort((a,b)=>a.ano-b.ano);
 const geom=values=>values.length&&values.every(v=>valid(v)&&v> -100)?100*Math.expm1(values.reduce((s,v)=>s+Math.log1p(v/100),0)/values.length):null;
 const compound=values=>values.length&&values.every(v=>valid(v)&&v> -100)?100*Math.expm1(values.reduce((s,v)=>s+Math.log1p(v/100),0)):null;
 const pct=(a,b)=>valid(a)&&valid(b)&&b>0?100*a/b:null;
 const percap=(a,p)=>valid(a)&&valid(p)&&p>0? a*1000/p:null;
 const change=(a,b)=>valid(a)&&valid(b)&&b>0?100*(a/b-1):null;
 const median=v=>{const a=v.filter(valid).sort((x,y)=>x-y),n=a.length;return n?(a[(n-1)>>1]+a[n>>1])/2:null};
 const robust=(x,v)=>{const a=v.filter(valid),m=median(a),mad=median(a.map(y=>Math.abs(y-m)));return valid(x)&&a.length>=5&&mad>0?.67448975*(x-m)/mad:null};
 const map=(id,y)=>series(id).find(x=>x.ano===y&&full(x))||null;
 const factor=(id,y,base)=>{if(!Number.isInteger(y)||!Number.isInteger(base))return null;const lo=Math.min(y,base),hi=Math.max(y,base);let f=1;for(let k=lo+1;k<=hi;k++){const r=map(id,k);if(!r||r.valor<=-100)return null;f*=1+r.valor/100}return y<=base?f:1/f};
 const real=(value,id,y,base)=>{const f=factor(id,y,base);return valid(value)&&f!==null?value*f:null};
 const profile=rec=>{const metrics={};for(const id of ["ipca","pib","pibpc"]){let obs=observations(id,rec),vals=obs.map(x=>x.valor),before=rec.days===null?null:map(id,new Date(rec.start).getUTCFullYear()-1);let value=geom(vals);metrics[id]={n:obs.length,years:obs.map(x=>x.ano),value,compound:compound(vals),before:before?.valor??null,delta:valid(value)&&before?value-before.valor:null,obs,baseline:before,coverage:rec.days?obs.reduce((s,x)=>s+(endMonth(x.fim)-firstMonth(x.inicio))/day,0)/rec.days:null}}const partial=observations("ipca",rec,true).filter(x=>!full(x));return {...rec,metrics,partial}};
 const profiles=records.map(profile);
 const context=(p,id)=>{const m=p.metrics[id];if(!m.n)return null;const groups=m.years.map(y=>y<1999?"1995–1998":"1999–2025");if(new Set(groups).size!==1)return null;const cohort=series(id).filter(x=>full(x)&&(x.ano<1999?"1995–1998":"1999–2025")===groups[0]);const ref=cohort.map(x=>x.valor);return {regime:groups[0],n:ref.length,median:median(ref),z:robust(m.value,ref),difference:m.value-median(ref),reference:cohort.map(x=>x.ano)}};
 const annual=()=>series("pibnom").filter(full).map(x=>{const y=x.ano,p=map("pop",y),pc=map("pibpcnom",y);return {ano:y,pibnom:x.valor,pop:p?.valor??null,pibpcCalculado:percap(x.valor,p?.valor),pibpcPublicado:pc?.valor??null,pibReal2024:real(x.valor,"deflator",y,2024),pibpcReal2024:pc?real(pc.valor,"deflator",y,2024):null,ipcaFimAno2025:factor("ipca",y,2025),pibBase100:factor("pib",2001,y)===null?null:100*factor("pib",2001,y),fontes:[x,p,pc].filter(Boolean),deflatores:series("deflator").filter(r=>r.ano>y&&r.ano<=2024)}});
 const sensitivity=(p,q,weight,benchmark=4.5)=>{const common=x=>{const a=x.metrics.pib.obs.filter(r=>r.ano>=1999&&x.metrics.ipca.years.includes(r.ano));return {years:a.map(r=>r.ano),growth:geom(a.map(r=>r.valor)),infl:geom(a.map(r=>map("ipca",r.ano).valor))}};let a=common(p),b=common(q);if(!a.years.length||!b.years.length||!valid(benchmark)||!valid(weight)||weight<0||weight>1)return null;const refs=series("pib").filter(x=>full(x)&&x.ano>=1999&&map("ipca",x.ano));const g=refs.map(x=>x.valor),i=refs.map(x=>-Math.abs(map("ipca",x.ano).valor-benchmark));const score=x=>{const gz=robust(x.growth,g),iz=robust(-Math.abs(x.infl-benchmark),i);return gz===null||iz===null?null:{...x,gz,iz,score:weight*gz+(1-weight)*iz}};return {a:score(a),b:score(b),weight,benchmark,reference:refs.map(x=>x.ano)}};
 return {records,profiles,annual,series,geom,compound,pct,percap,change,median,robust,factor,real,context,sensitivity,date,cutoff};
}
