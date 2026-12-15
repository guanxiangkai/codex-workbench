"""Synthetic account windows and public announcements only."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import tempfile
import unittest

from codex_workbench.reset_reminders import reminders, due_items
from codex_workbench.reset_analysis import SourceEvidence, _validated_predictions, _aggregate_predictions
from codex_workbench.reset_history import estimate_history
from scripts.check_reset_reminders import check

NOW = datetime(2026, 12, 15, 2, tzinfo=timezone.utc)


def stamp(hours):
    return (NOW + timedelta(hours=hours)).isoformat()


def account(hours=20, percent=70):
    return {'id': 'private-id', 'email': 'fixture@example.com', 'observed_at': stamp(0),
            'usage_windows': {'secondary': {'windowDurationMins': 10080,
                              'resetsAt': stamp(hours), 'remainingPercent': percent}}}


def forecast(score, hours, **fields):
    return {'confidence':score, 'signal':'present', 'confidence_kind':'evidence_score',
            'prediction_candidates':[{'category':'official_announcement'}],
            'predicted_reset_at':stamp(hours), 'observed_at':stamp(0),
            'confidence_breakdown':{'clock_verified':True}, **fields}


def alerts(analysis):
    return reminders([dict(account(60), reset_analysis=analysis)] * 2, NOW)['items']


class ReminderChecks(unittest.TestCase):
    def test_official_account_data_stays_local(self):
        result = reminders([account()], NOW)
        self.assertEqual('early',result['items'][0]['level'])
        self.assertNotIn('private-id', json.dumps(result))
        self.assertNotIn('@', json.dumps(result))
        self.assertFalse(reminders([account(25), account(-1), account(1,9),
            dict(account(), observed_at=stamp(-2)), dict(account(), usage_refresh={'state':'failed'})], NOW)['items'])

    def test_credit_expiry_and_week_are_separate(self):
        row = dict(account(), rate_limit_reset_credits={'credits':[
            {'status':'available','expires_at':stamp(1)}, {'status':'used','expires_at':stamp(2)}]})
        self.assertEqual(['credit','weekly'], [x['kind'] for x in reminders([row], NOW)['items']])

    def test_manual_score_changes_lead_and_repeat(self):
        self.assertFalse(alerts(forecast(.54,2)))
        self.assertFalse(alerts(forecast(.65,15)))
        self.assertEqual(['early'], [r['level'] for r in alerts(forecast(.55,2))])
        self.assertEqual(['early'], [r['level'] for r in alerts(forecast(.80,23))])
        self.assertEqual(['urgent'], [r['level'] for r in alerts(forecast(.90,2))])

    def test_clocks_and_history_are_not_promises(self):
        for bad in (forecast(.9,-1), forecast(.9,2,stale=True),forecast(.9,2,observed_at=stamp(-3)),
                    forecast(.9,2,confidence_breakdown={'conflict':True}),
                    forecast(.9,2,confidence_kind='model_assessment'),
                    {'historical_prediction':{'focus_date':'2026-12-15'}}):
            self.assertEqual([],alerts(bad))

    def test_conflict_suppresses_alert_even_when_one_clock_is_official(self):
        quote='Codex reset before 2026-12-15 06:00 UTC'
        source=SourceEvidence('thsottiaux_post_1','https://x.com/thsottiaux/status/1',stamp(0),text=quote)
        claims={'predictions':[{'source_id':source.source,'category':'official_announcement',
                 'quote':quote,'basis':'before','predicted_reset_at':stamp(4)}]}
        candidates=_validated_predictions(claims,[source],NOW)
        self.assertEqual(1,len(candidates))
        score=_aggregate_predictions(candidates,[source],{'a','b','c'})[2]
        self.assertGreaterEqual(score,.8)
        candidates.append(dict(candidates[0],start=stamp(16),end=stamp(16),predicted_reset_at=stamp(16)))
        _,_,score,info,_=_aggregate_predictions(candidates,[source],{'a'})
        self.assertTrue(info['conflict'])
        self.assertLess(score,.55)

    def test_mirrored_x_post_only_counted_once(self):
        sources=[]
        preds=[]
        for name, author in [('codex_x_archive','thsottiaux'),('reset_alerts_telegram','i')]:
            quote='Codex reset coming before 2026-12-15 06:00 UTC'
            sources.append(SourceEvidence(name, 'https://'+name+'.example/',stamp(0),
                           text=f'https://x.com/{author}/status/2345 {quote}'))
            preds.append({'source_id':name,'category':'third_party_prediction',
                          'quote':quote,'basis':'before','predicted_reset_at':stamp(4)})
        rows=_validated_predictions({'predictions':preds},sources,NOW)
        self.assertEqual(2,len(rows))
        self.assertEqual(1, _aggregate_predictions(rows,sources,{s.source for s in sources})[3]['independent_sources'])

    def test_quiet_hours_allow_urgent(self):
        late=NOW+timedelta(hours=14)
        items=reminders([dict(account(35),observed_at=stamp(14)),dict(account(16),id='b',observed_at=stamp(14))],late)['items']
        self.assertEqual(['urgent'],[a['level'] for a in due_items(items,{},late)])

    def test_persistent_stage_dedupe_and_new_period(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            rows=reminders([account()],NOW)['items']
            for expected in (1,0):
                self.assertEqual(expected,len(check(path,rows,NOW,True)))
            later=NOW+timedelta(hours=18)
            rows=reminders([dict(account(),observed_at=stamp(18))],later)['items']
            self.assertEqual(1,len(check(path,rows,later,True)))
            self.assertEqual(0,len(check(path,rows,later,True)))
            self.assertNotIn('private-id',(path/'reset-reminders.json').read_text())
            self.assertEqual(1,len(check(path,reminders([account(19)],NOW)['items'],NOW,True)))

    def test_past_only_backtest(self):
        events=[{'post_url':f'https://x.com/thsottiaux/status/{i+1}', 'announced_at':stamp(-24*i-1),
                 'source_id':'codex_resets','url':'https://codex-resets.com/zh-CN','quote':'Codex reset completed'}
                 for i in range(10)]
        self.assertEqual({'hits':5,'total':5},estimate_history(events,{},NOW)['backtest'])

class ProofChecks(unittest.TestCase):
    def test_verified_recovery_only_for_same_account(self):
        from codex_workbench.reset_confirmed import restored, publish, recent
        def ready(row):
            return dict(row,login_status='ready',usage_refresh={'state':'ready'})
        a = dict(ready(account(54,44)),observed_at=stamp(-.25))
        b = ready(account(167,100))
        for invalid in [dict(b,id='other'),dict(b,email='other'),dict(b,observed_at=stamp(-1)),
                        dict(b,login_status='identity_mismatch'),ready(account(54,46)),
                        dict(b,usage_refresh={'state':'failed'})]:
            self.assertEqual([],list(restored([a],[invalid],NOW)))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            calls = []
            for _ in range(2):
                publish(folder, restored([a],[b],NOW),NOW,calls.append)
            self.assertEqual(1,len(calls))
            self.assertIn('44% 升至 100%',calls[0])
            self.assertNotIn('private-id',calls[0])
            items = reminders([b],NOW,confirmed=recent(folder,NOW))['items']
            self.assertEqual([1,0],[len(check(folder,items,NOW,True)) for _ in range(2)])
            self.assertFalse(recent(folder,NOW+timedelta(hours=4)))

    def test_original_author_and_time(self):
        from codex_workbench.reset_confirmed import announcements
        def event(text,hours=-.1,author='thsottiaux'):
            key = str((int((NOW+timedelta(hours=hours)).timestamp()*1000)-1288834974657)<<22)
            page = SourceEvidence('thsottiaux_post_'+key,f'https://x.com/{author}/status/{key}',stamp(0),text=text,original_verified=True)
            return list(announcements([page],NOW))
        quote = 'Codex usage limits have now been reset.'
        self.assertEqual(1,len(event(quote)))
        self.assertEqual(1,len(event('Happy release day. Reset landed.')))
        self.assertFalse(event('Banked reset landed.'))
        for rows in (event(quote,-5),event(quote,1),event(quote,author='i'),event(quote+'?'),
                     event('If '+quote),event('Can we get a Codex reset please?')):
            self.assertFalse(rows)

    def test_catalog_fallback_quota_and_no_codex(self):
        from codex_workbench.reset_channel import CatalogPanel
        calls = []
        class Mock:
            def __init__(self,models,timeout):
                self.name=models[0]['model']
            def analyze(self,request):
                calls.append(self.name)
                if self.name=='MiniMax-M3.1-Flash':
                    raise TimeoutError()
                return {'signal':'none','summary':'暂无预告'}
        catalog = [dict(model=m,credential_id='minimax-cn-subscription',provider_id='minimax',
                        base_url='https://api.minimax.cn/v1/chat/completions',model_type='reasoning',
                        validation_status='verified') for m in ['gpt-codex','MiniMax-M3.1-Flash',
                        'DeepSeek-Flash','MiniMax-M4','MiniMax-M3']]
        panel = CatalogPanel(lambda:catalog,lambda:{},independent=True,factory=Mock)
        panel.analyze({'evidence':[]})
        self.assertEqual({'MiniMax-M3.1-Flash','DeepSeek-Flash','MiniMax-M4'},set(calls))
        self.assertEqual(2,sum(r['status']=='ok' for r in panel.reviews))
        panel.usage=lambda:{'accounts':[dict(usage_credential_id='minimax-cn-subscription',
            usage_windows=[{'resets_at':'2099-01-01T00:00:00Z','usage':{'remaining':0}}])]}
        with self.assertRaises(ValueError):
            panel.analyze({'evidence':[]})
        self.assertEqual(3,len(calls))

    def test_cross_review_conflict_and_binding(self):
        from codex_workbench.reset_batch import save_file, request_review, record_review, combine_reviews, SOURCES_FILE
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            analysis = dict(forecast(.94,2),collection={'batch_id':'one'},model_reviews=[])
            save_file(folder/'manual-reset-analysis.json',analysis)
            save_file(folder/SOURCES_FILE,dict(batch_id='one',observed_at=datetime.now(timezone.utc).isoformat(),
                      pages=[dict(source='codex_resets',text='已安排重置')]))
            for batch,channel in (('one','codex'),('two','deepseek-web')):
                with self.assertRaises(ValueError):
                    record_review(folder,batch,channel,'present','有预告')
            for _ in range(2):
                record_review(folder,'one','deepseek-web','present','有预告')
            self.assertEqual(1,request_review(folder)['need'])
            record_review(folder,'one','doubao-web','none','时间已过')
            merged=combine_reviews(analysis,folder)
            self.assertTrue(merged['model_conflict'])
            self.assertEqual(2,merged['model_count'])
            self.assertFalse(alerts(merged))
            self.assertEqual(0,combine_reviews(dict(analysis,collection={'batch_id':'two'}),folder)['model_count'])

    def test_new_credits_and_cross_account_guard(self):
        from codex_workbench.reset_confirmed import restored
        a=dict(account(100), login_status='ready', usage_refresh={'state':'ready'},
               rate_limit_reset_credits={'available_count':0}, observed_at=stamp(-.25))
        b=dict(a, observed_at=stamp(0), rate_limit_reset_credits={'available_count':1})
        notices=list(restored([a],[b],NOW))
        self.assertEqual(1,len(notices))
        self.assertIn('新增可用重置券',notices[0]['title'])
        self.assertFalse(list(restored([dict(a,email=None)],[dict(b,email=None)],NOW)))

    def test_direct_source_clock_survives_model_outage(self):
        from codex_workbench.reset_batch import combine_reviews
        page=SourceEvidence('thsottiaux_post_123','https://x.com/thsottiaux/status/123',stamp(0),
                            text='Codex usage limits will reset at 2026-12-15 06:00 UTC.',original_verified=True)
        rows=_validated_predictions({},[page],NOW)
        self.assertEqual(1,len(rows))
        self.assertTrue(rows[0]['clock_verified'])
        with tempfile.TemporaryDirectory() as tmp:
            result=dict(forecast(.9,4),collection={'batch_id':'abc'},prediction_candidates=rows)
            self.assertTrue(alerts(combine_reviews(result,Path(tmp))))
            result['prediction_candidates']=[dict(rows[0],category='third_party_prediction',authority='third_party')]
            self.assertFalse(alerts(combine_reviews(result,Path(tmp))))
            result['model_reviews']=[dict(model=x,status='ok',signal='present') for x in ['A','B']]
            self.assertTrue(alerts(combine_reviews(result,Path(tmp))))
