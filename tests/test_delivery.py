import json,threading,unittest,urllib.request,urllib.error,socket
from pathlib import Path
from thermalrelay.server import create_server
from thermalrelay.model import load
from thermalrelay.simulation import compare,make_trace
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1]
class Artifacts(unittest.TestCase):
    def test_saved_replay_reproduces(self):
        saved=json.loads((ROOT/'results/demo.json').read_text())
        actual=compare(load(ROOT/'results/thermal.json'),saved['seed'],saved['family'],saved['margin'],saved['headroom'])
        self.assertEqual(saved['trace_hash'],actual['trace_hash'])
        for policy in saved['results']:
            for key,value in saved['results'][policy].items():
                if key=='history':
                    for expected,observed in zip(value,actual['results'][policy][key]):
                        for field in expected:self.assertAlmostEqual(expected[field],observed[field],places=8)
                elif isinstance(value,(int,float)):self.assertAlmostEqual(value,actual['results'][policy][key],places=8)
                else:self.assertEqual(value,actual['results'][policy][key])
    def test_hash_ignores_subprecision_noise(self):
        trace=make_trace(3014,'overload')
        changed=replace(trace,noise=tuple(round(v,12) for v in trace.noise))
        self.assertEqual(trace.digest,changed.digest)
        changed=replace(trace,noise=(trace.noise[0]+0.01,)+trace.noise[1:])
        self.assertNotEqual(trace.digest,changed.digest)
    def test_split_and_pairing(self):
        report=json.loads((ROOT/'results/benchmark.json').read_text())
        self.assertFalse(set(report['train_seeds'])&set(report['test_seeds']))
        self.assertFalse(set(report['validation_seeds'])&set(report['test_seeds']))
        self.assertEqual(len(report['rows']),288)
        for family in report['summary']:
            for seed in report['test_seeds']:
                rows=[r for r in report['rows'] if r['seed']==seed and r['family']==family]
                self.assertEqual(len(rows),3);self.assertEqual(len({r['trace_hash'] for r in rows}),1)
        self.assertEqual(report['selected'],min(report['tuning'],key=lambda row:row['score']))
class API(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=create_server(0);cls.url=f'http://127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,data,origin=True):
        headers={'Content-Type':'application/json'}
        if origin:headers['Origin']=self.url
        request=urllib.request.Request(self.url+'/api/run',data=json.dumps(data).encode(),headers=headers)
        try:
            with urllib.request.urlopen(request) as response:return response.status,json.load(response)
        except urllib.error.HTTPError as exc:
            with exc:return exc.code,json.load(exc)
    def test_replay(self):
        status,data=self.request(dict(seed=3001,family='clustered'));self.assertEqual(status,200);self.assertEqual(data['seed'],3001);self.assertEqual(len(data['results']),3)
    def test_invalid_requests(self):
        for data in [[],{},dict(seed=True,family='clustered'),dict(seed=1,family='bad'),dict(seed=-1,family='clustered'),dict(seed=1,family='clustered',extra=2)]:
            self.assertEqual(self.request(data)[0],400)
    def test_origin(self):self.assertEqual(self.request(dict(seed=1,family='clustered'),False)[0],403)
    def test_no_path_traversal(self):
        with self.assertRaises(urllib.error.HTTPError) as result:urllib.request.urlopen(self.url+'/../thermalrelay/server.py')
        self.assertEqual(result.exception.code,404);result.exception.close()

    def test_ambiguous_request_framing(self):
        for framing in ['Content-Length: 2\r\nContent-Length: 99', 'Content-Length: 2\r\nTransfer-Encoding: chunked']:
            with socket.create_connection(('127.0.0.1',self.server.server_port),timeout=2) as sock:
                request=f'POST /api/run HTTP/1.0\r\nOrigin: {self.url}\r\nContent-Type: application/json\r\n{framing}\r\n\r\n{{}}'
                sock.sendall(request.encode())
                response=sock.recv(4096)
                self.assertIn(b'400 Bad Request',response.split(b'\r\n')[0])
        self.assertEqual(self.request(dict(seed=3001,family='clustered'))[0],200)
