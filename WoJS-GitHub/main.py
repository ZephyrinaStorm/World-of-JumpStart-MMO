from setup_game import *
import signal, secrets, ipaddress, json, platform, tarfile
from relay import listener

os.chdir(ROOT)
port=int(os.environ['SERVER_PORT'])
sdk=ROOT/'.dotnet'
os.environ.update(DOTNET_ROOT=str(sdk),PATH=str(sdk)+':'+os.environ['PATH'],DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_PROCESSOR_COUNT='2',DOTNET_SYSTEM_GLOBALIZATION_INVARIANT='1')
if not (sdk/'dotnet').exists():
    print('Downloading .NET 10 SDK',flush=True)
    rid='linux-'+('arm64' if platform.machine()=='aarch64' else 'x64')
    with urlopen('https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json',timeout=60) as response:
        releases=json.load(response)
    entry=next(f for r in releases['releases'] if r.get('sdk',{}).get('version')==releases['latest-sdk'] for f in r['sdk']['files'] if f['rid']==rid and f['url'].endswith('.tar.gz'))
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path=Path(tmp)/'sdk.tar.gz'
        sha=hashlib.sha512()
        with urlopen(entry['url'],timeout=120) as source,path.open('wb') as out:
            while chunk:=source.read(1048576):sha.update(chunk);out.write(chunk)
        if sha.hexdigest()!=entry['hash'].lower():raise ValueError('SDK checksum mismatch')
        with tarfile.open(path) as archive:archive.extractall(Path(tmp)/'runtime',filter='data')
        (Path(tmp)/'runtime').rename(sdk)
key=ROOT/'private-key.txt'
if not key.exists():
    key.write_text(secrets.token_hex(32));key.chmod(0o600)
for name in SERVERS:install_server(name)
if not os.getenv('MMO_IP') or not os.getenv('MMO_PORT'):
    print('Build complete. Add one Network port, set MMO_IP and MMO_PORT in Environment, then restart.',flush=True)
    sys.exit()
host=str(ipaddress.IPv4Address(os.environ['MMO_IP']))
mmo=int(os.environ['MMO_PORT'])
if not 1024<=mmo<=65535 or mmo in (port,5000,5001):raise ValueError('Use an additional allocated port')
def edit(name,changes):
    path=ROOT/name/'src/appsettings.json'
    data=path.read_text()
    for k,v in changes.items():
        data,n=re.subn(r'(?m)^(\s*"'+k+r'"\s*:\s*)(?:"[^"]*"|\d+|true|false)',lambda match:match[1]+json.dumps(v),data)
        if n!=1:raise ValueError(k)
    path.write_text(data)
edit('sodoff',dict(MMOAdress=host,MMOPort=mmo))
edit('sodoff-mmo',dict(ListenIP='0.0.0.0',Port=mmo,EnableChat=False,ApiUrl='http://127.0.0.1:5000'))
children=[]
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
    for name,ports in [('sodoff',[5000,5001]),('sodoff-mmo',[mmo])]:
        dll=Path(SERVERS[name][1]).stem+'.dll'
        children.append(subprocess.Popen(['dotnet','bin/Debug/net10.0/'+dll],cwd=ROOT/name/'src'))
        for _ in range(150):
            if any(p.poll()!=None for p in children):raise RuntimeError(name+' stopped')
            if all(map(listening,ports)):break
            time.sleep(1)
        else:raise TimeoutError(name)
    gateway=listener('0.0.0.0',port,None,None,key.read_text().strip())
    gateway.timeout=1
    print('WoJS gateway ready',flush=True)
    while all(p.poll()==None for p in children):gateway.handle_request()
    raise RuntimeError('Server stopped')
finally:
    for p in children:
        if p.poll()==None:p.terminate()
