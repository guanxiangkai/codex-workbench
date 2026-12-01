"""Exercise the documented custom-provider credential helper with public test values."""
import asyncio
from contextlib import AsyncExitStack
import json
from pathlib import Path
import sys
import tempfile
import threading

from native_protocol_probe import LocalModel, ProbeRpc


def configure_fixture(home, *, retry_at_sampling_layer=False):
    selection = home / 'fixture-selection'
    selection.write_text('A')
    helper = home / 'select_fixture.py'
    helper.write_text(
        'from pathlib import Path\n'
        'import sys\n'
        'samples = {"A": "integration-fixture-one", "B": "integration-fixture-two"}\n'
        'print(samples[Path(sys.argv[1]).read_text()])\n'
    )
    provider = ''
    if retry_at_sampling_layer:
        provider = ('[model_providers.probe]\nrequest_max_retries = 0\n'
                    'stream_max_retries = 2\nsupports_websockets = false\n')
    (home / 'config.toml').write_text(
        provider + '[model_providers.probe.auth]\n'
        f'command = {json.dumps(sys.executable)}\n'
        f'args = {json.dumps([str(helper), str(selection)])}\n'
        'refresh_interval_ms = 1\n'
    )
    return selection


async def check(cli):
    async with AsyncExitStack() as stack:
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        state = home / 'state'
        state.mkdir()
        selection = configure_fixture(home)
        received = threading.Event()
        release = threading.Event()
        identities = []

        def record(identity):
            identities.append(identity)
            if len(identities) == 1:
                received.set()
                if not release.wait(timeout=12):
                    raise TimeoutError('The first sample was never released')

        endpoint = LocalModel('fixture', on_request=record)
        stack.callback(endpoint.close)
        client = ProbeRpc()
        stack.push_async_callback(client.close)
        await client.start(cli, home, state, endpoint)
        thread = (await client.call('thread/start', {
            'cwd': str(home), 'approvalPolicy': 'never',
        }))['thread']['id']
        first = asyncio.create_task(client.turn(thread))
        try:
            assert await asyncio.to_thread(received.wait, 10), 'No test request received'
            assert identities == ['A'], 'Unexpected initial test credential'
            selection.write_text('B')
        finally:
            release.set()
            first_status = await first
        assert first_status == 'completed' and identities == ['A']
        second_status = await client.turn(thread)
        assert second_status == 'completed' and identities == ['A', 'B'], identities
        print('fixed_custom_provider=true already_received=A next_turn=B same_chat=true')


if __name__ == '__main__':
    asyncio.run(check(Path(sys.argv[1]).resolve()))
