import http.client, hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

def listener(bind,port,remote,channel,secret):
    class Proxy(BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_GET(self):
            if not channel:
                if self.path=='/health':
                    self.send_response(200);self.end_headers();self.wfile.write(b'WoJS gateway ready');return
                if not hmac.compare_digest(self.headers.get('X-Game-Key','').encode(),secret.encode()):
                    return self.send_error(403)
                service,sep,path=self.path[1:].partition('/')
                if service not in ('api','assets') or not sep:return self.send_error(404)
                conn=http.client.HTTPConnection('127.0.0.1',5000 if service=='api' else 5001,timeout=45)
                path='/'+path
            else:
                conn=http.client.HTTPSConnection(remote,timeout=50)
                path='/'+channel+self.path
            strip={'host','content-length','connection','transfer-encoding','x-game-key','proxy-connection','upgrade','expect','keep-alive'}
            headers={k:v for k,v in self.headers.items() if k.lower() not in strip and not k.lower().startswith('x-forwarded')}
            if channel: headers['X-Game-Key']=secret
            try:
                self.connection.settimeout(55)
                size=int(self.headers.get('Content-Length',0))
                if not 0<=size<=16777216 or self.headers.get('Transfer-Encoding'):return self.send_error(413)
                conn.request(self.command,path,self.rfile.read(size) if size else None,headers)
                r=conn.getresponse()
                self.send_response(r.status)
                for k,v in r.getheaders():
                    if k.lower() not in strip:self.send_header(k,v)
                self.end_headers()
                while block:=r.read(65536): self.wfile.write(block)
            except (OSError,ValueError,http.client.HTTPException):self.send_error(502)
            finally:conn.close()
        do_POST=do_GET
        do_HEAD=do_GET
    return ThreadingHTTPServer((bind,port),Proxy)
