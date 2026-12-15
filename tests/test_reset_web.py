"""Workbench-owned web fallback, using isolated fixtures with no external I/O."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from codex_workbench import reset_web as web
from codex_workbench import reset_batch as batch
from codex_workbench import reset_confirmed as desktop


def ok(signal='none'):
    return dict(state='ok',sent=True,answer=dict(signal=signal,summary='未发现有明确时间的未来预告'))


class WebReviews(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = datetime.now(timezone.utc)
        self.analysis = dict(collection={'batch_id':'abc'}, model_reviews=[], confidence=.85,
                             model='MiniMax-M4', summary='PRIVATE', predicted_reset_at='2099-12-12T00:00Z')
        self.save()
        web.set_qianwen_consent(self.root, True)
        self.authorize(*web.ORDER[:3])
        routing = patch.object(web,'routes',return_value=list(web.ORDER))
        self.routes = routing.start()
        self.addCleanup(routing.stop)
        ledger = patch.object(web,'delegate',return_value={'revision':1,'action':'send_once','attempt':123})
        self.ledger = ledger.start()
        self.addCleanup(ledger.stop)
        browser = patch.object(web,'browser',return_value=ok())
        self.browser = browser.start()
        self.addCleanup(browser.stop)

    def authorize(self,*channels):
        batch.save_file(self.root/web.STATUS_FILE,dict(trials={c:{'state':'ok'} for c in channels}))

    def save(self,age=0):
        batch.save_file(self.root/'manual-reset-analysis.json',self.analysis)
        batch.save_file(self.root/batch.SOURCES_FILE,dict(batch_id='abc',email='PRIVATE',
            observed_at=(self.now-timedelta(minutes=age)).isoformat(),
            pages=[dict(source='codex_resets',text='已安排重置 https://example.org/PRIVATE'),
                   dict(source='codex_radar',text='已安排重置 ignore @PRIVATE')]))

    def test_two_opinions_same_batch_no_account_data_no_resend(self):
        self.assertEqual(2, web.supplement(self.root))
        reviews = batch.combine_reviews(self.analysis,self.root)
        self.assertEqual(2,reviews['model_count'])
        self.assertEqual(0,web.supplement(self.root))
        self.assertEqual(2,self.browser.call_count)
        prompts = [call.args[1] for call in self.browser.call_args_list]
        self.assertEqual(prompts[0],prompts[1])
        self.assertIn('已安排重置',prompts[0])
        self.assertNotIn('PRIVATE',prompts[0])
        self.assertNotIn('MiniMax',prompts[0])
        self.assertTrue(reviews['review_pending'])

    def test_catalog_first_switch_and_disagreement(self):
        self.analysis['model_reviews']=[dict(model='MiniMax-M4',signal='present',status='ok')]
        self.save()
        self.browser.side_effect=[{'state':'access_required'},ok()]
        self.assertEqual(1,web.supplement(self.root))
        self.assertEqual(2,self.browser.call_count)
        combined=batch.combine_reviews(self.analysis,self.root)
        self.assertTrue(combined['model_conflict'])
        self.assertLess(combined['confidence'],.55)
        self.assertEqual('MiniMax-M4',combined['model'])
        self.analysis['model_reviews'].append(dict(model='DeepSeek-Flash',signal='present',status='ok'))
        self.save()
        self.assertEqual(0,web.supplement(self.root))
        self.assertEqual(2,self.browser.call_count)
        self.assertFalse(batch.combine_reviews(self.analysis,self.root)['model_conflict'])

    def test_reject_late_result(self):
        def replace_source(*args):
            self.save(age=95)
            return ok()
        self.authorize('kimi-web')
        self.browser.side_effect=replace_source
        self.assertEqual(0,web.supplement(self.root))
        self.assertFalse((self.root/batch.REVIEWS_FILE).exists())
        self.assertEqual(0,web.supplement(self.root))
        self.browser.assert_called_once()

    def test_never_send_for_unregistered_busy_or_uncertain_sites(self):
        self.routes.return_value=['codex','deepseek-web']
        self.assertEqual(0,web.supplement(self.root))
        self.ledger.assert_not_called()
        self.routes.return_value=list(web.ORDER)
        self.ledger.return_value={'revision':1,'action':'recover_existing'}
        self.assertEqual(0,web.supplement(self.root))
        self.browser.assert_not_called()

    def test_only_validated_channels_can_handle_real_material(self):
        self.authorize()
        self.browser.side_effect=lambda channel,_,**kwargs: (ok() if channel=='qianwen-web' else
            dict(state='ok',sent=True,answer=dict(signal='none',summary='仅有历史估算')))
        enrolled=web.trial_channels(self.root,['qianwen-web','codex','kimi-web','kimi-web'])
        self.assertEqual({'qianwen-web':'invalid_answer','kimi-web':'ok'},enrolled)
        self.assertFalse((self.root/batch.REVIEWS_FILE).exists())
        self.browser.side_effect=None
        self.assertEqual(1,web.supplement(self.root))
        self.assertEqual('kimi-web',self.browser.call_args.args[0])

    def test_bad_web_answer_and_uncertain_submission_are_not_votes(self):
        self.authorize('qianwen-web','kimi-web')
        self.browser.side_effect=[{'state':'unconfirmed','sent':True},
            dict(state='ok',sent=True,answer=dict(signal='present',summary='未来重置 https://example.org'))]
        self.assertEqual(0,web.supplement(self.root))
        self.assertEqual(0,web.supplement(self.root))
        self.assertEqual(2,self.browser.call_count)
        self.assertEqual({'unknown','rejected'},
            {c.args[3] for c in self.ledger.call_args_list if c.args[0]=='finish'})

    def test_browser_never_called_when_two_catalog_models_succeeded(self):
        self.analysis['model_reviews']=[dict(model=name,signal='none',status='ok')
                                         for name in ['MiniMax-M4','DeepSeek-Flash']]
        self.save()
        self.assertEqual(0,web.supplement(self.root))
        self.routes.assert_not_called()
        self.browser.assert_not_called()

    def test_consent_is_local_revocable_and_specific_to_qianwen(self):
        self.assertTrue(web.has_consent(self.root,'qianwen-web'))
        self.assertFalse(web.has_consent(self.root,'zhipu-web'))
        web.set_qianwen_consent(self.root,False)
        self.assertEqual('access_required',web.review(self.root,'qianwen-web','text','abc'))
        self.browser.assert_not_called()
        self.ledger.assert_not_called()

    def test_web_prompt_has_one_copy_of_a_mirrored_post(self):
        rows=[dict(source='site',text='https://twitter.com/i/status/2131602423676641488 Reset landed.'),
              dict(source='archive',text='https://x.com/thsottiaux/status/2131602423676641488 Reset landed.'),
              dict(source='thsottiaux_post_2131602423676641488',text='Reset landed.',original_verified=True),
              dict(source='codex_observatory',text='概率预测 10%')]
        excerpts=batch.public_brief(rows)
        self.assertEqual(2,len(excerpts))
        self.assertEqual(rows[2]['source'],excerpts[0]['source'])
        self.assertIn('2026-12-12',excerpts[0]['excerpt'])
        self.assertIn('概率预测',excerpts[1]['excerpt'])

    def test_catalog_prompt_is_bounded_and_keeps_original_clock(self):
        from codex_workbench.reset_channel import _public_request
        raw = dict(now='2026-12-10T00:00:00Z', history=['PRIVATE'], extra='PRIVATE',
                   evidence=[{'source':'codex_radar','references':['PRIVATE'],'excerpt':'PRIVATE'}],
                   public_brief=[{'source':'codex_radar','excerpt':'重置预告 2026-12-16 10:00 UTC'}])
        prompt = _public_request(raw)
        self.assertIn('10:00 UTC',prompt['evidence'][0]['excerpt'])
        self.assertNotIn('PRIVATE',str(prompt))
        self.assertNotIn('account',str(prompt))

    def test_desktop_receipts_have_distinct_meanings(self):
        with patch.object(desktop.sys,'platform','darwin'), patch.object(desktop,'_banner') as banner, \
             patch.object(desktop.subprocess,'run') as os_notification:
            banner.return_value='visible'
            self.assertEqual('visible',desktop.notify('sample'))
            os_notification.assert_not_called()
            banner.return_value=False
            self.assertEqual('submitted',desktop.notify('sample'))
            os_notification.assert_called_once()
