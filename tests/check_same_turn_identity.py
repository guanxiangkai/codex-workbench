"""Check retry ownership and tool continuations against a loopback-only fixture."""

import asyncio
from contextlib import AsyncExitStack
import json
from pathlib import Path
import sys
import tempfile

from check_model_credential_helper import configure_fixture
from native_protocol_probe import LocalModel, ProbeRpc


TOOL = 'fixture_echo'
CALLS = {'call_one': 'fixture-result-one', 'call_two': 'fixture-result-two'}


class EchoClient(ProbeRpc):
    def __init__(self, selection):
        self.selection = selection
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
        self.selection.write_text('B' if call_id == 'call_one' else 'A')
        await self._send({'id': message['id'], 'result': {
            'success': True, 'contentItems': [{'type': 'inputText', 'text': CALLS[call_id]}]}})


def send_events(handler, events):
    payload = ''.join(f'event: {e["type"]}\ndata: {json.dumps(e)}\n\n' for e in events).encode()
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/event-stream')
    handler.send_header('Content-Length', str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


async def observe(cli, failure, result_file=None):
    async with AsyncExitStack() as stack:
        home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        state = home / 'state'
        state.mkdir()
        selection = configure_fixture(home)
        records = []

        def reply(handler, identity, body):
            inputs = json.loads(body)['input']
            results = {item.get('call_id') for item in inputs
                       if item.get('type') == 'function_call_output'
                       and item.get('call_id') in CALLS
                       and CALLS[item['call_id']] in json.dumps(item.get('output'))}
            stage = 'two' if 'call_two' in results else 'one' if 'call_one' in results else 'initial'
            records.append((stage, identity))
            if len(records) == 1 and failure != 'none':
                # The default changes only after the server receives the first request.
                selection.write_text('B')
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
        client = EchoClient(selection)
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
        expected = [('initial', 'A')] * (1 if failure == 'none' else 2)
        assert records == expected + [('one', 'B'), ('two', 'A')], 'Request ownership did not match'


if __name__ == '__main__':
    mode = sys.argv[2]
    if mode not in ('none', 'http503', 'stream'):
        raise SystemExit('Expected none, http503 or stream')
    result_file = Path(sys.argv[3]) if len(sys.argv) == 4 else None
    asyncio.run(observe(Path(sys.argv[1]).resolve(), mode, result_file))
