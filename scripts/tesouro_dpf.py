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
    if re.fullmatch(r"[+-]?,\d+",s): s=s.replace(",","0.",1)
    elif re.fullmatch(r"[+-]?\d+,\d+",s): s=s.replace(",",".")
    elif re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+,\d+",s): s=s.replace(".","").replace(",",".")
    elif re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?[eE][+-]?\d{1,3}",s): s=s.replace(",",".")
    elif not re.fullmatch(r"[+-]?\d+(?:\.\d+)?",s): raise ValueError("Formato monetário inválido: "+repr(s)[:100])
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
        try: sums[key]+=value(amount)
        except ValueError as e: raise ValueError(f"Linha {reader.line_num}; competência {p} {d} {key[0]}: {e}") from None
        counts[key]+=1; n+=1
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

# RMD October 2026, table 2.1, p.10, published 30/11/2026.
# Values in R$ billions rounded to 2 decimal places; tolerance half a display unit.
RMD_URL="https://www.tesourotransparente.gov.br/publicacoes/relatorio-mensal-da-divida-rmd/2026/10"
RMD={"2025-12":{"Interna":"8309.03","Externa":"326.07","DPF":"8635.09"},"2026-09":{"Interna":"9037.54","Externa":"345.41","DPF":"9382.95"},"2026-10":{"Interna":"9139.10","Externa":"361.48","DPF":"9500.57"}}
def reconcile(rows):
    results=[]
    for p,expected in RMD.items():
        groups={r["debt_type"]:D(r["value_brl"])/D(10**9) for r in rows if r["period"]==p and r["portfolio"]=="Mercado"}
        if set(groups)!={"Interna","Externa"}:
            results.append({"period":p,"status":"missing"})
            continue
        groups["DPF"]=sum(groups.values())
        errors={k:format(groups[k]-D(v),"f") for k,v in expected.items()}
        results.append({"period":p,"status":"ok" if all(abs(D(x))<=D("0.005") for x in errors.values()) else "mismatch","errors_brl_billion":errors})
    return results

def homologate(d):
    rows=d["rows"]
    first=min(r["period"] for r in rows)
    last=max(r["period"] for r in rows)
    checks=reconcile(rows)
    applicable=[x for x in checks if first<=x["period"]<=last]
    if len(applicable)<2 or any(x["status"]!="ok" for x in applicable):
        raise ValueError("RMD não reconciliado nas competências coincidentes")
    # A newer RMD may be available before the source CSV is updated.
    # Missing later months are recorded, not filled or inferred.
    return {**d,"code":"DPF-ESTOQUE-CSV","name":"Estoque da Dívida Pública Federal por carteira e tipo",
            "scope":"recorte retornado pelo CSV oficial; agregação mensal por carteira e tipo; sem soma entre carteiras",
            "coverage":{"first_period":first,"last_period":last,"advertised_first_period":"2006-01",
                        "latest_reference_period":max(RMD),"source_lag_to_reference":last<max(RMD)},
            "reference":{"url":RMD_URL,"publication_date":"2026-11-30","table":"2.1","page":10,
                         "unit":"R$ bilhões","checks":checks},
            "validation":"reconciliado apenas nas competências de referência coincidentes; não implica validação externa de todos os meses"}

if __name__=="__main__":
    d=homologate(collect())
    print(json.dumps({k:v for k,v in d.items() if k!="rows"},ensure_ascii=False))
    checks=reconcile(d["rows"])
    print(json.dumps({"rmd_url":RMD_URL,"publication_date":"2026-11-30","reconciliation":checks},ensure_ascii=False))
    print(json.dumps({"first":d["rows"][0],"last_period":d["rows"][-1]["period"],"groups":len(d["rows"]),"last_month_rows":[x for x in d["rows"] if x["period"]==d["rows"][-1]["period"]]},ensure_ascii=False))


