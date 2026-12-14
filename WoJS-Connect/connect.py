from relay import listener,urlsplit
from getpass import getpass
import threading,urllib.request,subprocess
from pathlib import Path
from setup_game import client
url=urlsplit(input('Paste your deployment HTTPS URL: ').strip())
if url.scheme!='https' or not url.hostname or url.username:raise ValueError('Expected HTTPS address')
secret=getpass('Paste the contents of private-key.txt (hidden): ').strip()
if len(secret)!=64:raise ValueError('Expected 64 characters')
servers=[listener('127.0.0.1',port,url.netloc,kind,secret) for port,kind in [(5000,'api'),(5001,'assets')]]
for server in servers:threading.Thread(target=server.serve_forever,daemon=True).start()
version='1.1.0' if input('1 for 1.21.0 or 2 for 1.1.0: ')=='2' else '1.21.0'
with urllib.request.urlopen('http://127.0.0.1:5001/.com/conf/WIN/'+version+'/JSMain.xml',timeout=55) as r:
    if b'ProductConfig' not in r.read(): raise ValueError('Unexpected asset response')
print('Connected. Keep this window open while playing.')
if input('Download or launch JSR localhost client from jsrest.com? [y/N] ').lower()=='y':
    exe=client(version)
    subprocess.Popen([str(exe)],cwd=exe.parent)
input('Press Enter to disconnect.')
