"""Offline tests only; no server or network sockets are started."""
import io
import json
import unittest
from unittest.mock import Mock, patch
import server

TOKEN = 'synthetic-diagnostic-token-1234567890'
ENV = {'PORT':'10000','DIAG_PROBE_TOKEN':TOKEN,'DIAG_EXPECTED_HOST':'diag.example.test',
       'DIAG_EXPECTED_ORIGIN':'https://front.example.test'}

class DiagnosticTests(unittest.TestCase):
    def test_configuration_requires_exact_values_without_echoing_secrets(self):
        self.assertEqual(server.settings(ENV)[0],10000)
        for changes in ({'PORT':''},{'PORT':'80'},{'DIAG_PROBE_TOKEN':''},{'DIAG_EXPECTED_HOST':'*'},
                        {'DIAG_EXPECTED_ORIGIN':'http://front.example.test'},
                        {'DIAG_EXPECTED_ORIGIN':'https://user:secret@front.example.test'},
                        {'DIAG_EXPECTED_ORIGIN':'https://front.example.test/path'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError) as error:
                server.settings({**ENV,**changes})
            self.assertNotIn(TOKEN,str(error.exception)); self.assertNotIn('secret',str(error.exception))

    def test_bounded_classifications_do_not_reveal_values(self):
        values={'Host':'spoof.invalid','Origin':'https://spoof.invalid','X-Forwarded-Host':'spoof.invalid',
                'X-Forwarded-Proto':'http','X-Forwarded-For':'203.0.113.42, 198.51.100.8',
                'Forwarded':'for=203.0.113.42'}
        result=server.classify('192.0.2.17',values,'diag.example.test','https://front.example.test',b'x'*32)
        self.assertEqual(result['host'],'spoof_marker');self.assertEqual(result['origin'],'spoof_marker')
        self.assertEqual(result['forwarded_host'],'spoof_marker');self.assertEqual(result['forwarded_proto'],'http')
        self.assertEqual(result['forwarded_for'],'spoof_marker_present');self.assertEqual(result['forwarded'],'spoof_marker_present')
        encoded=json.dumps(result)
        for value in ('192.0.2.17','198.51.100.8','203.0.113.42','spoof.invalid'): self.assertNotIn(value,encoded)
        self.assertEqual(len(result['peer_digest']),16)
        self.assertNotEqual(result['peer_digest'],server.classify('192.0.2.17',values,'x','y',b'y'*32)['peer_digest'])

    def test_only_token_authorized_observations_are_logged_and_capped(self):
        events=[]
        observer=server.Observer(TOKEN,'diag.example.test','https://front.example.test',emit=lambda value,**kw:events.append(value))
        observer.observe('127.0.0.1',{'X-Diag-Probe':'control'})
        observer.observe('127.0.0.1',{'X-Diag-Probe':'arbitrary','X-Diag-Token':TOKEN})
        self.assertEqual(events,[])
        for _ in range(server.MAX_OBSERVATIONS+4):
            observer.observe('127.0.0.1',{'X-Diag-Probe':'control','X-Diag-Token':TOKEN,'Host':'diag.example.test'})
        self.assertEqual(len(events),server.MAX_OBSERVATIONS)
        self.assertTrue(all(TOKEN not in event and '127.0.0.1' not in event for event in events))
        self.assertEqual(json.loads(events[0])['host'],'expected')

    def test_fixed_response_and_no_cache_without_request_echo(self):
        handler=object.__new__(server.DiagnosticHandler); handler.wfile=io.BytesIO(); calls=[]
        handler.send_response_only=lambda value:calls.append(('status',value))
        handler.send_header=lambda key,value:calls.append((key,value))
        handler.end_headers=lambda:None
        handler.respond()
        self.assertEqual(handler.wfile.getvalue(),server.BODY)
        self.assertIn(('Cache-Control','no-store, private'),calls)
        self.assertIn(('Content-Length',str(len(server.BODY))),calls)
        self.assertNotIn(TOKEN,handler.wfile.getvalue().decode())
        handler.wfile=io.BytesIO();handler.respond(include_body=False)
        self.assertEqual(handler.wfile.getvalue(),b'')

    def test_handler_returns_fixed_body_without_reflecting_request(self):
        handler=object.__new__(server.DiagnosticHandler)
        handler.server=Mock();handler.client_address=('192.0.2.4',1234)
        handler.headers={'X-Diag-Token':TOKEN,'Host':'untrusted.example.test'}
        handler.wfile=io.BytesIO();handler.send_response_only=lambda value:None
        handler.send_header=lambda key,value:None;handler.end_headers=lambda:None
        handler.do_GET()
        self.assertEqual(handler.wfile.getvalue(),server.BODY)
        handler.server.observer.observe.assert_called_once()
        self.assertNotIn(b'untrusted.example.test',handler.wfile.getvalue())
        self.assertNotIn(TOKEN.encode(),handler.wfile.getvalue())

    def test_import_and_configuration_never_start_server(self):
        with patch.object(server,'DiagnosticServer',side_effect=AssertionError('server started')):
            with self.assertRaises(ValueError): server.settings({})

if __name__ == '__main__': unittest.main()
