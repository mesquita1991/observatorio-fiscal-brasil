#!/usr/bin/env python3
"""Independent public-source ingestion. No third-party proxy or Vercel dependency."""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import pathlib
import time
import urllib.request
import urllib.parse
import urllib.error

ROOT=pathlib.Path(__file__).resolve().parents[1]/"public"/"data"
NOW=dt.datetime.now(dt.timezone.utc)
TODAY=NOW.date()
YEAR=TODAY.year
STAMP=NOW.isoformat(timespec="seconds")
COUNTRIES=set("ARG AUS BRA CAN CHN DEU FRA GBR IDN IND ITA JPN KOR MEX RUS SAU TUR USA ZAF".split())
SGS="https://api.bcb.gov.br/dados/serie/bcdata.sgs."
IMF="https://www.imf.org/external/datamapper/api/v1/"
CGU="https://api.portaldatransparencia.gov.br/api-de-dados/despesas/por-orgao"
SIOP="https://www1.siop.planejamento.gov.br/sparql/"
ORG="36000"
DEFS={
"dbgg":("BCB","SGS 13762","Dívida bruta do governo geral","% PIB"),
"juros":("BCB","SGS 5760","Juros nominais acumulados em 12 meses","% PIB"),
"selic":("BCB","SGS 432","Meta Selic","% a.a."),
"pop":("IBGE","SIDRA 6579","População residente estimada","pessoas"),
"imf":("FMI","GGXWDG_NGDP","Dívida bruta do governo geral","% PIB"),
"imfgdp":("FMI","NGDPD","PIB nominal","US$ bilhões"),
"tesouro":("Tesouro Nacional","CKAN DPF","Catálogo de recursos da dívida federal","metadados"),
"siop":("SIOP","RDF loa:ItemDespesa","Execução do Ministério da Saúde","R$"),
"portal":("CGU","despesas/por-orgao","Despesas do Ministério da Saúde","R$")
}
def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def read(path,default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)
def number(x):
    if x is None or isinstance(x,bool): raise ValueError("Valor ausente/inválido")
    n=float(str(x).replace(",","."))
    if not math.isfinite(n): raise ValueError("Valor não finito")
    return int(n) if n.is_integer() else n
def fetch(url,headers=None,body=None):
    hdr={"Accept":"application/json","User-Agent":"ObservatorioFiscalBrasil/3.0 (public-data; github.com/mesquita1991/observatorio-fiscal-brasil)"}
    hdr.update(headers or {})
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,data=body,headers=hdr)
            with urllib.request.urlopen(req,timeout=40) as resp:
                raw=resp.read(20_000_001)
                if len(raw)>20_000_000: raise ValueError("Limite de resposta excedido")
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code not in (408,429,500,502,503,504) or attempt==2: raise RuntimeError("HTTP "+str(e.code)) from None
        except (TimeoutError,urllib.error.URLError) as e:
            if attempt==2: raise RuntimeError("Falha de transporte: "+type(e).__name__) from None
        time.sleep(2**attempt)
    raise RuntimeError("Falha de consulta")
def query(url,params): return url+"?"+urllib.parse.urlencode(params)
def sgs(code,days):
    start=TODAY-dt.timedelta(days=days)
    url=query(SGS+code+"/dados",{"formato":"json","dataInicial":start.strftime("%d/%m/%Y"),"dataFinal":TODAY.strftime("%d/%m/%Y")})
    raw=fetch(url); out=[]
    for x in raw:
        d=dt.datetime.strptime(x["data"],"%d/%m/%Y").date()
        if d>TODAY or d<start: raise ValueError("Data fora da janela")
        out.append({"period":d.isoformat(),"value":number(x["valor"])})
    return url,{"classification":"observado","coverage":"Janela móvel de "+str(days)+" dias","periodicity":"diária" if code=="432" else "mensal"},out
def pop():
    url="https://apisidra.ibge.gov.br/values/t/6579/n1/1/v/all/p/last%2010"
    raw=fetch(url); rows=[]
    for x in raw[1:]:
        p=str(x.get("D3C") or x.get("D3N"))
        if not p.isdigit() or int(p)>YEAR: raise ValueError("Período SIDRA inesperado")
        v=number(x["V"])
        if v<=0 or v!=int(v): raise ValueError("População inválida")
        rows.append({"period":p,"value":v})
    return url,{"classification":"estimativa oficial","coverage":"Brasil; últimos 10 períodos disponíveis"},rows
def imf(code):
    url=IMF+code
    raw=fetch(url); rows=[]
    for country,series in raw["values"][code].items():
        if country not in COUNTRIES: continue
        for p,v in series.items():
            if v is None or v in ("","--","n/a"): continue
            if not str(p).isdigit(): raise ValueError("Ano FMI inválido")
            if int(p)<2000: continue
            rows.append({"country":country,"period":str(p),"value":number(v)})
    if set(r["country"] for r in rows)!=COUNTRIES: raise ValueError("Cobertura G20 incompleta")
    return url,{"classification":"observações, estimativas e projeções; classificação por célula não informada pela API","coverage":"19 países soberanos do G20; desde 2000"},rows
def tesouro():
    url="https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=0998f610-bc25-4ce3-b32c-a873447500c2"
    raw=fetch(url)
    if not raw["success"]: raise ValueError("CKAN sem sucesso")
    z=raw["result"]
    rows=[{"id":x["id"],"name":x.get("name"),"format":x.get("format"),"url":x["url"],"modified":x.get("last_modified")} for x in z["resources"]]
    return url,{"classification":"catálogo; não é estoque numérico","coverage":z.get("title"),"sourceUpdatedAt":z.get("metadata_modified")},rows
def siop():
    q='''PREFIX loa: <http://vocab.e.gov.br/2013/09/loa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?cod ?nome (MAX(?data) AS ?atualizacao) (SUM(?a) AS ?inicial) (SUM(?b) AS ?atual) (SUM(?c) AS ?empenhado) (SUM(?e) AS ?liquidado) (SUM(?f) AS ?pago) WHERE { GRAPH <http://orcamento.dados.gov.br/'''+str(YEAR)+'''/> { ?o loa:codigo "36000" ; loa:codigo ?cod ; rdfs:label ?nome . ?uo loa:temOrgao ?o . ?i a loa:ItemDespesa ; loa:temExercicio ?ex ; loa:temUnidadeOrcamentaria ?uo ; loa:valorDotacaoInicial ?a ; loa:valorLeiMaisCredito ?b ; loa:valorEmpenhado ?c ; loa:valorLiquidado ?e ; loa:valorPago ?f . ?ex loa:dataUltimaAtualizacao ?data . } } GROUP BY ?cod ?nome'''
    raw=fetch(SIOP,{"Accept":"application/sparql-results+json","Content-Type":"application/x-www-form-urlencoded"},urllib.parse.urlencode({"query":q,"format":"application/sparql-results+json","timeout":"30000"}).encode())
    rows=[]
    for r in raw["results"]["bindings"]:
        v={k:x["value"] for k,x in r.items()}
        rows.append({"period":str(YEAR),"code":v["cod"],"name":v["nome"],"updated":v["atualizacao"],**{k:number(v[k]) for k in ("inicial","atual","empenhado","liquidado","pago")}})
    if len(rows)!=1 or rows[0]["code"]!=ORG: raise ValueError("Escopo SIOP inesperado")
    return SIOP,{"classification":"execução orçamentária; consulta agregada","coverage":"Órgão 36000, não total nacional","query":q},rows
def portal():
    key=os.getenv("PORTAL_TRANSPARENCIA_API_KEY")
    if not key: raise PermissionError("Secret PORTAL_TRANSPARENCIA_API_KEY não configurado")
    rows=[]; seen=set()
    for p in range(1,101):
        url=query(CGU,{"ano":YEAR,"orgaoSuperior":ORG,"pagina":p})
        raw=fetch(url,{"chave-api-dados":key})
        if not isinstance(raw,list): raise ValueError("Formato CGU inesperado")
        if not raw: break
        h=digest(raw)
        if h in seen: raise ValueError("Página repetida")
        seen.add(h)
        if any(not isinstance(x,dict) for x in raw): raise ValueError("Registro CGU inválido")
        rows.extend(raw)
    else: raise ValueError("Limite de páginas; não publicar recorte incompleto")
    # This endpoint returns public expenditure aggregates, never credential headers.
    return query(CGU,{"ano":YEAR,"orgaoSuperior":ORG,"pagina":1}),{"classification":"execução anual","coverage":"Órgão superior 36000; todas as páginas até resposta vazia","pages":p-1},rows
TASKS={"dbgg":lambda:sgs("13762",3652),"juros":lambda:sgs("5760",3652),"selic":lambda:sgs("432",365),"pop":pop,"imf":lambda:imf("GGXWDG_NGDP"),"imfgdp":lambda:imf("NGDPD"),"tesouro":tesouro,"siop":siop,"portal":portal}
def collect(id):
    org,code,name,unit=DEFS[id]
    try:
        url,meta,rows=TASKS[id]()
        if not rows: raise ValueError("Nenhum registro")
        rows=sorted(rows,key=lambda r:(str(r.get("country","")),str(r.get("period","")),canonical(r)))
        if len({canonical(r) for r in rows})!=len(rows): raise ValueError("Registros duplicados")
        if id in ("dbgg","juros","selic","pop","imf","imfgdp"):
            keys=[(r.get("country",""),r["period"]) for r in rows]
            if len(set(keys))!=len(keys): raise ValueError("Chave temporal duplicada")
        content={"schemaVersion":1,"id":id,"org":org,"code":code,"name":name,"unit":unit,"source":url,"metadata":meta,"rows":rows}
        version=digest(content)
        target=ROOT/"versions"/id/(version+".json")
        if target.exists():
            if digest(read(target,{}))!=version: raise ValueError("Versão existente corrompida")
        else: write(target,content)
        return {"id":id,"name":name,"status":"ok","version":version,"file":"versions/"+id+"/"+version+".json","records":len(rows),"checkedAt":STAMP}
    except Exception as e:
        # Do not print secrets, request headers, or raw exception payloads.
        msg=str(e)
        key=os.getenv("PORTAL_TRANSPARENCIA_API_KEY")
        if key: msg=msg.replace(key,"[redacted]")
        return {"id":id,"name":name,"status":"blocked" if isinstance(e,PermissionError) else "error","error":msg[:220],"checkedAt":STAMP}
def main():
    previous=read(ROOT/"manifest.json",{"indicators":{}})
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        latest=list(pool.map(collect,TASKS))
    indicators={}
    for row in latest:
        id=row["id"]; old=previous.get("indicators",{}).get(id,{})
        if row["status"]=="ok":
            row["firstSeenAt"]=old.get("firstSeenAt",STAMP) if old.get("version")==row["version"] else STAMP
        elif old.get("file"):
            row["lastGood"]={k:old[k] for k in ("file","version","records","firstSeenAt","checkedAt") if k in old}
        elif old.get("lastGood"): row["lastGood"]=old["lastGood"]
        indicators[id]=row
    manifest={"schemaVersion":1,"checkedAt":STAMP,"directOk":sum(x["status"]=="ok" for x in latest),"total":len(TASKS),"indicators":indicators}
    write(ROOT/"manifest.json",manifest)
    write(ROOT/"runs"/(NOW.strftime("%Y%m%dT%H%M%SZ")+".json"),manifest)
    print(json.dumps({"directOk":manifest["directOk"],"total":manifest["total"],"status":{x["id"]:x["status"] for x in latest}},ensure_ascii=False))
if __name__=="__main__": main()
