"""Exercise the official CLI with two loopback-only synthetic model providers."""
import asyncio
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile

from native_protocol_probe import LocalModel, ProbeRpc


async def check(cli):
    with ExitStack() as stack:
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        database = home / 'state'
        database.mkdir()
        providers = {}
        config = ["model_provider = 'sample_a'"]
        for name in ('sample_a', 'sample_b'):
            model = LocalModel(name)
            stack.callback(model.close)
            providers[name] = model
            config += [f'[model_providers.{name}]', f'name = "{name}"',
                       f'base_url = "{model.url}"', 'wire_api = "responses"',
                       'requires_openai_auth = false', 'supports_websockets = false']
        (home / 'config.toml').write_text('\n'.join(config) + '\n')

        client = ProbeRpc()
        try:
            await client.start(cli, home, database, providers['sample_a'],
                               provider='sample_a', use_config_default=True)
            async def new_thread():
                reply = await client.call('thread/start', {'cwd': str(home), 'approvalPolicy': 'never'})
                return reply['thread']['id']

            async def receiver(thread):
                before = {name: model.calls for name, model in providers.items()}
                status = await client.turn(thread)
                if status != 'completed':
                    raise RuntimeError(f'Synthetic turn ended with {status}')
                used = [name for name, model in providers.items() if model.calls > before[name]]
                if len(used) != 1:
                    raise RuntimeError(f'Expected one recipient, saw {used}')
                return used[0]

            original = await new_thread()
            initial = await receiver(original)
            await client.call('modelProvider/default/set', {'providerId': 'sample_b'})
            existing = await receiver(original)
            resumed = await client.call('thread/resume', {'threadId': original, 'modelProvider': 'sample_b',
                                                          'excludeTurns': True})
            assert resumed['thread']['id'] == original
            after_resume = await receiver(original)
            fresh_id = await new_thread()
            fresh = await receiver(fresh_id)
            assert initial == 'sample_a' and fresh == 'sample_b', 'Positive controls failed'
            same_model = providers['sample_b']
            assert same_model.test_revision is None
            await client.call('config/batchWrite', {'reloadUserConfig': True, 'edits': [{
                'keyPath': 'model_providers.sample_b.http_headers',
                'mergeStrategy': 'replace', 'value': {'X-Test-Revision': 'two'},
            }]})
            assert await receiver(fresh_id) == 'sample_b'
            live_header = same_model.test_revision
            assert await receiver(await new_thread()) == 'sample_b'
            assert same_model.test_revision == 'two', 'New-thread header positive control failed'
            assert not any(model.saw_auth for model in providers.values())
            result = dict(initial=initial, existing_after_default=existing,
                          existing_after_resume=after_resume, new_after_default=fresh,
                          live_header_after_reload=live_header or 'absent', new_header_after_reload='two')
            print(json.dumps(result), flush=True)
            if len(sys.argv) > 2:
                with Path(sys.argv[2]).open('a') as output:
                    for key, value in result.items():
                        print(f'{key}={value}', file=output)
        finally:
            await client.close()


if __name__ == '__main__':
    asyncio.run(check(Path(sys.argv[1]).resolve()))
