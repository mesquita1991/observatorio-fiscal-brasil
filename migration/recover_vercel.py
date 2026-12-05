#!/usr/bin/env python3
"""Read-only Vercel source acquisition. Never publishes, deploys, or deletes."""
import argparse, base64, binascii, datetime, getpass, hashlib, json, os, re, sys
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

INVENTORY = Path(__file__).with_name("deployments-inventory.json")
LIMIT = 128 * 1024 * 1024
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def safe_path(path):
    parts = path.split("/")
    if not parts or any(not re.fullmatch(r"[A-Za-z0-9_.-]+", p) or p in (".","..") for p in parts):
        raise ValueError("unsafe path")
    return Path(*parts)

def decode_payload(obj):
    if not isinstance(obj, dict) or obj.get("truncated") or obj.get("error"):
        raise ValueError("invalid or truncated payload")
    if "result" in obj:
        obj = obj["result"]
    if not isinstance(obj, dict) or obj.get("truncated") or not isinstance(obj.get("data"), str):
        raise ValueError("missing base64 data")
    return base64.b64decode(obj["data"], validate=True)

def verify_source(raw, uid):
    if not re.fullmatch(r"[0-9a-f]{40}",uid):
        raise ValueError("UID is not a source SHA-1")
    if hashlib.sha1(raw).hexdigest() != uid:
        raise ValueError("SHA-1 mismatch")
    return hashlib.sha256(raw).hexdigest()

def get_file(token, team, deployment, uid):
    if not re.fullmatch(r"dpl_[A-Za-z0-9]+", deployment):
        raise ValueError("unexpected deployment ID")
    endpoint = "https://api.vercel.com/v8/deployments/" + quote(deployment,safe="") + "/files/" + quote(uid,safe="") + "?" + urlencode({"teamId":team})
    req = Request(endpoint, headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
    with build_opener(NoRedirect()).open(req,timeout=90) as response:
        payload = response.read(LIMIT+1)
        if len(payload)>LIMIT: raise ValueError("response size exceeds limit")
        if response.status != 200: raise ValueError("HTTP not 200")
    return decode_payload(json.loads(payload))

def recover(inv, destination, token, fetch=get_file):
    # Store private locally; source may contain confidential values. Never git-add blindly.
    destination.mkdir(parents=True,exist_ok=False)
    audit={"started_at":utc(),"project":inv["project"],"attempts":[],"source_complete":False,"compiled_complete":False}
    cache={}
    try:
        for dep in inv["deployments"]:
            for item in dep["files"]:
                uid,path=item["uid"],item["path"]
                entry={"deployment":dep["id"],"path":path,"uid":uid,"attempted_at":utc(),"status":"error"}
                audit["attempts"].append(entry)
                try:
                    target=destination/safe_path(dep["id"])/safe_path(path)
                    kind="source" if path.startswith("src/") else "compiled"
                    if (kind,uid) not in cache:
                        raw=fetch(token,inv["team_id"],dep["id"],uid)
                        sha=verify_source(raw,uid) if kind=="source" else hashlib.sha256(raw).hexdigest()
                        cache[(kind,uid)]=(raw,sha)
                    raw,sha=cache[(kind,uid)]
                    target.parent.mkdir(parents=True,exist_ok=True)
                    with target.open("xb") as f:f.write(raw)
                    if hashlib.sha256(target.read_bytes()).hexdigest()!=sha:raise ValueError("readback mismatch")
                    entry.update(status="verified" if kind=="source" else "recovered_unverified_provider_digest",sha256=sha,bytes=len(raw),kind=kind)
                except Exception as e:
                    # Only type/status, never response content or token.
                    entry.update(error=type(e).__name__,http=getattr(e,"code",None))
        sources=[x for x in audit["attempts"] if x["path"].startswith("src/")]
        compiled=[x for x in audit["attempts"] if not x["path"].startswith("src/")]
        audit["source_complete"]=bool(sources) and all(x["status"]=="verified" for x in sources)
        audit["compiled_retrieved"]=bool(compiled) and all(x["status"]=="recovered_unverified_provider_digest" for x in compiled)
        # Compiled identifiers are opaque; independent validation still required.
    finally:
        audit["finished_at"]=utc()
        (destination/"recovery-manifest.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    return audit

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",required=True,type=Path,help="New private local directory, outside Git repositories")
    args=ap.parse_args()
    token=os.environ.get("VERCEL_TOKEN") or getpass.getpass("Vercel token (not echoed): ")
    if not token: raise SystemExit("No token")
    inv=json.loads(INVENTORY.read_text(encoding="utf-8"))
    result=recover(inv,args.output.resolve(),token)
    print(json.dumps({k:v for k,v in result.items() if k!="attempts"},ensure_ascii=False))
    print("Manifest:",args.output/"recovery-manifest.json")
    return 0 if result["source_complete"] else 2

if __name__=="__main__":
    sys.exit(main())
