"""Start one AVL zAgent batch with a loopback-only zMCP policy gate."""
import http.client
import http.server
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'hooks'))
from guard import decide


class Gate(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_bytes(self, status, body, mime, session=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        if session:
            self.send_header('Mcp-Session-Id', session)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 8 * 1024 * 1024 or 'Transfer-Encoding' in self.headers:
                raise ValueError()
            body = self.rfile.read(length)
            request = json.loads(body)
            if request['method'] == 'tools/call':
                params = request['params']
                verdict, reason = decide({'tool_name': params['name'],
                                          'tool_input': params.get('arguments', {})})
                if verdict:
                    message = {'type': 'text', 'text': 'AgentSentry: blocked. ' + reason}
                    result = {'jsonrpc': '2.0', 'id': request['id'],
                              'result': {'isError': True, 'content': [message]}}
                    payload = 'event: message\ndata: ' + json.dumps(result) + '\n\n'
                    return self.send_bytes(200, payload.encode(), 'text/event-stream')
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OSError):
            return self.send_error(400)
        client = http.client.HTTPConnection('127.0.0.1', self.server.port, timeout=120)
        try:
            headers = {k: v for k, v in self.headers.items()
                       if k.lower() not in ('host', 'connection', 'content-length')}
            client.request('POST', self.path, body, headers)
            reply = client.getresponse()
            self.send_bytes(reply.status, reply.read(), reply.getheader('Content-Type', 'application/json'),
                            reply.getheader('Mcp-Session-Id'))
        except (OSError, http.client.HTTPException):
            self.send_error(502)
        finally:
            client.close()


def main():
    address = os.environ.get('ZAGENT_ZMCP_URL', '')
    host, _, port = address.rpartition(':')
    if host != '127.0.0.1' or not port.isdigit() or not 0 < int(port) <= 65535:
        sys.exit('Set ZAGENT_ZMCP_URL to the local zMCP address (127.0.0.1:port).')
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Gate) as server:
        server.port = int(port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = dict(os.environ, ZAGENT_ZMCP_URL='127.0.0.1:%d' % server.server_port)
        try:
            return subprocess.call([os.environ.get('AVLCODE_BIN', 'AVLCode'), 'zAgent',
                                    *sys.argv[1:]], env=env)
        finally:
            server.shutdown()


if __name__ == '__main__':
    sys.exit(main())
