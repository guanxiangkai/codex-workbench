"""Document parsing via explicitly registered internal MinerU services."""
from __future__ import annotations

import hashlib
import http.client
import io
import ipaddress
import json
import mimetypes
import os
import secrets
import ssl
import time
import zipfile
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

PROFILES = {'mineru_tasks_v1': '/v1/tasks', 'mineru_file_parse': '/file_parse'}
MAX_FILE = 32 * 1024 * 1024
MAX_RESULT = 64 * 1024 * 1024


class ParseError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def document_service(model):
    return (model.get('network_scope') == 'internal'
            and model.get('model_type') == 'multimodal'
            and model.get('api_profile') in PROFILES)


class Client:
    def __init__(self, model, tls_dir=None):
        if not document_service(model):
            raise ParseError('unsupported_model_type')
        self.url = urlsplit(model['base_url'])
        self.profile = model['api_profile']
        if (self.url.path != PROFILES[self.profile] or self.url.scheme not in ('http', 'https')
                or self.url.username or self.url.password or self.url.query or self.url.fragment
                or not ipaddress.ip_address(self.url.hostname).is_private):
            raise ParseError('invalid_endpoint')
        self.context = None
        if self.url.scheme == 'https':
            self.context = ssl.create_default_context()
            if tls_dir is not None:
                folder = Path(tls_dir)
                if not all((folder / f).is_file() for f in ('ca.crt', 'client.crt', 'client.key')):
                    raise ParseError('credential_missing')
                self.context.load_verify_locations(cafile=str(folder / 'ca.crt'))
                self.context.load_cert_chain(folder / 'client.crt', folder / 'client.key')

    def request(self, method, location, body=None, content_type=None, limit=MAX_RESULT):
        dest = urlsplit(urljoin(self.url.geturl(), location))
        if (dest.scheme, dest.netloc) != (self.url.scheme, self.url.netloc) or dest.fragment:
            raise ParseError('invalid_result_location')
        path = dest.path + (('?' + dest.query) if dest.query else '')
        if self.context:
            conn = http.client.HTTPSConnection(self.url.hostname, self.url.port, context=self.context, timeout=100)
        else:
            conn = http.client.HTTPConnection(self.url.hostname, self.url.port, timeout=100)
        try:
            conn.request(method, path, body, {'Content-Type': content_type} if content_type else {})
            reply = conn.getresponse()
            if not 200 <= reply.status < 300:
                raise ParseError('forbidden' if reply.status in (401, 403) else 'http_' + str(reply.status))
            raw = reply.read(limit + 1)
            if len(raw) > limit:
                raise ParseError('result_too_large')
            return raw
        finally:
            conn.close()

    def parse(self, name, data):
        if not data or len(data) > MAX_FILE:
            raise ParseError('invalid_file_size')
        if self.profile == 'mineru_file_parse':
            boundary = secrets.token_hex(24)
            chunks = []
            for field, value in [('return_md', 'true'), ('return_images', 'false'), ('backend', 'pipeline')]:
                chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n{value}\r\n'.encode())
            # Use a controlled basename in the multipart header, independent of the user's filename.
            suffix = safe_suffix(name)
            mime = mimetypes.types_map.get(suffix, 'application/octet-stream')
            chunks.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="document{suffix}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),
                           data, f'\r\n--{boundary}--\r\n'.encode()])
            result = json.loads(self.request('POST', self.url.path, b''.join(chunks), 'multipart/form-data; boundary=' + boundary))
            text = result['results']['document']['md_content']
        else:
            text = self.parse_task('document' + safe_suffix(name), data)
        if not isinstance(text, str) or not text.strip():
            raise ParseError('empty_markdown')
        return text

    def parse_task(self, name, data):
        manifest = {'files': [{'file_name': name, 'bytes': len(data), 'sha256sum': hashlib.sha256(data).hexdigest()}]}
        task = json.loads(self.request('POST', self.url.path, json.dumps(manifest).encode(), 'application/json'))
        item = task['files'][0]
        upload = item.get('upload')
        # The server omits the upload step when it already holds this SHA-256.
        if upload is not None:
            content_type = (upload.get('headers') or {}).get('Content-Type', 'application/octet-stream')
            self.request('PUT', upload['url'], data, content_type)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            result = json.loads(self.request('GET', self.url.path + '/' + quote(task['task_id'], safe='')))
            row = next(f for f in result['files'] if f['file_id'] == item['file_id'])
            if row.get('result_url'):
                raw = self.request('GET', row['result_url'])
                with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                    docs = [i for i in archive.infolist() if i.filename.rsplit('/', 1)[-1].endswith('.md')]
                    if len(docs) != 1 or docs[0].file_size > MAX_RESULT:
                        raise ParseError('invalid_markdown_archive')
                    return archive.read(docs[0]).decode('utf-8')
            if row.get('error') or result.get('error') or row['status'] in ('failed', 'cancelled', 'canceled'):
                raise ParseError('parse_failed')
            time.sleep(1)
        raise ParseError('timeout')


def safe_suffix(name):
    ext = Path(name).suffix.lower()
    if ext not in ('.pdf', '.png', '.jpg', '.jpeg', '.webp', '.docx', '.pptx', '.xlsx'):
        raise ParseError('unsupported_file')
    return ext


def probe_pdf():
    marker = 'Document parser verification ' + secrets.token_hex(4)
    stream = f'BT /F1 16 Tf 48 720 Td ({marker}) Tj ET\n'.encode()
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               f'<< /Length {len(stream)} >>\nstream\n'.encode() + stream + b'endstream']
    data = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for n, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f'{n} 0 obj\n'.encode() + obj + b'\nendobj\n')
    start = len(data)
    data.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for pos in offsets[1:]:
        data.extend(f'{pos:010d} 00000 n \n'.encode())
    data.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(data), marker


def call(model, data_dir, *, file=None):
    from .model_observations import ModelObservations
    source = 'conversation' if file is not None else 'probe'
    if file is None:
        payload, marker = probe_pdf()
        name = 'verification.pdf'
    else:
        path = Path(file)
        if not path.is_file() or path.stat().st_size > MAX_FILE:
            raise ParseError('invalid_file_size')
        name = path.name
        safe_suffix(name)
        with path.open('rb') as stream:
            payload = stream.read(MAX_FILE + 1)
    code = None
    try:
        tls_dir = None
        if model['api_profile'] == 'mineru_file_parse' and urlsplit(model['base_url']).scheme == 'https':
            key = model['id']
            if not key or Path(key).name != key or key in ('.', '..'):
                raise ParseError('invalid_model_id')
            tls_root = os.environ.get('MINERU_CLIENT_TLS_DIR')
            tls_dir = (Path(tls_root) if tls_root else Path(data_dir) / 'client-tls') / key
        text = Client(model, tls_dir).parse(name, payload)
        if file is None and marker.lower() not in ' '.join(text.lower().split()):
            raise ParseError('verification_text_missing')
    except ParseError as exc:
        code = exc.code
    except (KeyError, TypeError, ValueError, IndexError, StopIteration, zipfile.BadZipFile):
        code = 'invalid_response'
    except TimeoutError:
        code = 'timeout'
    except ssl.SSLError:
        code = 'credential_rejected'
    except (OSError, http.client.HTTPException):
        code = 'connection_error'
    ModelObservations(data_dir).record(model, success=code is None, source=source, error_code=code)
    if code:
        raise ParseError(code)
    return text
