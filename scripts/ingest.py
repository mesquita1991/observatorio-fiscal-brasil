#!/usr/bin/env python3
"""Daily, visitor-independent ingestion. Only official sources; no Vercel dependency."""
import csv, datetime as dt, hashlib, json, math, os, pathlib, time
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT/'public'/'data'
COUNTRIES='ARG AUS BRA CAN CHN DEU FRA GBR IDN IND ITA JPN KOR MEX RUS SAU TUR USA ZAF'.split()
TODAY=dt.datetime.now(dt.timezone.utc).date()
YEAR=TODAY.year
NOW=dt.datetime.now(dt.timezone.utc).isoformat()
SGS='https://api.bcb.gov.br/dados/serie/bcdata.sgs.'
IMF='https://www.imf.org/external/datamapper/api/v1/'
PORTAL='https://api.portaldatransparencia.gov.br/api-de-dados/despesas/por-orgao'
SIOP='https://www1.siop.planejamento.gov.br/sparql/'
IBGE='https://apisidra.ibge.gov.br/values/t/6579/n1/1/v/all/p/last%2010'
CKAN='https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=0998f610-bc25-4ce3-b32c-a873447500c2'
class Blocked(Exception): pass

def canon(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(obj): return hashlib.sha256(canon(obj)).hexdigest()
def number(v):
    if v is None or isinstance(v,bool): raise ValueError('número ausente/inválido')
    n=float(str(v).replace(',','.'))
    if not math.isfinite(n): raise ValueError('número não finito')
    return n

def read_json(url,headers=None,body=None):
    for attempt in range(3):
        try:
            req=Request(url,data=body,headers={'Accept':'application/json','User-Agent':'ObservatorioFiscalBrasil/3.0 (public-data ingestion)',**(headers or {})})
            with urlopen(req,timeout=40) as r:
                raw=r.read(30_000_001)
                if len(raw)>30_000_000: raise ValueError('resposta excede 30 MB')
                return json.loads(raw)
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2: raise RuntimeError('HTTP '+str(e.code)) from None
        except (TimeoutError,OSError) as e:
            if attempt==2: raise RuntimeError(type(e).__name__) from None
        time.sleep(2**attempt)

def series(code,days,name,unit):
    start=TODAY-dt.timedelta(days=days)
    # Monthly SGS series label each competence by the first day of its month.
    # Query the entire boundary month; keep daily Selic validation strict.
    monthly=code in (13762,5760)
    if monthly: start=start.replace(day=1)
    url=SGS+str(code)+'/dados?'+urlencode({'formato':'json','dataInicial':start.strftime('%d/%m/%Y'),'dataFinal':TODAY.strftime('%d/%m/%Y')})
    raw=read_json(url)
    if not isinstance(raw,list): raise ValueError('SGS: esquema inválido')
    rows=[]
    for r in raw:
        d=dt.datetime.strptime(r['data'],'%d/%m/%Y').date()
        if d>TODAY or d<start: raise ValueError('SGS: data fora da janela')
        if monthly and d.day!=1: raise ValueError('SGS: competência mensal inválida')
        rows.append({'period':d.isoformat(),'value':number(r['valor'])})
    return {'source':'Banco Central do Brasil','code':'SGS '+str(code),'url':url,'name':name,'unit':unit,'classification':'observado','scope':('janela móvel de '+str(days)+' dias, início alinhado ao mês civil' if monthly else 'janela móvel de '+str(days)+' dias'),'rows':rows}

def imf(code,name,unit):
    url=IMF+code+'/'+'/'.join(COUNTRIES)
    raw=read_json(url)
    values=raw['values'][code]
    rows=[]
    for c in COUNTRIES:
        for year,v in values.get(c,{}).items():
            if v is None: continue
            if not year.isdigit() or not 1900<=int(year)<=2100: raise ValueError('FMI: ano inválido')
            rows.append({'country':c,'period':year,'value':number(v)})
    if set(r['country'] for r in rows)!=set(COUNTRIES): raise ValueError('FMI: cobertura G20 incompleta')
    return {'source':'FMI / DataMapper','url':url,'code':code,'name':name,'unit':unit,'classification':'histórico, estimativas e projeções; classificação individual não fornecida pela API','scope':'19 países soberanos do G20; edição não inferida','rows':rows}

def pop():
    raw=read_json(IBGE)
    rows=[{'period':str(r['D3C']),'value':number(r['V'])} for r in raw[1:]]
    if any(not r['period'].isdigit() or int(r['period'])>YEAR or r['value']<=0 for r in rows): raise ValueError('IBGE: período ou população inválida')
    return {'source':'IBGE / SIDRA','code':'6579','url':IBGE,'name':'População residente estimada','unit':'pessoas','classification':'estimativa oficial','scope':'Brasil; anos retornados pela fonte','rows':rows}

def tesouro_numeric():
    import tesouro_dpf
    return tesouro_dpf.homologate(tesouro_dpf.collect())

def tesouro():
    try:
        raw=read_json(CKAN)
    except Exception as primary:
        # Direct official CKAN resource, no invented catalog records.
        resource_url='https://www.tesourotransparente.gov.br/ckan/api/3/action/resource_show?id=b6280ed3-ef7e-4569-954a-bded97c2c8a1'
        try:
            obj=read_json(resource_url)
            if obj.get('success') is not True or obj['result']['id']!='b6280ed3-ef7e-4569-954a-bded97c2c8a1': raise ValueError('recurso inesperado')
            z=obj['result']
            return {'source':'Tesouro Nacional / CKAN','code':z['id'],'url':resource_url,'name':'Recurso oficial da DPF','unit':'recursos','classification':'metadados; não representa extração numérica da DPF','scope':'apenas recurso CSV oficial; catálogo integral indisponível','rows':[{'id':z['id'],'name':z.get('name'),'format':z.get('format'),'url':z['url'],'modified':z.get('last_modified')}]}
        except Exception as secondary:
            raise RuntimeError('Catálogo: '+str(primary)[:70]+'; recurso: '+str(secondary)[:70]) from None
    if raw.get('success') is not True: raise ValueError('CKAN: falha')
    obj=raw['result']
    rows=[{'id':r['id'],'name':r.get('name'),'format':r.get('format'),'url':r.get('url'),'modified':r.get('last_modified') or r.get('metadata_modified')} for r in obj['resources']]
    return {'source':'Tesouro Nacional / CKAN','code':obj['id'],'url':CKAN,'name':'Catálogo oficial da DPF','unit':'recursos','classification':'metadados; não representa extração numérica da DPF','scope':'arquivos oficiais listados no catálogo','source_updated':obj.get('metadata_modified'),'rows':rows}

def siop():
    q='PREFIX loa: <http://vocab.e.gov.br/2013/09/loa#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> SELECT ?cod ?nome (MAX(?data) AS ?atualizacao) (SUM(?a) AS ?inicial) (SUM(?b) AS ?atual) (SUM(?c) AS ?empenhado) (SUM(?e) AS ?liquidado) (SUM(?f) AS ?pago) WHERE { GRAPH <http://orcamento.dados.gov.br/'+str(YEAR)+'/> { ?o loa:codigo "36000" ; loa:codigo ?cod ; rdfs:label ?nome . ?uo loa:temOrgao ?o . ?i a loa:ItemDespesa ; loa:temExercicio ?ex ; loa:temUnidadeOrcamentaria ?uo ; loa:valorDotacaoInicial ?a ; loa:valorLeiMaisCredito ?b ; loa:valorEmpenhado ?c ; loa:valorLiquidado ?e ; loa:valorPago ?f . ?ex loa:dataUltimaAtualizacao ?data . } } GROUP BY ?cod ?nome'
    raw=read_json(SIOP,{'Accept':'application/sparql-results+json','Content-Type':'application/x-www-form-urlencoded'},urlencode({'query':q,'format':'application/sparql-results+json'}).encode())
    rows=[]
    for b in raw['results']['bindings']:
        rows.append({'period':str(YEAR),'code':b['cod']['value'],'name':b['nome']['value'],'updated':b['atualizacao']['value'],**{k:number(b[k]['value']) for k in ['inicial','atual','empenhado','liquidado','pago']}})
    return {'source':'SIOP / SPARQL','code':'loa:ItemDespesa','url':SIOP,'query':q,'name':'Execução orçamentária — Ministério da Saúde','unit':'R$','classification':'execução do exercício','scope':'órgão 36000; não representa todos os órgãos','rows':rows}

def portal():
    key=os.environ.get('PORTAL_TRANSPARENCIA_API_KEY','').strip()
    if not key: raise Blocked('Secret PORTAL_TRANSPARENCIA_API_KEY não configurado.')
    rows=[]; seen=set()
    for page in range(1,101):
        url=PORTAL+'?'+urlencode({'ano':YEAR,'orgaoSuperior':'36000','pagina':page})
        batch=read_json(url,{'chave-api-dados':key})
        if not isinstance(batch,list) or any(not isinstance(x,dict) for x in batch): raise ValueError('CGU: esquema inválido')
        if not batch: break
        h=digest(batch)
        if h in seen: raise ValueError('CGU: página repetida')
        seen.add(h); rows.extend(batch)
    else: raise ValueError('CGU: limite de 100 páginas; não publicar resultado parcial')
    return {'source':'CGU / Portal da Transparência','code':'despesas/por-orgao','url':PORTAL,'params':{'ano':YEAR,'orgaoSuperior':'36000'},'name':'Despesas por órgão — Ministério da Saúde','unit':'dados de execução','classification':'execução anual; atualizada pela fonte','scope':'órgão superior 36000; paginação concluída','rows':rows}

def portal_open():
    import cgu_open
    # Use the official open annual archive, never require an API key.
    # Distinct scope and code prevent comparison with the authenticated API.
    return cgu_open.collect(YEAR)

SOURCES={
 'dbgg':lambda:series(13762,3650,'Dívida bruta do governo geral','% PIB'),
 'juros':lambda:series(5760,3650,'Juros nominais acumulados em 12 meses','% PIB'),
 'selic':lambda:series(432,365,'Meta Selic','% a.a.'),
 'pop':pop,'imf':lambda:imf('GGXWDG_NGDP','Dívida bruta do governo geral','% PIB'),
 'imfgdp':lambda:imf('NGDPD','PIB nominal','US$ bilhões'),
 'tesouro':tesouro_numeric,'siop':siop,'portal':portal_open}

def atomic(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(canon(obj)+b'\n')
    tmp.replace(path)

def validate(id,s):
    rows=s['rows']
    if not isinstance(rows,list) or not rows: raise ValueError('sem registros válidos')
    if any(not isinstance(r,dict) for r in rows): raise ValueError('linha inválida')
    if id in ('dbgg','juros','selic','pop','imf','imfgdp','siop'):
        keys=[(r.get('country'),r.get('period'),r.get('code')) for r in rows]
        if len(keys)!=len(set(keys)): raise ValueError('chave duplicada')
    s['rows']=sorted(rows,key=lambda r:(str(r.get('country','')),str(r.get('period','')),str(r.get('code','')),canon(r)))
    # Never hash timestamps from collection or moving query parameters as part of the content.
    return digest({k:s[k] for k in ['source','code','unit','classification','scope','rows']})

def ingest():
    manifest_path=DATA/'manifest.json'
    previous=json.loads(manifest_path.read_text()) if manifest_path.exists() else {'indicators':{}}
    old=previous.get('indicators',{})
    manifest={'schema':1,'attempted_at':NOW,'indicators':{}}
    for id,fetch in SOURCES.items():
        last=old.get(id,{})
        try:
            s=fetch(); h=validate(id,s); rel='snapshots/'+id+'/'+h+'.json'
            path=DATA/rel
            if path.exists():
                stored=json.loads(path.read_text())
                if stored.get('sha256')!=h or validate(id,stored)!=h: raise ValueError('versão anterior corrompida; não sobrescrever')
            else: atomic(path,{'schema':1,'indicator':id,'sha256':h,'collected_at':NOW,**s})
            history=list(dict.fromkeys([rel]+last.get('history',[])))
            manifest['indicators'][id]={'status':'ok','latest':rel,'sha256':h,'last_success':NOW,'history':history,'count':len(s['rows']),'name':s['name'],'source':s['source']}
        except Exception as e:
            # Never echo credentials or response bodies.
            err=str(e).replace(os.environ.get('PORTAL_TRANSPARENCIA_API_KEY') or '\x00','[redacted]')[:180]
            manifest['indicators'][id]={**last,'status':'blocked' if isinstance(e,Blocked) else 'error','error':err}
        print(id,manifest['indicators'][id]['status'],flush=True)
    atomic(manifest_path,manifest)
    atomic(DATA/'runs'/(NOW.replace(':','-')+'.json'),manifest)
    return 0 if all(x['status']=='ok' for x in manifest['indicators'].values()) else 2

if __name__=='__main__':
    rc=ingest()
    # Separate annual archive; failure cannot erase core snapshots.
    import budget
    budget_ok=budget.run()
    raise SystemExit(0 if rc==0 and budget_ok else 2)
