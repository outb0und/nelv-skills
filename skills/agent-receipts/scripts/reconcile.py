"""Reconcile confirmed receipts. Never retries or invokes an API."""
from collections import defaultdict
import csv, json, argparse

def audit(rows):
    actions = defaultdict(set)
    receipts = {}
    versions = defaultdict(set)
    used = set()
    for r in rows:
        w,a,v,k,c,u = (r[x].strip() for x in 'workspace action payload receipt credits used_by'.split())
        if not w or not a or not v:
            raise ValueError('Missing action scope or revision')
        versions[w,a].add(v)
        if not k:
            if c or u:
                raise ValueError('A charge or use requires a receipt')
            continue
        charge = int(c)
        record = a,v,charge
        if charge < 0 or receipts.setdefault((w,k),record) != record:
            raise ValueError('Conflicting receipt or negative cost')
        actions[w,a].add(k)
        if u:
            used.add((w,k))
    output=[]
    for (w,a),vs in sorted(versions.items()):
        keys=actions[w,a]
        flags=[]
        if len(vs)>1:
            flags.append('changed_payload')
        if not keys:
            flags.append('unresolved')
        if len(keys)>1:
            flags.append('multiple_receipts')
        if any((w,k) not in used and receipts[w,k][2]>0 for k in keys):
            flags.append('no_recorded_use')
        output.append(dict(workspace=w,action=a,credits=sum(receipts[w,k][2] for k in keys),flags=flags))
    return output

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file')
    with open(p.parse_args().file,encoding='utf-8-sig',newline='') as f:
        print(json.dumps(audit(csv.DictReader(f)),indent=2))
