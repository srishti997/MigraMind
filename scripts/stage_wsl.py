"""Windows-only loopback bridge. Forward encrypted bytes without terminating TLS."""
from contextlib import contextmanager
import os
from pathlib import Path, PurePosixPath
import selectors
import socket
import socketserver
import subprocess
import sys
import threading
import time

WSL = ['wsl.exe', '-d', 'Ubuntu-22.04', '--exec']
KIT = Path.home()/'.migramind-operator'
SCRIPT = Path(__file__).resolve().with_name('stage_identity.py')


def linux_home():
    value=subprocess.check_output(WSL+['printenv','HOME'],text=True).strip()
    home=PurePosixPath(value)
    if home.parent!=PurePosixPath('/home') or home.name in ('','..') or not home.name.isascii() or not home.name.replace('-','').replace('_','').isalnum():
        sys.exit('Expected a regular WSL user home.')
    return home


def stage_directory():
    return Path('//wsl.localhost/'+WSL[2])/'home'/linux_home().name/'.migramind-stage'


def chrome_args():
    for base in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'):
        if base in os.environ:
            exe=Path(os.environ[base])/'Google/Chrome/Application/chrome.exe'
            if exe.is_file():
                profile=Path(os.environ['LOCALAPPDATA'])/'MigraMind/ChromeStage'
                return [str(exe),'--user-data-dir='+str(profile),'--disable-sync',
                        '--no-first-run','--no-default-browser-check']
    sys.exit('Google Chrome not found.')


def chrome_setup():
    import hashlib
    import ssl
    args=chrome_args()
    der=ssl.PEM_cert_to_DER_cert((KIT/'server-ca.pem').read_text('ascii'))
    print('Server CA SHA-256:',hashlib.sha256(der).hexdigest())
    print('Chrome uses the Windows Current User Personal store for client keys.')
    print('Other apps under this login may use this identity. No CA will be installed into Windows.')
    choice=input('Type IMPORT to install operator.p12, or SKIP if already installed: ')
    if choice=='IMPORT':
        tool=Path(os.environ['SystemRoot'])/'System32/certutil.exe'
        subprocess.run([str(tool),'-user','-importPFX','My',str(KIT/'operator.p12'),
                        'NoRoot,NoExport'],check=True)
    elif choice!='SKIP':
        sys.exit('Cancelled.')
    file=KIT/'stage-server-ca.cer'
    if not file.exists():
        with file.open('xb') as out:
            out.write(der)
    if file.read_bytes()!=der:
        sys.exit('Stale CA copy. Stop and review.')
    print('In this Chrome profile only, import under Trusted Certificates:',file)
    subprocess.Popen(args+['chrome://certificate-manager/localcerts/usercerts'])


def open_when_ready(args,stop):
    # Wait for the WSL listener. Chrome performs TLS and client authentication.
    while not stop.wait(1):
        try:
            with socket.create_connection(('127.0.0.1',8443),timeout=1):
                pass
        except OSError:
            continue
        if not stop.is_set():
            subprocess.Popen(args+['https://stage.localhost/'])
        return


class Bridge(socketserver.BaseRequestHandler):
    slots = threading.BoundedSemaphore(16)

    def handle(self):
        if not self.slots.acquire(False):
            return
        try:
            with socket.create_connection(('127.0.0.1',8443),timeout=5) as up, selectors.DefaultSelector() as poll:
                self.request.settimeout(5)
                poll.register(self.request,selectors.EVENT_READ,up)
                poll.register(up,selectors.EVENT_READ,self.request)
                while events := poll.select(35):
                    for key,_ in events:
                        data=key.fileobj.recv(65536)
                        if not data:
                            return
                        key.data.sendall(data)
        except OSError:
            pass
        finally:
            self.slots.release()


@contextmanager
def bridge():
    with socketserver.ThreadingTCPServer(('127.0.0.1',443),Bridge,bind_and_activate=False) as server:
        server.daemon_threads=True
        server.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        server.server_bind()
        server.server_activate()
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield
        finally:
            server.shutdown()
            thread.join()


def configure():
    if not KIT.exists():
        subprocess.run([sys.executable,'-B',str(SCRIPT)],check=True)
    for name in ('server-ca.pem','operator.p12','mail-private.pem'):
        if not (KIT/name).is_file():
            sys.exit('Operator kit incomplete. Stop and review.')
    source=subprocess.check_output(WSL+['wslpath','-u',str(KIT/'host')],text=True).strip()
    subprocess.run(WSL+[str(linux_home()/'.mm21/configure'),source],check=True)


def serve_private(command):
    """Linux only. Keep the existing host's TTY check and isolate it from VS Code."""
    import pty
    import resource
    import select
    import signal
    import termios
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if sys.stdin.isatty() or os.getuid()==0:
        return 1
    pid,master=pty.fork()
    if pid==0:
        os.execv(command[0],command)
    try:
        prompt=b'Restricted runtime password: '
        buf=b''
        deadline=time.monotonic()+25
        while not buf.endswith(prompt):
            wait=deadline-time.monotonic()
            if wait<=0 or not select.select([master],[],[],wait)[0]:
                return 1
            buf=(buf+os.read(master,1024))[-len(prompt):]
        if termios.tcgetattr(master)[3] & (termios.ECHO|termios.ECHONL):
            return 1
        password=sys.stdin.buffer.readline(130)
        if not password.endswith(b'\n') or not 33<=len(password)<=129 or any(c<32 or c>126 for c in password[:-1]):
            return 1
        if os.write(master,password)!=len(password):
            return 1
        del password
        # Discard all terminal output. Closing the Windows pipe stops this child.
        while True:
            ready=select.select([master,sys.stdin],[],[],1)[0]
            if sys.stdin in ready:
                return 0
            if master in ready and not os.read(master,4096):
                return 1
    except OSError:
        return 1
    finally:
        os.close(master)
        try:
            os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:
            pass
        os.waitpid(pid,0)


def start_private():
    from tkinter import simpledialog
    script=subprocess.check_output(WSL+['wslpath','-u',str(Path(__file__).resolve())],text=True).strip()
    command=WSL+['/usr/bin/python3','-I','-B',script,'--private-pipe']
    value=simpledialog.askstring('MigraMind | Private staging','Restricted runtime password',show='*')
    if not value or not 32<=len(value)<=128 or not value.isascii() or not value.isprintable():
        sys.exit('Cancelled or invalid input. No terminal fallback.')
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as worker:
        try:
            worker.stdin.write(value.encode('ascii')+b'\n')
            worker.stdin.flush()
            del value
            while worker.poll() is None:
                time.sleep(.25)
            sys.exit('Private startup stopped. Check the runtime login and WSL prerequisites.')
        except KeyboardInterrupt:
            return 0
        finally:
            worker.stdin.close()


def main():
    if sys.platform=='linux' and sys.argv[1:]==['--private-pipe']:
        return serve_private([str(Path.home()/'.mm21/start')])
    if sys.platform!='win32' or not sys.stdin.isatty():
        sys.exit('Use interactive Windows PowerShell.')
    if sys.argv[1:]==['mail']:
        folder=stage_directory()/'mail'
        try:
            latest=max((p for p in folder.iterdir() if p.suffix=='.mail' and not p.is_symlink()
                        and p.is_file()),key=lambda p:p.stat().st_mtime_ns,default=None)
        except FileNotFoundError:
            sys.exit('WSL mailbox directory or delivery missing. Check Ubuntu-22.04 and the staging account.')
        except PermissionError:
            sys.exit('WSL mailbox access denied. Check the signed-in Windows and WSL users.')
        except OSError:
            sys.exit('WSL mailbox unavailable. Check the running Ubuntu-22.04 distribution.')
        if not latest:
            sys.exit('No encrypted delivery found.')
        return subprocess.call([sys.executable,'-B',str(SCRIPT),str(latest)])
    if sys.argv[1:]==['chrome-setup']:
        return chrome_setup()
    if sys.argv[1:] not in ([],['setup'],['chrome']):
        sys.exit('Expected chrome-setup, chrome, setup, mail or no arguments.')
    configure()
    if sys.argv[1:]==['setup']:
        return 0
    with bridge():
        print('Windows loopback only. Use https://stage.localhost after authentication.',flush=True)
        stop=threading.Event()
        if sys.argv[1:]==['chrome']:
            threading.Thread(target=open_when_ready,args=(chrome_args(),stop),daemon=True).start()
        try:
            return start_private()
        finally:
            stop.set()


if __name__=='__main__':
    sys.exit(main())
