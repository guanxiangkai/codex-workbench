"""MinerU can reuse a previously uploaded document when creating a new task."""
import io
import json
import unittest
import zipfile
from unittest.mock import patch

from codex_workbench.document_parser import Client


class MineruUploadTests(unittest.TestCase):
    def test_new_and_cached_documents_both_return_markdown(self):
        client = Client({
            'network_scope': 'internal', 'model_type': 'multimodal',
            'api_profile': 'mineru_tasks_v1', 'base_url': 'http://127.0.0.1/v1/tasks',
        })
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as zipped:
            zipped.writestr('result.md', 'Parsed sample')
        for cached in (True, False):
            with self.subTest(cached=cached):
                entry = {'file_id': 'sample', 'status': 'pending'}
                responses = []
                if not cached:
                    entry['upload'] = {'url': '/upload/sample'}
                responses.append(json.dumps({'task_id': 'task', 'files': [entry]}).encode())
                if not cached:
                    responses.append(b'')
                result = {'file_id': 'sample', 'result_url': '/results/sample'}
                responses.extend([json.dumps({'files': [result]}).encode(), archive.getvalue()])
                with patch.object(client, 'request', side_effect=responses) as request:
                    self.assertEqual('Parsed sample', client.parse('sample.pdf', b'%PDF'))
                methods = [call.args[0] for call in request.call_args_list]
                self.assertEqual(['POST'] + ([] if cached else ['PUT']) + ['GET', 'GET'], methods)
