"""Windows localhost setup. Python 3.10+ standard library only."""
import hashlib, os, re, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SERVERS = {
    'sodoff': ('82ce71e25210a13cfb1a3193f28e8d4e47c76d2b', 'sodoff.csproj'),
    'sodoff-mmo': ('895b49c8aa5ffe78a7da8497d776a8fcbe31c6e0', 'sodoffmmo.csproj'),
}
VERSIONS = ['1.21.0', '1.1.0']

def download(name, url):
    cache = ROOT/'downloads'
    cache.mkdir(exist_ok=True)
    target = cache/name
    if not target.exists():
        print('Downloading', url, flush=True)
        part = target.with_suffix('.part')
        with urlopen(url, timeout=120) as response, part.open('wb') as output:
            shutil.copyfileobj(response, output)
        with ZipFile(part) as archive:
            if archive.testzip(): raise ValueError('Invalid ZIP data from '+url)
        part.replace(target)
    with target.open('rb') as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda:f.read(1048576), b''): digest.update(chunk)
    print(name, 'SHA256', digest.hexdigest())
    return target

def extract(source, folder):
    with ZipFile(source) as z:
        for member in z.namelist():
            if not (folder/member).resolve().is_relative_to(folder.resolve()):
                raise ValueError('Unsafe archive path')
        z.extractall(folder)

def install_server(name):
    rev, project = SERVERS[name]
    dest = ROOT/name
    if not dest.exists():
        archive = download(name+'-'+rev+'.zip',
            f'https://github.com/SoDOff-Project/{name}/archive/{rev}.zip')
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            extract(archive, Path(tmp))
            source = Path(tmp)/(name+'-'+rev)
            src = source/'src'
            if not (src/project).is_file(): raise ValueError('Missing '+project)
            settings = src/'appsettings.json'
            data = settings.read_text(encoding='utf-8-sig')
            data, count = re.subn(r'"ListenIP"\s*:\s*"\*"', '"ListenIP": "127.0.0.1"', data)
            if not count: raise ValueError('Check ListenIP in '+name)
            if name=='sodoff':
                if 'http://*:5000' not in data: raise ValueError('Check API address')
                data=data.replace('http://*:5000','http://127.0.0.1:5000')
                extract(ROOT/'assets.zip',src/'assets')
            settings.write_text(data,encoding='utf-8')
            source.rename(dest)
    if name=='sodoff':
        with ZipFile(ROOT/'assets.zip') as archive:
            for item in archive.namelist():
                if item.endswith('.xml') and not (dest/'src/assets'/item).is_file():
                    raise FileNotFoundError(item)
    subprocess.run(['dotnet','build','src/'+project],cwd=dest,check=True)

def client(version):
    dest = ROOT/('client-'+version)
    if not dest.exists():
        name = f'WoJS_{version}_localhost.zip'
        archive = download(name,'https://jsrest.com/downloads/'+name)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            folder=Path(tmp)/'game'
            extract(archive,folder)
            if not list(folder.rglob('JSMain.exe')): raise ValueError('Missing JSMain.exe')
            folder.rename(dest)
    return next(dest.rglob('JSMain.exe'))

def listening(port):
    with socket.socket() as sock:
        sock.settimeout(.4)
        return sock.connect_ex(('127.0.0.1',port))==0

def launch(exe):
    for port in (5000,5001,9933):
        if listening(port): raise RuntimeError(f'Port {port} busy. Close old server windows before restarting.')
    for name,ports in [('sodoff',[5000,5001]),('sodoff-mmo',[9933])]:
        process=subprocess.Popen(['dotnet','run','--no-build','--no-launch-profile','--project',
            'src/'+SERVERS[name][1]],cwd=ROOT/name,creationflags=subprocess.CREATE_NEW_CONSOLE)
        for _ in range(180):
            if process.poll() is not None: raise RuntimeError(name+' exited. Check the server logs.')
            if all(map(listening,ports)): break
            time.sleep(1)
        else: raise TimeoutError(name+' failed to open '+str(ports))
    print('Servers listening. Keep both server windows open while playing.')
    subprocess.Popen([str(exe)],cwd=exe.parent)

def main():
    if not shutil.which('dotnet') or not re.search(r'^10\.',subprocess.check_output(
            ['dotnet','--list-sdks'],text=True),re.M):
        raise RuntimeError('Install .NET 10 SDK from https://dotnet.microsoft.com/download/dotnet/10.0 then restart.')
    print('1  World of JumpStart 1.21.0\n2  World of JumpStart 1.1.0\n3  Build servers only')
    choice=input('Choose 1, 2 or 3: ').strip()
    if choice not in ('1','2','3'): return
    for name in SERVERS: install_server(name)
    if choice=='3': return
    exe=client(VERSIONS[int(choice)-1])
    print('Third-party game executable:',exe)
    if input('Start both local servers and run this client? [y/N] ').lower()=='y':
        launch(exe)

if __name__=='__main__': main()
