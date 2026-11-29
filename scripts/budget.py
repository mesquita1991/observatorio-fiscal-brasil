"""SIOP annual CSV: exact cent aggregation, official SHA-256, bounded progressive backfill."""
import csv, datetime as dt, decimal, gzip, hashlib, io, json, pathlib, re, tempfile
from urllib.request import Request, urlopen

BASE="https://www1.siop.planejamento.gov.br/downloads/rdf/"
DATA=pathlib.Path(__file__).resolve().parents[1]/"public/data"
FIELDS={"inicial":"valor_dotacao_inicial","atual":"valor_lei_mais_creditos","empenhado":"valor_empenhado","liquidado":"valor_liquidado","pago":"valor_pago"}
MAX_BYTES=150*1024*1024
def canonical(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def atomic(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp");tmp.write_bytes(canonical(obj)+b"\n");tmp.replace(path)
def download(url,maxbytes):
    with urlopen(Request(url,headers={"User-Agent":"ObservatorioFiscalBrasil/3.1"}),timeout=90) as r:
        with tempfile.TemporaryFile() as f:
            h=hashlib.sha256();size=0
            while True:
                chunk=r.read(1024*1024)
                if not chunk:break
                size+=len(chunk)
                if size>maxbytes:raise ValueError("Limite de download excedido")
                h.update(chunk);f.write(chunk)
            f.seek(0);return f.read(),h.hexdigest()
def cents(x):
    d=decimal.Decimal(x)
    if not d.is_finite() or d*100!=(d*100).to_integral_value():raise ValueError("Valor monetário inválido")
    return int(d*100)
def aggregate(stream,year):
    r=csv.DictReader(stream)
    required={"exercicio","esfera_codigo","orgao_codigo","orgao_descricao",*FIELDS.values()}
    if not required.issubset(r.fieldnames or []):raise ValueError("Colunas oficiais ausentes")
    groups={};n=0;totals={k:0 for k in FIELDS}
    for x in r:
        if x["exercicio"]!=str(year):raise ValueError("Exercício divergente")
        if x["esfera_codigo"] not in ("10","20"):raise ValueError("Esfera inesperada; não publicar total")
        code=x["orgao_codigo"]
        if not re.fullmatch(r"\d{5}",code):raise ValueError("Código inválido")
        v=groups.setdefault(code,{"name":x["orgao_descricao"],**{k:0 for k in FIELDS}})
        if v["name"]!=x["orgao_descricao"]:raise ValueError("Descrição divergente no mesmo exercício")
        for k,col in FIELDS.items():
            amt=cents(x[col]);v[k]+=amt;totals[k]+=amt
        n+=1
    if not n or not groups:raise ValueError("Arquivo vazio")
    rows=[{"period":str(year),"code":c,"name":v["name"],**{k:v[k]/100 for k in FIELDS}} for c,v in sorted(groups.items())]
    # Verify aggregation in integer cents, not floating point.
    if any(sum(v[k] for v in groups.values())!=totals[k] for k in FIELDS):raise ValueError("Total não reconciliado")
    return rows,n,{k:v/100 for k,v in totals.items()}
def read_year(year):
    name=f"loa{year}.csv.gz";url=BASE+name
    checksum,_=download(BASE+f"loa{year}.sha256",32768)
    expected=None
    for line in checksum.decode("ascii").splitlines():
        parts=line.split()
        if len(parts)==2 and parts[1].lstrip("*")==name and re.fullmatch(r"[a-fA-F0-9]{64}",parts[0]):expected=parts[0].lower()
    if not expected:raise ValueError("SHA-256 oficial ausente")
    raw,actual=download(url,MAX_BYTES)
    if expected!=actual:raise ValueError("SHA-256 oficial divergente")
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z,io.TextIOWrapper(z,encoding="utf-8-sig",newline="") as stream:
        rows,n,totals=aggregate(stream,year)
    return {"source":"SIOP / arquivo anual oficial","code":"LOA CSV "+str(year),"url":url,"name":"Orçamento federal por órgão — "+str(year),"unit":"R$","classification":"valores do exercício; reais correntes","scope":"Orçamentos Fiscal e da Seguridade Social; todos os órgãos presentes no arquivo; não inclui orçamento de investimento das estatais","rows":rows,"raw_sha256":actual,"raw_rows":n,"totals":totals,"dictionary":"https://orcamento.dados.gov.br/siopdoc/doku.php/acesso_publico:dados_abertos_loa"}
def run(years=None):
    now=dt.datetime.now(dt.timezone.utc);year=now.year
    path=DATA/"budget-index.json";prev=json.loads(path.read_text()) if path.exists() else {"years":{}}
    index=prev["years"]
    if years is None:
        missing=[y for y in range(year-1,1999,-1) if not index.get(str(y),{}).get("latest")]
        years=[year]+missing[:1]
    for y in years:
        old=index.get(str(y),{})
        try:
            d=read_year(y);h=hashlib.sha256(canonical(d)).hexdigest();rel=f"budget/{y}/{h}.json"
            p=DATA/rel
            if p.exists():
                old_doc=json.loads(p.read_text());payload={k:v for k,v in old_doc.items() if k not in ("sha256","collected_at")}
                if hashlib.sha256(canonical(payload)).hexdigest()!=h:raise ValueError("Versão armazenada corrompida")
            else:atomic(p,{**d,"sha256":h,"collected_at":now.isoformat()})
            index[str(y)]={"status":"ok","latest":rel,"sha256":h,"count":len(d["rows"]),"raw_rows":d["raw_rows"],"history":list(dict.fromkeys([rel]+old.get("history",[]))),"last_success":now.isoformat()}
        except Exception as e:index[str(y)]={**old,"status":"error","error":type(e).__name__+": "+str(e)[:140]}
    result={"schema":1,"attempted_at":now.isoformat(),"years":index}
    atomic(path,result);print("SIOP arquivo anual:",{str(y):index[str(y)]["status"] for y in years},flush=True)
    return all(index[str(y)]["status"]=="ok" for y in years)
if __name__=="__main__":
    import sys
    years=[int(x) for x in sys.argv[1:]] or None
    if years and any(y<2000 or y>dt.date.today().year for y in years):raise SystemExit("Exercício fora da cobertura")
    raise SystemExit(0 if run(years) else 2)
