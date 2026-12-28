"""Offline behavior checks for outbound. Run python3 -B tests/test_outbound.py."""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]/'skills/outbound'
sys.path.insert(0,str(ROOT/'scripts'))
import channels
import memory
import rakazo


class Outbound(unittest.TestCase):
    def setUp(self):
        path=tempfile.TemporaryDirectory()
        self.addCleanup(path.cleanup)
        env=patch.dict(os.environ, NELV_WORKSPACE_ID='demo',NELV_OFFER_ID='demo',
                       NELV_OUTBOUND_DB=path.name+'/db.sqlite', RAKAZO_API_KEY='test-only',
                       RAKAZO_BOT_ID='bot',RAKAZO_ORIGIN='https://example.org')
        env.start()
        self.addCleanup(env.stop)
        self.db=memory.connect()
        self.addCleanup(self.db.close)

    def call(self,op,**kw):
        return memory.run(self.db,dict(op=op,**kw))

    def race(self,data):
        def work(_):
            p=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/memory.py')],check=True,
                             text=True,capture_output=True,input=json.dumps(data))
            return json.loads(p.stdout)
        with ThreadPoolExecutor(max_workers=8) as pool:
            result=list(pool.map(work,range(8)))
        self.assertEqual(sum(r['acquired'] for r in result),1)
        return next(r['id'] for r in result if r['acquired'])

    def test_paid_work(self):
        job=dict(op='lookup',subject='a',action='research',version='v1')
        jid=self.race(job)
        self.call('finish',id=jid,status='unknown',receipt={'job':'q'})
        self.assertFalse(self.call(**job)['acquired'])
        self.call('finish',id=jid,status='done',receipt={'job':'q','credits':3})
        with patch.dict(os.environ,NELV_OFFER_ID='other'):
            prior=self.call(**job)
            self.assertEqual(prior['receipt']['credits'],3)
            self.assertFalse(prior['acquired'])

    def test_one_campaign_and_reply(self):
        pid=self.race(dict(op='plan',account='firm'))
        self.call('bind',account='firm',id=pid,campaign='both')
        ev=dict(op='event',account='firm',id='r1',kind='reply',channel='linkedin')
        self.call(**ev)
        self.assertTrue(self.call(**ev)['replay'])
        self.assertEqual(self.call('history',account='firm')['hold'],'reply')
        self.call('close',account='firm',id=pid,review_ref='ended')
        self.assertFalse(self.call('plan',account='firm')['acquired'])
        self.call('event',account='firm',id='u',kind='opt_out')
        with patch.dict(os.environ,NELV_OFFER_ID='other'):
            self.assertFalse(self.call('plan',account='firm')['acquired'])
            with self.assertRaises(ValueError):
                self.call('event',account='firm',id='x',kind='release',review_ref='no')

    def test_source_overlap_and_outcomes(self):
        row=lambda k:dict(account=k,fit='yes',evidence='fixture')
        self.call('source',source='A',batch='1',rows=[row('a'),row('a')],credits=1)
        b=dict(op='source',source='B',batch='2',rows=[row('b'),row('a')],credits=4)
        counts=self.call(**b)
        self.assertEqual((counts['new_qualified'],counts['overlap_pct'],counts['credits_per_new']),(1,50,4))
        self.assertTrue(self.call(**b)['replay'])
        self.assertIsNone(self.call('source',source='C',batch='3',rows=[row('a')],credits=3)['credits_per_new'])
        self.assertEqual(len(self.call('history',account='a')['evidence']),4)
        self.assertFalse(self.call('report')['two_zero_batches'])
        self.call('source',source='B',batch='4',rows=[row('b')],credits=None)
        report=self.call('report')
        self.assertTrue(report['two_zero_batches'])
        self.assertEqual([x['source'] for x in report['sources']],['A','B','C'])
        self.assertIsNone(report['sources'][1]['credits_per_new'])
        for k,kind,day in [('a','qualified_held',1),('a','sent',2),('b','sent',1),('b','booked',2),
                           ('b','qualified_held',3),('b','qualified_held',4)]:
            self.call('event',id=k+str(day),account=k,kind=kind,at=f'2026-07-0{day}T08:00:00Z')
        stats=self.call('report')['first_source']
        self.assertEqual([x['qualified_held_after_contact'] for x in stats],[0,1])

    def test_invalid_batch_rolls_back(self):
        with self.assertRaises(ValueError):
            self.call('source',batch='b',source='A',rows=[
                {'account':'a','fit':v,'evidence':'fixture'} for v in ['yes','no']])
        self.assertEqual(self.call('report')['first_source'],[])
        with patch.dict(os.environ,NELV_WORKSPACE_ID='wrong'):
            with self.assertRaises(ValueError):
                memory.connect()

    def test_native_routes(self):
        def item(n,**x):
            row=dict(id=str(n),person=str(n),account=str(n),email=f'{n}@example.org',
                     tier='valid',eligible=True,linkedin=f'https://www.linkedin.com/in/example-{n}')
            row.update(x)
            return row
        req=dict(channel='multichannel',available=['linkedin','email','multichannel'],rows=[
            item(1),item(2,tier='no_email'),item(3,linkedin=''),item(4,account='1'),
            item(5,tier='catch_all'),item(6,linkedin='https://linkedin.com/in/EXAMPLE-2/?x=1'),
            item(7,eligible=False),item(8,linkedin='https://linkedin.com.evil.example/in/a',tier='invalid')])
        self.assertEqual([x['route'] for x in channels.prepare(req)['rows']],
                         ['multichannel','linkedin','email','hold','linkedin','hold','hold','hold'])
        self.assertEqual(channels.prepare(dict(req,include_catch_all=True))['rows'][4]['route'],'multichannel')
        self.assertEqual(channels.prepare(dict(req,channel='linkedin',available=[]))['counts'],{'hold':8})

    def test_bot_evidence(self):
        item=dict(company='Example',url='https://example.org/report',quote='Operates the estate',
                  observed_on='2026-03-10',buyer_role='operations',uncertainty='scope')
        result=lambda x:{'choices':[{'finish_reason':'stop','message':{'content':json.dumps([x])}}]}
        self.assertEqual(rakazo.check_answer(result(dict(item,action='send'))),[item])
        with self.assertRaises(ValueError):
            rakazo.check_answer(result(dict(item,url='file:///bad')))

    def test_bot_contract_and_replay(self):
        from types import SimpleNamespace
        import io
        args=SimpleNamespace(execute=False,version='1')
        requests=[]
        def ask(method,path,body,headers):
            self.assertEqual(headers['Authorization'],'Bearer test-only')
            requests.append((method,path,json.loads(body) if body else {}))
        def answer():
            data={'data':[{'id':'bot'}]}
            if requests[-1][0]=='POST':
                data={'choices':[{'finish_reason':'stop','message':{'content':'[]'}}]}
            return SimpleNamespace(status=200,read=lambda n:json.dumps(data).encode(),getheader=lambda k:'task1')
        with patch.object(http.client,'HTTPSConnection') as conn, patch('sys.stdin',new_callable=io.StringIO) as f:
            conn.return_value.request.side_effect=ask
            conn.return_value.getresponse.side_effect=answer
            f.write('public brief for Bogotá and 東京')
            f.seek(0)
            self.assertTrue(rakazo.research(args)['preview'])
            self.assertEqual(len(requests),0)
            args.execute=True
            f.seek(0)
            self.assertEqual(rakazo.research(args)['receipt']['task_id'],'task1')
            f.seek(0)
            self.assertFalse(rakazo.research(args)['acquired'])
            self.assertEqual([r[1] for r in requests if r[0]=='POST'],['/api/v1/chat/completions'])
            self.assertEqual(requests[1][2]['model'],'bot')
            self.assertEqual(requests[1][2]['stream'],False)
            self.assertIn('東京',requests[1][2]['messages'][0]['content'])

    def test_bot_incomplete(self):
        from types import SimpleNamespace
        import io
        args=SimpleNamespace(execute=True,version='1')
        for error in [TimeoutError(),({'choices':[{'finish_reason':'length'}]},'task2')]:
            with patch.object(rakazo,'models',return_value=[{'id':'bot'}]),patch.object(
                rakazo,'request',side_effect=[error]) as http,patch('sys.stdin',io.StringIO('test brief '+repr(error))) as f:
                with self.assertRaises(RuntimeError):
                    rakazo.research(args)
                f.seek(0)
                self.assertEqual(rakazo.research(args)['status'],'unknown')
                self.assertEqual(http.call_count,1)
        with patch.dict(os.environ,RAKAZO_ORIGIN='http://example.org'):
            with self.assertRaises(ValueError):
                rakazo.endpoint()


if __name__=='__main__':
    unittest.main()
