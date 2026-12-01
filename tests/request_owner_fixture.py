"""Bind public fixture labels to native request IDs in one disposable test runtime."""
import json
import sqlite3
import sys
from pathlib import Path


def initialize(path):
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE preferences(singleton INTEGER PRIMARY KEY, default_execution_account_id TEXT NOT NULL);
            INSERT INTO preferences VALUES(1, 'A');
            CREATE TABLE requests(
                thread TEXT NOT NULL, request TEXT NOT NULL, attempt INTEGER NOT NULL,
                owner TEXT NOT NULL, active INTEGER NOT NULL, PRIMARY KEY(thread,request));
        """)


def select(path, owner):
    if owner not in ('A', 'B'):
        raise ValueError('unknown fixture owner')
    with sqlite3.connect(path) as db:
        db.execute('UPDATE preferences SET default_execution_account_id=? WHERE singleton=1', (owner,))


def observe(path, event):
    thread, request, attempt = (event[key] for key in ('thread_id', 'request_id', 'attempt_number'))
    with sqlite3.connect(path) as db:
        if event['hook_event_name'] == 'PreModelRequest':
            db.execute("""
                INSERT INTO requests(thread,request,attempt,owner,active)
                SELECT ?,?,?,default_execution_account_id,1 FROM preferences WHERE singleton=1
                ON CONFLICT(thread,request) DO UPDATE SET attempt=excluded.attempt,active=1
                WHERE excluded.attempt >= requests.attempt
                """, (thread, request, attempt))
        elif event['hook_event_name'] == 'PostModelRequest':
            key = (thread, request, attempt)
            if event['status'] == 'failed':
                db.execute('UPDATE requests SET active=0 WHERE thread=? AND request=? AND attempt=?', key)
            elif event['status'] in ('completed', 'cancelled'):
                db.execute('DELETE FROM requests WHERE thread=? AND request=? AND attempt=?', key)


def fixture_value(path):
    with sqlite3.connect(path) as db:
        active = db.execute('SELECT owner FROM requests WHERE active=1 LIMIT 2').fetchall()
    # The official external command receives no request ID. Never guess between callers.
    if len(active) != 1:
        return 'fixture-unbound'
    return {'A': 'integration-fixture-one', 'B': 'integration-fixture-two'}[active[0][0]]


if __name__ == '__main__':
    mode, path = sys.argv[1], Path(sys.argv[2])
    if mode == 'observe':
        observe(path, json.load(sys.stdin))
    elif mode == 'fixture-value':
        print(fixture_value(path))
    else:
        raise SystemExit('Unknown fixture operation')
