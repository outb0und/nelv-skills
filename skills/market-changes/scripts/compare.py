"""Reconcile local, pre-scoped CSV snapshots. No external actions."""
import argparse, csv, json, sys
from collections import Counter

def read(path):
    out = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            key = tuple((row[x] or '').strip() for x in ('workspace','offer','unit'))
            flags = (row['eligible'], row['blocked'])
            if not all(key) or key in out or not set(flags) <= {'1','0','?'}:
                raise ValueError(f'{path} line {i} has a missing or repeated key or bad flag')
            state = ('blocked' if flags[1]=='1' else 'unknown' if '?' in flags
                     else 'eligible' if flags[0]=='1' else 'ineligible')
            out[key] = (state, row['reason'])
    if len({k[:2] for k in out}) != 1:
        raise ValueError('Provide a nonempty snapshot of exactly one workspace and offer')
    return out

def compare(old, new):
    if next(iter(old))[:2] != next(iter(new))[:2]:
        raise ValueError('Incompatible snapshots')
    for key in sorted(old.keys() | new.keys()):
        before, prior = old.get(key, ('absent',''))
        after, now = new.get(key, ('absent',''))
        transition = after
        if after == 'eligible':
            transition = {'eligible':'carried','absent':'first_seen','blocked':'check_prior_block',
                          'unknown':'resolved','ineligible':'returned'}[before]
        if after == 'absent':
            transition = 'missing_from_new'
        yield (*key, before, after, transition, prior, now)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous')
    parser.add_argument('current')
    args = parser.parse_args()
    data = list(compare(read(args.previous), read(args.current)))
    w = csv.writer(sys.stdout)
    w.writerow('workspace offer unit before after transition prior_reason current_reason'.split())
    w.writerows(data)
    print(json.dumps(Counter(r[5] for r in data), sort_keys=True),file=sys.stderr)
