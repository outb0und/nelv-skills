"""Two phrases, a title filter and a leave-largest-employer-out check."""
import csv, json, argparse, re
from collections import Counter

def pattern(s):
    if not s.strip():
        raise ValueError('Empty search term')
    return re.compile(r'(?<![a-z0-9])'+re.escape(' '.join(s.split()))+r'(?![a-z0-9])', re.I)

def scan(rows, first, second, title):
    a,b,t = map(pattern, (first,second,title))
    seen, employers = set(), set()
    counts = Counter(first=0,second=0,both=0,first_without_title=0)
    joint = Counter()
    for r in rows:
        k = r['employer'].strip(),r['posting'].strip()
        if not all(k) or k in seen:
            raise ValueError('Blank or duplicate posting key')
        seen.add(k)
        employers.add(k[0])
        body = ' '.join(r['body'].split())
        x,y = bool(a.search(body)),bool(b.search(body))
        counts['first'] += x
        counts['second'] += y
        counts['first_without_title'] += x and not t.search(' '.join(r['title'].split()))
        if x and y:
            counts['both'] += 1
            joint[k[0]] += 1
    top = max(joint.values(),default=0)
    return dict(counts, postings=len(seen), employers=len(employers), joint_employers=len(joint),
                largest_joint_count=top, joint_without_largest=counts['both']-top)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('file','first','second'):
        p.add_argument(name)
    p.add_argument('--title', required=True)
    a = p.parse_args()
    with open(a.file, encoding='utf-8-sig', newline='') as f:
        print(json.dumps(scan(csv.DictReader(f),a.first,a.second,a.title),indent=2))
