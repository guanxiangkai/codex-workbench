"""Change the official API-key login between completed turns of a synthetic chat."""
import asyncio
from pathlib import Path
import sys
import tempfile

from native_protocol_probe import LocalModel, ProbeRpc


async def check(cli, output, *, separate_client=False):
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        state = home / 'state'
        state.mkdir()
        endpoint = LocalModel('fixture')
        client = ProbeRpc()
        updater = None
        try:
            await client.start(cli, home, state, endpoint, provider='openai', api_key='integration-fixture-one')
            async def new_thread(rpc=client):
                result = await rpc.call('thread/start', {'cwd': str(home), 'approvalPolicy': 'never'})
                return result['thread']['id']

            async def observed_identity(thread, rpc=client):
                previous = endpoint.calls
                assert await rpc.turn(thread) == 'completed'
                assert endpoint.calls > previous
                assert endpoint.sample_identity in ('A', 'B'), 'Missing known synthetic identity'
                return endpoint.sample_identity

            original = await new_thread()
            assert await observed_identity(original) == 'A', 'Initial credential positive control failed'
            login_client = client
            if separate_client:
                updater_state = home / 'updater-state'
                updater_state.mkdir()
                updater = ProbeRpc()
                await updater.start(cli, home, updater_state, endpoint, provider='openai')
                assert updater.process.pid != client.process.pid
                login_client = updater
            await login_client.call('account/login/start', {'type': 'apiKey', 'apiKey': 'integration-fixture-two'})
            assert await observed_identity(await new_thread(login_client), login_client) == 'B', 'Update failed'
            next_identity = await observed_identity(original)
            if separate_client:
                await asyncio.sleep(5)
                delayed = await observed_identity(original)
                print(f'separate_process=true updater=B original_next={next_identity} original_5s={delayed}')
                key = 'separate_process_chat'
            else:
                print(f'fixed_endpoint=true fixed_provider=true initial=A same_chat={next_identity} new_chat=B')
                key = 'same_chat'
            with output.open('a') as stream:
                print(f'{key}={next_identity}', file=stream)
        finally:
            if updater is not None:
                await updater.close()
            await client.close()
            endpoint.close()


if __name__ == '__main__':
    asyncio.run(check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]),
                      separate_client='--separate-client' in sys.argv[3:]))
