"""Outbound memory. One local SQLite file per workspace, one JSON request on stdin."""
from contextlib import closing
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import sys
import uuid


def required(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > 1024:
        raise ValueError(f"missing or invalid {key}")
    return value.strip()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)


def connect():
    os.umask(0o077)
    path = Path(required(os.environ, 'NELV_OUTBOUND_DB')).expanduser()
    if not path.is_absolute():
        raise ValueError("all agents need the same absolute database path")
    workspace = required(os.environ, 'NELV_WORKSPACE_ID')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(str(path), timeout=20, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS scope(singleton INTEGER PRIMARY KEY CHECK(singleton=1), ws TEXT);
    CREATE TABLE IF NOT EXISTS origins(offer TEXT, account TEXT, source TEXT, first_seen TEXT,
        PRIMARY KEY(offer,account));
    CREATE TABLE IF NOT EXISTS batches(offer TEXT, batch TEXT, source TEXT, recorded TEXT,
        payload TEXT, metrics TEXT, PRIMARY KEY(offer,batch));
    CREATE TABLE IF NOT EXISTS sightings(offer TEXT, account TEXT, source TEXT,
        batch TEXT, payload TEXT);
    CREATE INDEX IF NOT EXISTS by_account ON sightings(offer,account);
    CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, offer TEXT, account TEXT,
        eid TEXT, kind TEXT, occurred TEXT, recorded TEXT, payload TEXT, UNIQUE(offer,eid));
    CREATE INDEX IF NOT EXISTS event_lookup ON events(offer,account);
    CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, subject TEXT, action TEXT, version TEXT,
        created TEXT, status TEXT, receipt TEXT, UNIQUE(subject,action,version));
    CREATE TABLE IF NOT EXISTS plans(id TEXT PRIMARY KEY, offer TEXT, account TEXT,
        created TEXT, status TEXT, campaign TEXT);
    CREATE UNIQUE INDEX IF NOT EXISTS one_plan ON plans(offer,account) WHERE status!='closed';
    CREATE TABLE IF NOT EXISTS holds(account TEXT PRIMARY KEY, reason TEXT, recorded TEXT);
    """)
    db.execute('INSERT OR IGNORE INTO scope VALUES(1,?)', (workspace,))
    if db.execute('SELECT ws FROM scope').fetchone()[0] != workspace:
        db.close()
        raise ValueError('wrong workspace for this database')
    return db


def remember(db, offer, account, source):
    return db.execute('INSERT OR IGNORE INTO origins VALUES(?,?,?,?)',
                      (offer, account, source, now())).rowcount == 1


def source_batch(db, offer, r):
    batch, source = required(r, 'batch'), required(r, 'source')
    known = db.execute('SELECT * FROM batches WHERE offer=? AND batch=?', (offer,batch)).fetchone()
    if known:
        if known['payload'] != encode(r):
            raise ValueError('batch ID reused with different input')
        return dict(json.loads(known['metrics']), replay=True)
    costs = r.get('credits')
    if costs is not None and (type(costs) is not int or costs < 0):
        raise ValueError('credits must be a nonnegative integer or null')
    rows = r['rows']
    if not isinstance(rows, list):
        raise ValueError("rows must be a list")
    seen = {}
    new_fit = existing = 0
    for row in rows:
        key, fit = required(row,'account'), required(row,'fit')
        required(row, 'evidence')
        if fit not in ('yes','no','unknown'):
            raise ValueError('fit must be yes, no or unknown')
        db.execute('INSERT INTO sightings VALUES(?,?,?,?,?)',(offer,key,source,batch,encode(row)))
        if key in seen:
            if seen[key] != fit:
                raise ValueError('resolve conflicting fit decisions first')
            continue
        seen[key] = fit
        fresh = remember(db, offer, key, source)
        existing += int(not fresh)
        new_fit += int(fresh and fit == 'yes' and not held(db,key))
    n = len(seen)
    result = dict(batch=batch, source=source, rows=len(rows), unique_accounts=n,
                  prior_accounts=existing, overlap_pct=round(100*existing/n,2) if n else None,
                  new_qualified=new_fit, unknown=sum(x=='unknown' for x in seen.values()),
                  credits=costs, credits_per_new=costs/new_fit if costs is not None and new_fit else None)
    db.execute("INSERT INTO batches VALUES(?,?,?,?,?,?)",
               (offer,batch,source,now(),encode(r),encode(result)))
    return result


def held(db, account):
    row = db.execute('SELECT reason FROM holds WHERE account=?',(account,)).fetchone()
    return row[0] if row else None


def record(db, offer, r):
    account, eid, kind = (required(r,k) for k in ('account','id','kind'))
    old = db.execute('SELECT payload FROM events WHERE offer=? AND eid=?',(offer,eid)).fetchone()
    if old:
        if old[0] != encode(r):
            raise ValueError('event changed, append a new dated event ID')
        return {'replay':True}
    if kind == 'release':
        required(r,'review_ref')
        if held(db,account) == 'opt_out':
            raise ValueError('an opt-out cannot be released here')
    if kind in ('qualified_held','sent'):
        required(r,'at')
    ts=dt.datetime.fromisoformat(r.get('at',now()).replace('Z','+00:00'))
    if ts.tzinfo is None:
        raise ValueError('include UTC offset')
    remember(db,offer,account,'existing')
    db.execute("INSERT INTO events(offer,account,eid,kind,occurred,recorded,payload) VALUES(?,?,?,?,?,?,?)",
               (offer,account,eid,kind,ts.astimezone(dt.timezone.utc).isoformat(),now(),encode(r)))
    if kind in ('reply','booked','qualified_held','customer','opt_out','blocked','open_deal'):
        if held(db,account) != 'opt_out':
            db.execute("INSERT OR REPLACE INTO holds VALUES(?,?,?)",(account,kind,now()))
    elif kind == 'release':
        db.execute('DELETE FROM holds WHERE account=?',(account,))
    return {'hold': held(db,account)}


def lookup(db, r):
    key = tuple(required(r,x) for x in ('subject','action','version'))
    row = db.execute('SELECT * FROM jobs WHERE subject=? AND action=? AND version=?',key).fetchone()
    if row:
        return dict(acquired=False,id=row['id'],status=row['status'],
                    receipt=json.loads(row['receipt']) if row['receipt'] else None)
    jid = str(uuid.uuid4())
    db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,'reserved',NULL)", (jid,*key,now()))
    return dict(acquired=True,id=jid,status='reserved')


def finish(db,r):
    jid, status = required(r,'id'), required(r,'status')
    receipt = r.get('receipt')
    if status not in ('unknown','done','failed') or not isinstance(receipt,dict) or not receipt:
        raise ValueError('provide status and a nonempty receipt')
    if db.execute("""UPDATE jobs SET status=?,receipt=? WHERE id=?
                     AND status IN ('reserved','unknown')""",(status,encode(receipt),jid)).rowcount != 1:
        raise ValueError('missing or already settled job')
    return dict(id=jid,status=status)


def plan(db, offer, r):
    op, account = r['op'], required(r,'account')
    current = db.execute("""SELECT * FROM plans WHERE offer=? AND account=? AND status!='closed'""",
                         (offer,account)).fetchone()
    reason = held(db,account)
    if op=='plan':
        if reason or current:
            return dict(acquired=False,hold=reason,current=dict(current) if current else None)
        pid = str(uuid.uuid4())
        remember(db,offer,account,'existing')
        db.execute("INSERT INTO plans VALUES(?,?,?,?,'reserved',NULL)",(pid,offer,account,now()))
        return dict(acquired=True,id=pid)
    if not current or current['id']!=required(r,'id'):
        raise ValueError('wrong reservation')
    if op=='bind':
        campaign = required(r,'campaign')
        if reason or current['status']!='reserved':
            raise ValueError('held or already bound')
        db.execute("UPDATE plans SET status='bound',campaign=? WHERE id=?",(campaign,current['id']))
    if op=='close':
        required(r,'review_ref')
        db.execute("UPDATE plans SET status='closed' WHERE id=?",(current['id'],))
        record(db,offer,dict(r,id='close:'+current['id'],kind='closed'))
    return {'id':current['id'],'operation':op,'hold':reason}


def report(db,offer):
    batches = [json.loads(x[0]) for x in db.execute(
        'SELECT metrics FROM batches WHERE offer=? ORDER BY rowid',(offer,))]
    rows = db.execute("""WITH outcomes AS (
      SELECT account, max(kind='sent') AS contacted,
        min(CASE WHEN kind='sent' THEN occurred END) AS first_send,
        max(CASE WHEN kind='qualified_held' THEN occurred END) AS last_meeting
      FROM events WHERE offer=? GROUP BY account)
      SELECT source, count(*) accounts, sum(coalesce(contacted,0)) contacted,
      sum(CASE WHEN last_meeting>first_send THEN 1 ELSE 0 END) qualified_held_after_contact
      FROM origins LEFT JOIN outcomes USING(account) WHERE offer=? GROUP BY source""",(offer,offer))
    totals={}
    for b in batches:
        item=totals.setdefault(b['source'],dict(source=b['source'],new_qualified=0,
            credits=0,prior_accounts=0,account_checks=0))
        item['new_qualified']+=b['new_qualified']
        item['account_checks']+=b['unique_accounts']
        item['prior_accounts']+=b['prior_accounts']
        item['credits']=(None if item['credits'] is None or b['credits'] is None
                         else item['credits']+b['credits'])
    for item in totals.values():
        n,cost=item['new_qualified'],item['credits']
        item['credits_per_new']=cost/n if n and cost is not None else None
        checks=item['account_checks']
        item['overlap_pct']=round(100*item['prior_accounts']/checks,2) if checks else None
    ranked=sorted(totals.values(),key=lambda x:(
        x['new_qualified']==0,x['credits_per_new'] is None,x['credits_per_new'] or 0,
        -x['new_qualified'],x['source']))
    return dict(batches=batches,first_source=[dict(x) for x in rows],sources=ranked,
                two_zero_batches=len(batches)>=2 and all(b['new_qualified']==0 for b in batches[-2:]))


def history(db,offer,account):
    events = [json.loads(x[0]) for x in db.execute(
        'SELECT payload FROM events WHERE offer=? AND account=? ORDER BY seq',(offer,account))]
    sources = [dict(source=x[0], batch=x[1], evidence=json.loads(x[2])) for x in db.execute(
        'SELECT source,batch,payload FROM sightings WHERE offer=? AND account=? ORDER BY rowid',
        (offer,account))]
    plans = [dict(x) for x in db.execute("SELECT * FROM plans WHERE account=?",(account,))]
    jobs = [dict(x) for x in db.execute("SELECT * FROM jobs WHERE subject=?",(account,))]
    return dict(events=events,evidence=sources,plans=plans,lookups=jobs,hold=held(db,account))


def run(db,r):
    op = required(r,'op')
    offer = required(os.environ,'NELV_OFFER_ID')
    db.execute('BEGIN IMMEDIATE')
    try:
        if op=='source': value=source_batch(db,offer,r)
        elif op=='event': value=record(db,offer,r)
        elif op=='lookup': value=lookup(db,r)
        elif op=='finish': value=finish(db,r)
        elif op in ('plan','bind','close'): value=plan(db,offer,r)
        elif op=='report': value=report(db,offer)
        elif op=='history': value=history(db,offer,required(r,'account'))
        else: raise ValueError('unknown operation')
        db.commit()
        return value
    except BaseException:
        db.rollback()
        raise


if __name__=='__main__':
    try:
        with closing(connect()) as db:
            print(encode(run(db,json.load(sys.stdin))))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,sqlite3.Error) as e:
        sys.exit(f'No change. Check the workspace, file and input. {e}')
