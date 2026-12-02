"""CGU open annual budget snapshot. No API credential; no implied liquidation."""
import csv, datetime as dt, decimal, hashlib, io, json, pathlib, re, tempfile, unicodedata, zipfile
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from collections import defaultdict
from decimal import Decimal as D
ROOT="https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/orcamento-despesa/"
DICT="https://portaldatransparencia.gov.br/dicionario-de-dados/orcamento-da-despesa"
MAX_ZIP=512*1024**2
MAX_CSV=3*1024**3
ORG="36000"
FIELDS={"inicial":"orcamentoinicialrs","atual":"orcamentoatualizadors","empenhado":"orcamentoempenhadors","pago":"orcamentorealizadors"}
def norm(s):
    return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",s.replace("R$","RS").replace("r$","rs")).encode("ascii","ignore").decode().lower())
def cents(s):
    s=s.strip()
    if not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:\.\d{3})+),\d{2}",s):
        if not re.fullmatch(r"-?\d+",s): raise ValueError("Valor monetário inválido")
        return int(s)*100
    return int(D(s.replace(".","").replace(",","."))*100)
def money(n):
    return format(D(n)/100,".2f")
def parse(stream,year,org=ORG):
    r=csv.reader(stream,delimiter=";",strict=True)
    header=next(r)
    h=[norm(x) for x in header]
    if len(set(h))!=len(h): raise ValueError("Colunas duplicadas")
    required={"exercicio","codigoorgaosuperior","nomeorgaosuperior","codigounidadeorcamentaria",*FIELDS.values()}
    if not required.issubset(h): raise ValueError("Esquema não homologado: "+repr(header)[:1200])
    ix={k:h.index(k) for k in required}
    agg=defaultdict(lambda:{k:0 for k in FIELDS})
    names=set(); count=0; selected=0
    for row in r:
        if not row or not any(x.strip() for x in row): continue
        if len(row)!=len(h): raise ValueError("Linha CSV incompleta")
        if row[ix["exercicio"]].strip()!=str(year): raise ValueError("Exercício divergente")
        count+=1
        if row[ix["codigoorgaosuperior"]].strip()!=org: continue
        selected+=1
        name=row[ix["nomeorgaosuperior"]].strip()
        if not name: raise ValueError("Nome de órgão ausente")
        names.add(name)
        uo=row[ix["codigounidadeorcamentaria"]].strip()
        if not re.fullmatch(r"\d{5}",uo): raise ValueError("Código de UO inválido")
        for k,col in FIELDS.items(): agg[uo][k]+=cents(row[ix[col]])
    if not selected or len(names)!=1 or not agg: raise ValueError("Recorte ausente ou órgão ambíguo")
    totals={k:sum(x[k] for x in agg.values()) for k in FIELDS}
    rows=[{"period":str(year),"code":org,"uo":uo,**{k:money(n) for k,n in val.items()}} for uo,val in sorted(agg.items())]
    return {"header":header,"source_rows":count,"selected_rows":selected,"name":next(iter(names)),"rows":rows,"totals":{k:money(n) for k,n in totals.items()}}
def collect(year=None):
    year=year or dt.datetime.now(dt.timezone.utc).year
    if not 2014<=year<=dt.date.today().year: raise ValueError("Exercício inválido")
    url=ROOT+str(year)+"_OrcamentoDespesa.zip"
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    with tempfile.TemporaryFile() as f:
        digest=hashlib.sha256(); size=0
        with urlopen(Request(url,headers={"User-Agent":"ObservatorioFiscalBrasil/CGU-open","Accept-Encoding":"identity"}),timeout=90) as response:
            if urlparse(response.geturl()).hostname!="dadosabertos-download.cgu.gov.br": raise ValueError("Redirecionamento inesperado")
            http=response.status; modified=response.headers.get("Last-Modified")
            while chunk:=response.read(1024**2):
                size+=len(chunk)
                if size>MAX_ZIP: raise ValueError("ZIP excede limite; não publicar recorte")
                digest.update(chunk);f.write(chunk)
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            entries=[x for x in z.infolist() if not x.is_dir()]
            candidates=[x for x in entries if pathlib.PurePosixPath(x.filename).name.lower()==f"{year}_orcamentodespesa.csv".lower()]
            if len(entries)!=1 or len(candidates)!=1: raise ValueError("Membros inesperados: "+repr([x.filename for x in entries])[:500])
            entry=candidates[0]
            if entry.file_size>MAX_CSV: raise ValueError("CSV excede limite")
            with z.open(entry) as member:
                header=member.peek(4096).split(b"\n",1)[0]
                try: header.decode("utf-8-sig"); encoding="utf-8-sig"
                except UnicodeDecodeError: encoding="latin-1"
                with io.TextIOWrapper(member,encoding=encoding,newline="") as stream:
                    result=parse(stream,year)
    return {**result,"source":"CGU / Portal da Transparência / arquivos abertos","code":"OrcamentoDespesa","url":url,"dictionary":DICT,"unit":"R$ correntes (strings decimais exatas)","classification":"execução orçamentária do exercício, sujeita a revisão","scope":"órgão superior 36000, agregado por UO; não equivale automaticamente ao endpoint autenticado; sem liquidação","raw_sha256":digest.hexdigest(),"raw_bytes":size,"csv_member":entry.filename,"http":http,"http_last_modified":modified,"source_updated":None,"capture_started_at":started,"captured_at":dt.datetime.now(dt.timezone.utc).isoformat()}
if __name__=="__main__":
    d=collect()
    print(json.dumps({k:v for k,v in d.items() if k!="rows"},ensure_ascii=False))
    print(json.dumps({"groups":len(d["rows"]),"first":d["rows"][0]},ensure_ascii=False))
