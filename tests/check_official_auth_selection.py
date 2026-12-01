"""Change the official API-key login between completed turns of a synthetic chat."""
import asyncio
from pathlib import Path
import sys
import tempfile

from native_protocol_probe import LocalModel, ProbeRpc


async def check(cli, output):
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        state = home / 'state'
        state.mkdir()
        endpoint = LocalModel('fixture')
        client = ProbeRpc()
        try:
            await client.start(cli, home, state, endpoint, provider='openai', api_key='integration-fixture-one')
            async def new_thread():
                result = await client.call('thread/start', {'cwd': str(home), 'approvalPolicy': 'never'})
                return result['thread']['id']

            async def observed_identity(thread):
                previous = endpoint.calls
                assert await client.turn(thread) == 'completed'
                assert endpoint.calls > previous
                assert endpoint.sample_identity in ('A', 'B'), 'Missing known synthetic identity'
                return endpoint.sample_identity

            original = await new_thread()
            assert await observed_identity(original) == 'A', 'Initial credential positive control failed'
            await client.call('account/login/start', {'type': 'apiKey', 'apiKey': 'integration-fixture-two'})
            next_identity = await observed_identity(original)
            assert await observed_identity(await new_thread()) == 'B', 'New-login positive control failed'
            print(f'fixed_endpoint=true fixed_provider=true initial=A same_chat={next_identity} new_chat=B')
            with output.open('a') as stream:
                print(f'same_chat={next_identity}', file=stream)
        finally:
            await client.close()
            endpoint.close()


if __name__ == '__main__':
    asyncio.run(check(Path(sys.argv[1]).resolve(), Path(sys.argv[2])))
