"""Read-only integrity audit of published snapshots and annual budgets."""
import json, pathlib, re, datetime, decimal, hashlib
import ingest, budget
DATA=ingest.DATA
def doc(path):
    return json.loads(path.read_text(encoding="utf-8"))
def safe(rel,pattern):
    if not isinstance(rel,str) or not re.fullmatch(pattern,rel):raise ValueError("Caminho de versão inválido")
    return DATA/rel
def audit():
    issues=[];checks=0
    m=doc(DATA/"manifest.json")
    for id,x in m["indicators"].items():
        try:
            if id not in ingest.SOURCES:raise ValueError("Indicador desconhecido")
            if x.get("status")=="ok" and not x.get("latest"):raise ValueError("Coleta válida sem arquivo")
            history=x.get("history",[])
            if len(history)!=len(set(history)):raise ValueError("Histórico duplicado")
            if x.get("latest") and x["latest"] not in history:raise ValueError("Versão atual ausente do histórico")
            for rel in history:
                p=safe(rel,r"snapshots/"+id+r"/[a-f0-9]{64}\.json");s=doc(p);h=ingest.validate(id,s)
                if s.get("indicator")!=id or s.get("sha256")!=h or p.stem!=h:raise ValueError("Hash divergente: "+rel)
                if x.get("latest")==rel and (x.get("sha256")!=h or x.get("count")!=len(s["rows"])):raise ValueError("Manifesto divergente")
                if id in ("dbgg","juros","selic") and any(datetime.date.fromisoformat(r["period"])>datetime.date.today() for r in s["rows"]):raise ValueError("Observação futura")
                checks+=1
        except Exception as e:issues.append(id+": "+str(e))
    idx=DATA/"budget-index.json"
    if idx.exists():
        for year,x in doc(idx)["years"].items():
            try:
                if not year.isdigit() or not 2000<=int(year)<=datetime.date.today().year:raise ValueError("Exercício inválido")
                history=x.get("history",[])
                if len(history)!=len(set(history)):raise ValueError("Histórico duplicado")
                if x.get("latest") and x["latest"] not in history:raise ValueError("Versão atual ausente do histórico")
                if x.get("status")=="ok" and not x.get("latest"):raise ValueError("Coleta válida sem arquivo")
                for rel in history:
                    p=safe(rel,r"budget/"+year+r"/[a-f0-9]{64}\.json");s=doc(p)
                    payload={k:v for k,v in s.items() if k not in ("sha256","collected_at")}
                    h=hashlib.sha256(budget.canonical(payload)).hexdigest()
                    if h!=p.stem or h!=s.get("sha256"):raise ValueError("Hash de orçamento divergente")
                    rows=s["rows"]
                    if not rows or any(r["period"]!=year for r in rows) or len({r["code"] for r in rows})!=len(rows):raise ValueError("Exercício ou órgão inconsistente")
                    for k in budget.FIELDS:
                        total=sum(decimal.Decimal(str(r[k])) for r in rows)
                        if total!=decimal.Decimal(str(s["totals"][k])):raise ValueError("Total não reconciliado: "+k)
                    if rel==x.get("latest") and (x.get("sha256")!=h or x.get("count")!=len(rows)):raise ValueError("Índice divergente")
                    checks+=1
            except Exception as e:issues.append(year+": "+str(e))
    result={"schema":1,"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"versions_checked":checks,"integrity_ok":not issues,"issues":issues}
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result
if __name__=="__main__":
    raise SystemExit(0 if audit()["integrity_ok"] else 1)
