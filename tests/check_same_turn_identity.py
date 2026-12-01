"""Check retry ownership and tool continuations against a loopback-only fixture."""

import asyncio
import argparse
from contextlib import AsyncExitStack
import json
from pathlib import Path
import sys
import tempfile

from check_model_credential_helper import configure_fixture
from native_protocol_probe import LocalModel, ProbeRpc
import request_owner_fixture


TOOL = 'fixture_echo'
CALLS = {'call_one': 'fixture-result-one', 'call_two': 'fixture-result-two'}


class EchoClient(ProbeRpc):
    def __init__(self, select_default):
        self.select_default = select_default
        self.calls = []
        self.turns = set()

    async def handle_server_request(self, message):
        params = message.get('params', {})
        call_id = params.get('callId')
        if (message['method'] != 'item/tool/call' or params.get('tool') != TOOL
                or params.get('threadId') != self.thread_id or params.get('arguments') != {}
                or call_id not in CALLS or call_id in self.calls):
            return await super().handle_server_request(message)
        self.calls.append(call_id)
        self.turns.add(params['turnId'])
        self.select_default('B' if call_id == 'call_one' else 'A')
        await self._send({'id': message['id'], 'result': {
            'success': True, 'contentItems': [{'type': 'inputText', 'text': CALLS[call_id]}]}})


def send_events(handler, events):
    payload = ''.join(f'event: {e["type"]}\ndata: {json.dumps(e)}\n\n' for e in events).encode()
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/event-stream')
    handler.send_header('Content-Length', str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


async def observe(cli, failure, result_file, binding, baseline, refresh_on_retry):
    async with AsyncExitStack() as stack:
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        state = home / 'state'
        state.mkdir()
        if binding:
            request_owner_fixture.initialize(binding)
            def select_default(owner):
                request_owner_fixture.select(binding, owner)
            helper_args = [str(Path(request_owner_fixture.__file__).resolve()), 'fixture-value', str(binding)]
            (home / 'config.toml').write_text(
                '[model_providers.probe.auth]\n'
                f'command = {json.dumps(sys.executable)}\nargs = {json.dumps(helper_args)}\n'
                'refresh_interval_ms = 1\n')
        else:
            select_default = configure_fixture(home, retry_at_sampling_layer=refresh_on_retry).write_text
        records = []

        def reply(handler, identity, body):
            inputs = json.loads(body)['input']
            results = {item.get('call_id') for item in inputs
                       if item.get('type') == 'function_call_output'
                       and item.get('call_id') in CALLS
                       and CALLS[item['call_id']] in json.dumps(item.get('output'))}
            stage = 'two' if 'call_two' in results else 'one' if 'call_one' in results else 'initial'
            records.append((stage, identity))
            if failure == 'after-tool-503' and stage == 'one' and len(records) == 2:
                handler.send_error(503)
                return True
            if len(records) == 1 and failure in ('http503', 'stream'):
                # The default changes only after the server receives the first request.
                select_default('B')
                if failure == 'http503':
                    handler.send_error(503)
                else:
                    # A valid SSE response that ends before response.completed.
                    send_events(handler, [{'type': 'response.created', 'response': {'id': 'partial'}}])
                return True
            if stage == 'two' or len(records) > 5:
                return False  # The existing fixture returns a normal final text response.
            call = 'call_two' if stage == 'one' else 'call_one'
            response = {'id': 'response_' + call}
            send_events(handler, [
                {'type': 'response.created', 'response': response},
                {'type': 'response.output_item.done', 'item': {
                    'type': 'function_call', 'call_id': call, 'name': TOOL, 'arguments': '{}'}},
                {'type': 'response.completed', 'response': {**response, 'status': 'completed'}},
            ])
            return True

        endpoint = LocalModel('fixture', respond=reply)
        stack.callback(endpoint.close)
        client = EchoClient(select_default)
        stack.push_async_callback(client.close)
        await client.start(cli, home, state, endpoint)
        thread = await client.call('thread/start', {'cwd': str(home), 'approvalPolicy': 'never',
            'dynamicTools': [{'type': 'function', 'name': TOOL, 'description': 'Echo a fixed test marker',
                              'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False}}]})
        client.thread_id = thread['thread']['id']
        status = await client.turn(client.thread_id)
        if result_file:
            owners = '/'.join(identity or 'unknown' for _, identity in records)
            with result_file.open('a') as stream:
                print(f'{failure}={owners},{len(client.calls)} tools,{status}', file=stream)
        print(json.dumps({'scenario': failure, 'wire_observations': records, 'tool_calls': client.calls,
                          'turn_count': len(client.turns), 'turn_status': status}), flush=True)
        assert status == 'completed' and len(client.turns) == 1
        assert client.calls == list(CALLS) and client.rejected_tools == 0
        expected = [('initial', 'A')]
        if failure in ('http503', 'stream'):
            expected.append(('initial', 'B' if refresh_on_retry else 'A'))
        expected.append(('one', 'B'))
        if failure == 'after-tool-503':
            expected.append(('one', 'B'))
        expected.append(('two', 'A'))
        if baseline and failure == 'stream' and records == [('initial', 'A'), ('initial', 'B'), *expected[2:]]:
            print('Baseline reproduced the interrupted-stream owner change')
        else:
            assert records == expected, 'Request ownership did not match'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('cli', type=Path)
    parser.add_argument('scenario', choices=['none', 'http503', 'stream', 'after-tool-503'])
    parser.add_argument('outputs', nargs='?', type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--binding', type=Path)
    group.add_argument('--baseline', action='store_true')
    group.add_argument('--refresh-on-retry', action='store_true')
    args = parser.parse_args()
    asyncio.run(observe(args.cli.resolve(), args.scenario, args.outputs, args.binding, args.baseline,
                        args.refresh_on_retry))
