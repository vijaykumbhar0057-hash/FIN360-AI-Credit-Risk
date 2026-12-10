import http.server, socket, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import launcher as L

class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.manager=L.Manager(self.root,self.root/'logs')
    def fixture(self,a):
        for p in L.missing(self.root,a):p.parent.mkdir(parents=True,exist_ok=True);p.touch()
    def test_unique_catalog(self):
        self.assertEqual(len({r.relative for r in L.RESOURCES}),len(L.RESOURCES));self.assertEqual(len({a.port for a in L.APPS}),3)
    def test_missing_and_ready(self):
        for a in L.APPS:
            self.assertTrue(L.missing(self.root,a));self.fixture(a);self.assertFalse(L.missing(self.root,a))
    def test_missing_prevents_start(self):
        with self.assertRaises(FileNotFoundError):self.manager.start(L.APPS[0])
    def test_occupied_port(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));s.listen();port=s.getsockname()[1];self.assertNotEqual(L.choose_port(port),port)
    def test_loopback_command(self):
        a=L.APPS[1];c=L.command(self.root,a,8512);self.assertEqual(c[0],str(L.interpreter(self.root,a)));self.assertIn('127.0.0.1',c);self.assertIn('streamlit_app_uci.py',c)
    def test_health(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200);self.end_headers();self.wfile.write(b'ok' if self.path=='/_stcore/health' else b'wrong')
            def log_message(self,*args):pass
        with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:self.assertTrue(L.healthy(server.server_port))
            finally:server.shutdown();t.join()
    def test_start_reuse_exclusion(self):
        a,b,c=L.APPS;self.fixture(a);self.fixture(b);self.fixture(c)
        process=MagicMock();process.poll.return_value=None
        with patch('launcher.subprocess.Popen',return_value=process) as popen:
            s=self.manager.start(b);self.assertIs(s,self.manager.start(b));self.assertEqual(popen.call_count,1)
            self.assertTrue(s.log.exists());self.assertIn('streamlit_app_uci.py',popen.call_args.args[0]);self.assertEqual(popen.call_args.kwargs['cwd'],self.root/b.folder)
            with self.assertRaises(RuntimeError):self.manager.start(c)
            self.manager.start(a);self.assertEqual(popen.call_count,2)
    def test_status_exit(self):
        a=L.APPS[0];self.fixture(a);p=MagicMock();p.poll.return_value=7
        with patch('launcher.subprocess.Popen',return_value=p):self.manager.start(a)
        self.assertIn('exit 7',self.manager.status(a))
    def test_stop_only_managed_process(self):
        a=L.APPS[0];self.fixture(a);p=MagicMock();p.poll.return_value=None;p.pid=24680
        with patch('launcher.subprocess.Popen',return_value=p):self.manager.start(a)
        # Simulate the Windows process-tree branch without running taskkill.
        with patch('launcher.subprocess.run') as run,patch.object(L.os,'name','nt'):
            run.return_value.returncode=0;self.manager.stop('unmanaged');run.assert_not_called();self.manager.stop(a.key)
            self.assertEqual(run.call_args.args[0],['taskkill.exe','/PID','24680','/T','/F']);p.wait.assert_called_once()
    def test_resource_paths(self):
        for r in L.RESOURCES:self.assertTrue(r.path(self.root).is_relative_to(self.root))
        r=L.RESOURCES[0];self.assertFalse(r.path(self.root).exists());r.path(self.root).parent.mkdir(parents=True);r.path(self.root).touch();self.assertTrue(r.path(self.root).exists())

if __name__=='__main__':unittest.main()
