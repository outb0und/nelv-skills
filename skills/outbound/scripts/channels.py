"""Plan one route per buying unit. Offline preflight only. No imports or sends."""
import json
import re
import sys
import urllib.parse
from collections import Counter


def profile(value):
    try:
        u=urllib.parse.urlsplit(value.strip())
        if (u.scheme!='https' or not re.fullmatch(r'(?:(?:www|[a-z]{2})\.)?linkedin\.com',u.netloc.lower())
                or not re.fullmatch(r'/in/[\w%-]+/?',u.path)):
            return None
        name=urllib.parse.unquote(u.path.split('/')[2], errors='strict').casefold()
        if not re.fullmatch(r'[\w-]+',name):
            return None
        return 'https://www.linkedin.com/in/'+urllib.parse.quote(name)
    except (ValueError,AttributeError):
        return None


def prepare(doc):
    channel=doc['channel']
    if channel not in ('email','linkedin','multichannel'):
        raise ValueError('choose email, linkedin or multichannel')
    available=set(doc['available'])
    if available-{'email','linkedin','multichannel'}:
        raise ValueError('unrecognized channel')
    out=[]
    claimed=set()
    ids=set()
    for row in doc['rows']:
        ident=row['id'].strip()
        if not ident or ident in ids:
            raise ValueError('provide distinct row IDs')
        ids.add(ident)
        account=row['account'].strip()
        person=row['person'].strip()
        url=profile(row.get('linkedin',''))
        email=row.get('email','').strip().casefold()
        tier=row.get('tier','unchecked')
        usable=bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) and
                    (tier=='valid' or (tier=='catch_all' and doc.get('include_catch_all') is True)))
        keys={('account',account),('person',person)}
        if url:
            keys.add(('profile',url))
        if usable:
            keys.add(('email',email))
        route=None
        if not account or not person or row.get('eligible') is not True:
            reason='check_fit_and_suppression'
        elif keys & claimed:
            reason='already_routed'
        elif channel=='email':
            route='email' if usable else None
            reason='email_unavailable'
        elif channel=='linkedin':
            route='linkedin' if url else None
            reason='profile_unavailable'
        else:
            route='multichannel' if url and usable else 'linkedin' if url else 'email' if usable else None
            reason='missing_usable_channel'
        if route and route not in available:
            route,reason=None,'requested_channel_unavailable'
        if route:
            claimed.update(keys)
        out.append(dict(id=ident,account=account,person=person,route=route or 'hold',
                        reason=None if route else reason,profile=url if route in ('linkedin','multichannel') else None,
                        email_tier=tier))
    return dict(preview_only=True,counts=dict(Counter(item['route'] for item in out)),rows=out)


if __name__=='__main__':
    try:
        print(json.dumps(prepare(json.load(sys.stdin)),indent=2))
    except (ValueError,TypeError,KeyError,AttributeError):
        sys.exit('Check the channel, capabilities and row fields. No changes were made.')
