"""Descriptive standardized rates, as proportions in [0,1]."""
import csv, argparse, json

def compare(rows):
    groups = {}
    for r in rows:
        arm,seg = r['campaign'].strip(),r['segment'].strip()
        n,y = int(r['assigned']),int(r['converted'])
        g = groups.setdefault(arm,{})
        if not arm or not seg or seg in g or n<=0 or not 0<=y<=n:
            raise ValueError('Bad or duplicate cell')
        g[seg] = n,y
    if len(groups)!=2:
        raise ValueError('Expected two campaigns')
    a,b = groups.values()
    if a.keys()!=b.keys():
        raise ValueError('Incompatible segment coverage')
    pool = {s:a[s][0]+b[s][0] for s in a}
    out = {}
    for arm,cells in groups.items():
        rates = {s:y/n for s,(n,y) in cells.items()}
        out[arm] = dict(raw=sum(y for n,y in cells.values())/sum(n for n,y in cells.values()),
                        equal=sum(rates.values())/len(rates),
                        pooled=sum(pool[s]*rates[s] for s in pool)/sum(pool.values()),
                        rates=rates, assignments={s:v[0] for s,v in cells.items()})
    return out

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file')
    with open(p.parse_args().file,encoding='utf-8-sig',newline='') as f:
        print(json.dumps(compare(csv.DictReader(f)),indent=2))
