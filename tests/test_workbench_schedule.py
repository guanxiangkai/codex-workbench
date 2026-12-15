"""No user accounts, real providers, notifications or browser sessions in these tests."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from codex_workbench.model_refresh import ModelRefresh
from codex_workbench.reset_confirmed import deliver
from codex_workbench.reset_reminders import reminders
from codex_workbench.service import Workbench
from codex_workbench.snapshot_store import SnapshotScheduler


class WorkbenchSchedule(unittest.TestCase):
    def test_no_page_open_and_restart_in_same_slot(self):
        with tempfile.TemporaryDirectory() as tmp, patch('codex_workbench.snapshot_store.time.time',return_value=1797304000):
            service=Mock(remote_native=False,data_dir=Path(tmp))
            service.source_versions.context.return_value='fixture'
            service.refresh_provider_usage.return_value={'refreshed':1, 'private':'do-not-save'}
            first=SnapshotScheduler(service)
            providers=set(first.schedule['provider_tasks'])
            first.start()
            path=Path(tmp)/'workbench-jobs.json'
            try:
                for _ in range(200):
                    if path.exists() and set(json.loads(path.read_text())) == providers:
                        break
                    time.sleep(.01)
                self.assertEqual(providers,{c.args[0] for c in service.refresh_provider_usage.call_args_list})
                self.assertEqual(providers,set(json.loads(path.read_text())))
                self.assertNotIn('do-not-save',path.read_text())
            finally:
                first.close()
            second=SnapshotScheduler(service)
            second.start()
            try:
                self.assertIsNone(second._due_provider(time.time()))
                with second.lock:
                    self.assertFalse(second.provider_running)
                self.assertEqual(len(providers),service.refresh_provider_usage.call_count)
            finally:
                second.close()

    def test_reader_never_requests_a_job_even_if_cache_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp, patch('codex_workbench.service.UiRelease'):
            versions=Mock()
            versions.context.return_value='fixture'
            board=Workbench(Path(tmp), Path(tmp)/'resources',native_reader=Mock(),source_versions=versions)
            board.snapshot_scheduler=SnapshotScheduler(board)
            board._models=Mock(side_effect=AssertionError('read triggered provider query'))
            try:
                for view in ('accounts','other_accounts','models'):
                    for _ in range(2):
                        board.sync(view,refresh=False)
                self.assertFalse(board.snapshot_scheduler.requested)
                self.assertFalse(board.snapshot_scheduler.provider_requested)
                board.native.accounts.assert_not_called()
                board._models.assert_not_called()
                board.sync('models',refresh=True)
                self.assertEqual({'model_catalog'},board.snapshot_scheduler.provider_requested)
            finally:
                board.close()

    def test_directory_job_never_probes_a_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            verifier=Mock(side_effect=AssertionError('paid probe'))
            refresh=ModelRefresh(Path(tmp)/'resources',Path(tmp),verifier=verifier)
            def discover(value,update):
                value['providers']['demo']={'state':'ok'}
                value['added']=2
            with patch.object(refresh,'_discover_catalog',side_effect=discover) as fetch:
                report=refresh.refresh_directory()
                self.assertEqual(('ready',2),(report['state'],report['added']))
                fetch.assert_called_once()
                verifier.assert_not_called()
            refresh.close()

    def test_failed_notification_retries_and_is_not_sent_by_a_read(self):
        now=datetime(2026,12,15,5,tzinfo=timezone.utc)
        account=dict(id='a',observed_at=now.isoformat(),usage_windows={'primary':{
             'windowDurationMins':10080, 'remainingPercent':50,'resetsAt':(now+timedelta(hours=2)).isoformat()}})
        with tempfile.TemporaryDirectory() as tmp:
            items=reminders([account],now)['items']
            path=Path(tmp)
            self.assertEqual(1,len(deliver(path,items,now)))
            with self.assertRaises(OSError):
                deliver(path,items,now,send=Mock(side_effect=OSError()))
            sent=[]
            for _ in range(2):
                deliver(path,items,now,send=sent.append)
            self.assertEqual(1,len(sent))
            self.assertIn('50%',sent[0])
            record=json.loads((path/'reset-reminders.json').read_text())
            self.assertEqual(now.isoformat(),record[items[0]['event_id']]['sent_at'])
