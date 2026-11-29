#!/usr/bin/env python3
"""Build a read-only analytical catalog from immutable schema-1 snapshots."""
import argparse, hashlib, json, pathlib, re, sqlite3, tempfile, os
from datetime import datetime, timezone
ROOT=pathlib.Path(__file__).resolve().parents[1]
KEYS=('source','code','unit','classification','scope','rows')
def canonical(o):
    return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def check_path(data,relative,indicator):
    if not re.fullmatch(r'snapshots/'+re.escape(indicator)+r'/[0-9a-f]{64}\.json',relative):
        raise ValueError('invalid snapshot path: '+relative)
    p=data/relative
    if not p.is_file() or p.is_symlink(): raise ValueError('missing or unsafe snapshot: '+relative)
    return p
def build(data,out):
    m=json.loads((data/'manifest.json').read_text(encoding='utf-8'))
    out.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(suffix='.sqlite',dir=out.parent); os.close(fd)
    db=sqlite3.connect(tmp)
    report={'attempted_at':m.get('attempted_at'),'indicators':{},'errors':[],'snapshots':0,'rows':0,'latest_rows':0}
    try:
        db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE snapshot(indicator TEXT, sha256 TEXT, collected_at TEXT, source TEXT, code TEXT, unit TEXT, classification TEXT, scope TEXT, url TEXT, original_json TEXT NOT NULL, PRIMARY KEY(indicator,sha256));
        CREATE TABLE observation(indicator TEXT, sha256 TEXT, ordinal INTEGER, period TEXT, country TEXT, org_code TEXT, value_text TEXT, original_json TEXT NOT NULL, PRIMARY KEY(indicator,sha256,ordinal), FOREIGN KEY(indicator,sha256) REFERENCES snapshot(indicator,sha256));
        CREATE TABLE availability(indicator TEXT PRIMARY KEY,status TEXT,last_success TEXT,latest_sha TEXT,attempted_at TEXT,error TEXT, FOREIGN KEY(indicator,latest_sha) REFERENCES snapshot(indicator,sha256));
        CREATE INDEX obs_dimensions ON observation(indicator,period,country,org_code);
        CREATE VIEW latest_available AS SELECT o.*,s.unit,s.classification,s.scope,s.source,s.collected_at,a.status,a.attempted_at,a.last_success FROM observation o JOIN snapshot s USING(indicator,sha256) JOIN availability a ON a.indicator=o.indicator AND a.latest_sha=o.sha256;
        """)
        for indicator,entry in sorted(m['indicators'].items()):
            if not re.fullmatch('[a-z][a-z0-9_]*',indicator): raise ValueError('invalid indicator')
            history=entry.get('history',[])
            latest=entry.get('latest')
            if latest and latest not in history: raise ValueError('latest outside history')
            if len(history)!=len(set(history)): raise ValueError('duplicate history')
            if entry['status']=='ok' and not latest: raise ValueError('successful entry without snapshot')
            if entry['status'] not in ('ok','error','blocked'): raise ValueError('unknown status')
            latest_n=0
            for rel in history:
                p=check_path(data,rel,indicator)
                s=json.loads(p.read_text(encoding='utf-8'))
                h=hashlib.sha256(canonical({k:s[k] for k in KEYS})).hexdigest()
                if s['indicator']!=indicator or s['sha256']!=h or p.stem!=h: raise ValueError('hash mismatch: '+rel)
                rows=s['rows']
                if not isinstance(rows,list) or not rows or any(not isinstance(r,dict) for r in rows): raise ValueError('invalid rows')
                if rel==latest:
                    if entry.get('sha256')!=h or entry.get('count')!=len(rows): raise ValueError('manifest mismatch: '+rel)
                    latest_n=len(rows)
                db.execute('INSERT INTO snapshot VALUES(?,?,?,?,?,?,?,?,?,?)',(indicator,h,s.get('collected_at'),s['source'],s['code'],s['unit'],s['classification'],s['scope'],s.get('url'),canonical(s).decode()))
                for i,r in enumerate(rows):
                    v=r.get('value')
                    db.execute('INSERT INTO observation VALUES(?,?,?,?,?,?,?,?)',(indicator,h,i,str(r['period']) if r.get('period') is not None else None,r.get('country'),str(r.get('code',r.get('codigoOrgao'))) if r.get('code',r.get('codigoOrgao')) is not None else None,canonical(v).decode() if v is not None else None,canonical(r).decode()))
                report['snapshots']+=1;report['rows']+=len(rows)
            db.execute('INSERT INTO availability VALUES(?,?,?,?,?,?)',(indicator,entry['status'],entry.get('last_success'),entry.get('sha256') if latest else None,m.get('attempted_at'),entry.get('error')))
            report['latest_rows']+=latest_n
            report['indicators'][indicator]={'status':entry['status'],'versions':len(history),'latest_rows':latest_n,'last_success':entry.get('last_success')}
        # Never silently discard an orphan snapshot.
        indexed={p for e in m['indicators'].values() for p in e.get('history',[])}
        actual={p.relative_to(data).as_posix() for p in (data/'snapshots').glob('*/*.json')}
        if indexed!=actual: raise ValueError('snapshot inventory differs from manifest')
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or db.execute('PRAGMA foreign_key_check').fetchall(): raise ValueError('database integrity failure')
        if db.execute('SELECT count(*) FROM observation').fetchone()[0]!=report['rows']: raise ValueError('row reconciliation failure')
        db.commit();db.close()
        os.replace(tmp,out)
        report['sqlite_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
        return report
    finally:
        db.close()
        if os.path.exists(tmp): os.unlink(tmp)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=pathlib.Path,default=ROOT/'public/data')
    p.add_argument('--out',type=pathlib.Path,default=ROOT/'public/data/catalog.sqlite')
    p.add_argument('--report',type=pathlib.Path,default=ROOT/'public/data/audit.json')
    a=p.parse_args()
    r=build(a.data,a.out)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    t=a.report.with_suffix('.tmp');t.write_bytes(canonical(r)+b'\n');t.replace(a.report)
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
