"""T259 bounded remote prompt mocks; no console/network access."""
import _paths
import contextlib
import io
import json
import socket
import unittest
from unittest.mock import patch
import inspect_reward_console as probe


class PromptTests(unittest.TestCase):
    def run_remote(self,prompt,close):
        class Socket:
            def __init__(self):self.pending=[];self.sent=[];self.closed=False
            def settimeout(self,value):pass
            def connect(self,path):self.path=path
            def sendall(self,data):
                self.sent.append(data)
                self.pending.append(prompt if data==b'\n' else b'logout\r\nlogin: ')
            def recv(self,size):
                if self.pending:return self.pending.pop(0)
                raise socket.timeout()
            def close(self):self.closed=True
        sock=Socket();clock=iter(i/10 for i in range(500));out=io.StringIO()
        error=None
        with patch.object(socket,'socket',return_value=sock),patch('time.monotonic',side_effect=lambda:next(clock)),contextlib.redirect_stdout(out):
            try:exec(probe.REMOTE.replace('CLOSE_OWNED',str(close)),{})
            except RuntimeError as caught:error=caught
        self.assertTrue(sock.closed)
        self.assertNotIn('SECRET',out.getvalue())
        return sock.sent,json.loads(out.getvalue()) if out.getvalue() else None,error

    def test_probe_only_blank_line_and_never_raw_console(self):
        for prompt,kind in ((b'SECRET\r\n[root@test ~]# ','shell'),(b'login: ','login'),(b'Password: ','password'),(b'mysql> ','mysql')):
            sent,result,error=self.run_remote(prompt,False)
            self.assertIsNone(error);self.assertEqual(sent,[b'\n'])
            self.assertEqual(result['prompt_kind'],kind);self.assertEqual(result['commands_sent'],0)

    def test_close_rechecks_shell_and_waits_for_login(self):
        sent,result,error=self.run_remote(b'[root@test ~]# ',True)
        self.assertIsNone(error);self.assertEqual(sent,[b'\n',b'exit\n'])
        self.assertTrue(result['owned_shell_closed'])

    def test_other_prompts_never_receive_exit(self):
        for prompt in (b'login: ',b'Password: ',b'mysql> ',b'unknown'):
            sent,result,error=self.run_remote(prompt,True)
            self.assertEqual(sent,[b'\n']);self.assertIsNone(result)
            self.assertEqual(str(error),'owned_shell_not_current')


if __name__=='__main__':unittest.main()
