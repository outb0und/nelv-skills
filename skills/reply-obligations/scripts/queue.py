"""Make a local review queue from manually labeled requests."""
from collections import defaultdict
import csv, json, argparse

def queue(rows):
    requests=defaultdict(dict)
    holds=set()
    incomplete=set()
    for row in rows:
        w,t,r,event = (row[k].strip() for k in ('workspace','thread','request','event'))
        n=int(row['order'])
        if not all((w,t,r)) or event not in 'buyer_question seller_answer automated note stop incomplete'.split():
            raise ValueError('Missing identity or unknown event')
        if requests[w,t,r].setdefault(n,event)!=event:
            raise ValueError('Conflicting order')
        if event=='stop':
            holds.add((w,t))
        if event=='incomplete':
            incomplete.add((w,t))
    for (w,t,r),changes in sorted(requests.items()):
        state='inspect'
        for n,event in sorted(changes.items()):
            if event=='buyer_question':
                state='answer_due'
            elif event=='seller_answer' and state=='answer_due':
                state='answered'
        if (w,t) in incomplete:
            state='incomplete'
        if (w,t) in holds:
            state='hold'
        yield dict(workspace=w,thread=t,request=r,state=state)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file')
    with open(p.parse_args().file,encoding='utf-8-sig',newline='') as f:
        print(json.dumps(list(queue(csv.DictReader(f))),indent=2))
