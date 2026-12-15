"""Data quality gate: validate a delivery, publish only passing snapshots."""
import argparse,csv,hashlib,json,os,tempfile
from collections import Counter
from datetime import datetime,timezone,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path

ROOT=Path(__file__).parent
REQUIRED={"event_id","event_time","account_id","amount_usd"}

def audit(path, as_of, max_age_hours=24):
    if as_of.tzinfo is None: raise ValueError("as_of must be timezone-aware")
    problems=[]; counts=Counter(); latest=None
    with open(path,newline="") as f:
        reader=csv.DictReader(f)
        missing=REQUIRED-set(reader.fieldnames or [])
        if missing: return {"passed":False,"rows":0,"errors":[f"missing fields: {sorted(missing)}"],"latest_event":None}
        for line,r in enumerate(reader,2):
            counts["rows"]+=1
            if not (r["event_id"] or "").strip() or not (r["account_id"] or "").strip(): problems.append(f"line {line}: blank key")
            counts["event:"+(r["event_id"] or "")]+=1
            try:
                ts=datetime.fromisoformat(r["event_time"].replace("Z","+00:00"))
                if ts.tzinfo is None: raise ValueError("timezone required")
                if ts>as_of: problems.append(f"line {line}: future timestamp")
                else: latest=max(latest,ts) if latest else ts
            except (ValueError,AttributeError,TypeError): problems.append(f"line {line}: invalid timestamp")
            try:
                amt=Decimal(r["amount_usd"])
                if not amt.is_finite() or amt<0 or amt!=amt.quantize(Decimal(".01")): raise ValueError()
            except (ValueError,InvalidOperation,TypeError): problems.append(f"line {line}: invalid amount")
    for key,count in sorted(counts.items()):
        if key.startswith("event:") and count>1: problems.append(f"duplicate event_id: {key[6:]}")
    if not counts["rows"]: problems.append("empty delivery")
    if latest is None or as_of-latest>timedelta(hours=max_age_hours): problems.append("freshness SLA failed")
    return {"passed":not problems,"rows":counts["rows"],"errors":problems,"latest_event":latest.isoformat() if latest else None}

def atomic_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(data)
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

def run_gate(path,output,as_of):
    path=Path(path); output=Path(output)
    # Snapshot first so validation and publication use identical bytes.
    raw=path.read_bytes(); fingerprint=hashlib.sha256(raw).hexdigest()
    with tempfile.TemporaryDirectory() as d:
        snapshot=Path(d)/"input.csv";snapshot.write_bytes(raw)
        report=audit(snapshot,as_of)
    report.update(source_hash=fingerprint,as_of=as_of.isoformat())
    report_id=hashlib.sha256((fingerprint+as_of.isoformat()).encode()).hexdigest()[:20]
    atomic_write(output/"audits"/(report_id+".json"),json.dumps(report,indent=2).encode())
    if report["passed"]:
        target=f"snapshots/{fingerprint}.csv"
        atomic_write(output/target,raw)
        atomic_write(output/"latest.json",json.dumps({"snapshot":target,"audit":f"audits/{report_id}.json"},indent=2).encode())
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=ROOT/"good.csv")
    p.add_argument("--output",type=Path,default=ROOT/"published")
    p.add_argument("--as-of",default="2026-12-15T12:00:00+00:00")
    a=p.parse_args()
    r=run_gate(a.input,a.output,datetime.fromisoformat(a.as_of))
    print(json.dumps(r,indent=2));raise SystemExit(0 if r["passed"] else 1)
