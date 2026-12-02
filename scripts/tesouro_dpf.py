"""Numeric DPF pilot. Does not replace the CKAN catalogue or publish totals."""
import csv, datetime as dt, decimal, hashlib, io, json, re, unicodedata
from collections import defaultdict
from urllib.request import Request, urlopen
URL="https://www.tesourotransparente.gov.br/ckan/dataset/0998f610-bc25-4ce3-b32c-a873447500c2/resource/b6280ed3-ef7e-4569-954a-bded97c2c8a1/download/estoquedpf.csv"
DICTIONARY="https://www.tesourotransparente.gov.br/ckan/dataset/0998f610-bc25-4ce3-b32c-a873447500c2/resource/f91de38e-dff5-4a18-b13d-871583c7655e/download/metadados---estoque-da-dpf.pdf"
MAX=200*1024*1024
decimal.getcontext().prec=50
D=decimal.Decimal
def norm(s):
    return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower())
ALIASES=[
    {"titulo","titulocontrato","nomedotitulo","titulooucontrato","nomedotitulocontrato","nometitulo"},
    {"vencimento","datavencimento","vencimentodotitulocontrato","vencimentotitulocontrato","datadevencimento"},
    {"valordoestoque","valorestoque","estoque","valorfinanceiro","valor"},
    {"quantidadedoestoque","quantidadeestoque","quantidade","qtdestoque"},
    {"mesdoestoque","mesestoque","dataestoque","datadoestoque","mesreferencia","datadereferencia","datareferencia","mesdereferencia","mes","data"},
    {"classedacarteira","classecarteira","carteira","tipocarteira"},
    {"tipodedivida","tipodivida","divida"},
]
MONTHS={m:i for i,m in enumerate("jan fev mar abr mai jun jul ago set out nov dez".split(),1)}
def period(s):
    s=s.strip().lower()
    for fmt in ("%d/%m/%Y","%m/%Y","%Y-%m-%d","%Y-%m"):
        try:
            d=dt.datetime.strptime(s,fmt).date()
            break
        except ValueError: pass
    else:
        m=re.fullmatch(r"([a-z]{3})/(\d{4})",s)
        if not m or m[1] not in MONTHS: raise ValueError("Competência inválida")
        d=dt.date(int(m[2]),MONTHS[m[1]],1)
    if not dt.date(2006,1,1)<=d.replace(day=1)<=dt.date.today().replace(day=1):
        raise ValueError("Competência fora da cobertura")
    return d.strftime("%Y-%m")
def value(s):
    s=s.strip()
    # Source is in nominal BRL; no automatic scale conversion.
    if re.fullmatch(r"[+-]?\d+,\d+",s): s=s.replace(",",".")
    elif re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+,\d+",s): s=s.replace(".","").replace(",",".")
    elif not re.fullmatch(r"[+-]?\d+(?:\.\d+)?",s): raise ValueError("Formato monetário inválido")
    n=D(s)
    if not n.is_finite(): raise ValueError("Valor inválido")
    return n
def parse(raw):
    try: text=raw.decode("utf-8-sig")
    except UnicodeDecodeError: text=raw.decode("cp1252")
    reader=csv.reader(io.StringIO(text,newline=""),dialect=csv.Sniffer().sniff(text[:8192],delimiters=";,\t"))
    header=next(reader)
    normalized=[norm(x) for x in header]
    if len(header)!=7 or any(k not in allowed for k,allowed in zip(normalized,ALIASES)):
        raise ValueError("Cabeçalho não homologado: "+repr(header)[:500])
    counts=defaultdict(int); sums=defaultdict(lambda:D(0)); n=0
    for line in reader:
        if not any(x.strip() for x in line): continue
        if len(line)!=7: raise ValueError("Linha com número de colunas divergente")
        title,maturity,amount,quantity,month,portfolio,debt=line
        if not title.strip(): raise ValueError("Título ausente")
        p=norm(portfolio); d=norm(debt)
        if p not in ("mercado","bacen","bancocentral","bancocentraldobrasil") or d not in ("interna","externa","dividainterna","dividaexterna"):
            raise ValueError("Dimensão não homologada: "+repr((portfolio,debt))[:200])
        p="Mercado" if p=="mercado" else "BACEN"
        d="Interna" if d in ("interna","dividainterna") else "Externa"
        key=(period(month),p,d)
        sums[key]+=value(amount); counts[key]+=1; n+=1
    if not n or len(sums)<2: raise ValueError("Cobertura insuficiente")
    rows=[{"period":k[0],"portfolio":k[1],"debt_type":k[2],"value_brl":format(v,"f"),"source_rows":counts[k]} for k,v in sorted(sums.items())]
    if sum(x["source_rows"] for x in rows)!=n: raise ValueError("Contagem divergente")
    return {"header":header,"rows":rows,"source_rows":n}
def collect():
    start=dt.datetime.now(dt.timezone.utc).isoformat()
    with urlopen(Request(URL,headers={"User-Agent":"ObservatorioFiscalBrasil/DPF-pilot"}),timeout=90) as r:
        raw=r.read(MAX+1)
        http=r.status
        modified=r.headers.get("Last-Modified")
    if len(raw)>MAX: raise ValueError("CSV excede limite; não publicar recorte")
    result=parse(raw)
    return {**result,"source":"Tesouro Nacional / Estoque DPF","url":URL,"dictionary":DICTIONARY,"unit":"R$ correntes","classification":"observado, sujeito a revisão","scope":"agregação por mês, carteira e tipo de dívida; sem soma entre carteiras","raw_sha256":hashlib.sha256(raw).hexdigest(),"raw_bytes":len(raw),"http":http,"capture_started_at":start,"captured_at":dt.datetime.now(dt.timezone.utc).isoformat(),"http_last_modified":modified,"release_date":None,"validation":"pilot; reconciliation against independently published RMD required"}
if __name__=="__main__":
    d=collect()
    print(json.dumps({k:v for k,v in d.items() if k!="rows"},ensure_ascii=False))
    print(json.dumps({"first":d["rows"][0],"last_period":d["rows"][-1]["period"],"groups":len(d["rows"]),"last_month_rows":[x for x in d["rows"] if x["period"]==d["rows"][-1]["period"]]},ensure_ascii=False))
