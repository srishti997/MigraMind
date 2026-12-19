"""One-time operator replacement. No database access. Keep old material offline."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from stage_identity import (generate, verify_kit, secret_dialog, read_mail, x509,
                            ser, hashes, pkcs12, MailError)
from stage_wsl import KIT, WSL, linux_home, stage_directory

NEXT = KIT.with_name('.migramind-operator-next')
OLD = KIT.with_name('.migramind-operator-retired')


def prepare():
    if NEXT.exists() or OLD.exists():
        sys.exit('Replacement or archive already present. No overwrite.')
    password=secret_dialog('NEW operator-kit passphrase (20+ characters). Save it privately.')
    if len(password.decode())<20 or password!=secret_dialog('Confirm NEW operator-kit passphrase'):
        sys.exit('Confirmation failed. Nothing changed.')
    generate(NEXT,password,previous=KIT)
    verify_kit(NEXT,NEXT/'host',password)
    print('Replacement verified locally. Active kit unchanged.')
    return password

def linux_switch(home,source,cert_der):
    """Run only inside the existing restricted Linux account with staging stopped."""
    import shutil
    import socket
    import ssl
    import time
    import math
    from app.staging_auth import TestMailbox
    from app.stage_host import listener, Tunnel
    from app.stage_policy import CA_HASH
    import hashlib
    current=home/'.migramind-stage'
    old=home/'.migramind-stage-retired'
    if os.getuid()==0 or current.is_symlink() or old.exists() or old.is_symlink():
        raise RuntimeError('Unexpected Linux state')
    for name in ('server.key','server.pem'):
        if (current/name).read_bytes()!=(source/name).read_bytes():
            raise RuntimeError('Server mismatch')
    if hashlib.sha256((current/'pooler.crt').read_bytes()).hexdigest()!=CA_HASH:
        raise RuntimeError('CA mismatch')
    for name in ('mail-public.pem','client-ca.pem'):
        if (current/name).read_bytes()==(source/name).read_bytes():
            raise RuntimeError('New keys required')
    client=x509.load_der_x509_certificate(cert_der)
    ca=x509.load_pem_x509_certificate((source/'client-ca.pem').read_bytes())
    client.verify_directly_issued_by(ca)
    former=x509.load_pem_x509_certificate((current/'client-ca.pem').read_bytes())
    if ca.public_key()==former.public_key() or ca.subject==former.subject:
        raise RuntimeError('Previous issuer still in use')
    with socket.socket() as guard:
        guard.bind(('127.0.0.1',8443))
        latest=max((p.stat().st_mtime for p in (current/'mail').glob('*.mail')),default=0)
        wait=math.ceil(latest+960-time.time())
        if wait>0:
            sys.exit('Keep staging stopped. Retry in '+str(wait)+' seconds for old codes to expire.')
        new=Path(tempfile.mkdtemp(prefix='.mm-new-',dir=home))
        for name in ('client-ca.pem','mail-public.pem','server.key','server.pem','pooler.crt'):
            shutil.copyfile((source if name in ('client-ca.pem','mail-public.pem') else current)/name,new/name)
            (new/name).chmod(0o600)
        (new/'mail').mkdir(mode=0o700)
        conf=listener(Tunnel(None,'probe'),new)
        conf.load()
        if conf.ssl.verify_mode!=ssl.CERT_REQUIRED or conf.ssl.get_ca_certs(binary_form=True)!=[ca.public_bytes(ser.Encoding.DER)]:
            raise RuntimeError('Client trust check failed')
        with tempfile.TemporaryDirectory(dir=new) as scratch:
            TestMailbox(scratch,new/'mail-public.pem')('tester-00@example.test','verify',secrets.token_urlsafe(32))
            blob=next(Path(scratch).glob('*.mail')).read_bytes()
            # Only the encrypted disposable envelope crosses the pipe.
            import base64
            print(base64.b64encode(blob).decode('ascii'),flush=True)
            if sys.stdin.readline().strip()!='ACTIVATE':
                sys.exit('No activation.')
        current.rename(old)
        try:
            new.rename(current)
        except OSError:
            old.rename(current)
            raise


def install_client(key,cert):
    # Transfer only the end-entity identity over a private anonymous input pipe.
    # No CA, kit passphrase, command-line secret, exported private key file or log.
    import base64
    ephemeral=secrets.token_hex(32).encode()
    pfx=pkcs12.serialize_key_and_certificates(b'MigraMind replacement',key,cert,None,
                                               ser.BestAvailableEncryption(ephemeral))
    ps=r"""
$ErrorActionPreference='Stop'
$pass=[Console]::ReadLine()
$payload=[Convert]::FromBase64String([Console]::ReadLine())
$thumb=[Console]::ReadLine()
$store=New-Object System.Security.Cryptography.X509Certificates.X509Store('My','CurrentUser')
$store.Open('ReadWrite')
try {
  $match=$store.Certificates.Find('FindByThumbprint',$thumb,$false)
  if ($match.Count -eq 0) {
    $flags=[System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]'UserKeySet,PersistKeySet'
    $cert=[System.Security.Cryptography.X509Certificates.X509Certificate2]::new($payload,$pass,$flags)
    if (!$cert.HasPrivateKey -or $cert.Thumbprint -ne $thumb) {exit 2}
    $store.Add($cert)
  }
  $match=$store.Certificates.Find('FindByThumbprint',$thumb,$false)
  if ($match.Count -ne 1 -or !$match[0].HasPrivateKey) {exit 3}
} finally {$store.Close()}
"""
    # Windows certificate stores use SHA-1 thumbprints for lookup only.
    thumb=cert.fingerprint(hashes.SHA1()).hex().upper().encode()
    subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
                    '-NoProfile','-NonInteractive','-Command',ps],
                   input=b'\n'.join((ephemeral,base64.b64encode(pfx),thumb,b'')),
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=30)

def activate():
    from tkinter import messagebox
    import base64
    import socket
    if os.name!='nt' or OLD.exists() or KIT.is_symlink() or NEXT.is_symlink():
        sys.exit('Unexpected kit or archive. No overwrite.')
    for port in (443,8443):
        with socket.socket() as check:
            if check.connect_ex(('127.0.0.1',port))==0:
                sys.exit('Close staging with Ctrl+C before switching.')
    password=secret_dialog('Verify saved NEW passphrase before switching') if NEXT.exists() else prepare()
    _,key,cert,_=verify_kit(NEXT,NEXT/'host',password)
    if not messagebox.askokcancel('MigraMind private staging',
            'Keep staging and Chrome closed. Install the new client in Current User Personal, '
            'replace WSL client trust and archive the previous kit and messages? '
            'Old clients will lose access. No database or Chrome root changes.'):
        sys.exit('Cancelled.')
    def linux_path(path):
        return subprocess.check_output(WSL+['wslpath','-u',str(path)],text=True).strip()
    script=linux_path(Path(__file__).resolve())
    source=linux_path(NEXT/'host')
    proc=subprocess.Popen(WSL+[str(linux_home()/'.mm-venv/bin/python'),'-B',script,'linux',
                          source,base64.b64encode(cert.public_bytes(ser.Encoding.DER)).decode()],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        line=proc.stdout.readline().strip()
        if not line:
            sys.exit('No activation. Check listener, code expiry or Linux configuration.')
        with tempfile.TemporaryDirectory() as scratch:
            probe=Path(scratch)/'probe.mail'
            probe.write_bytes(base64.b64decode(line,validate=True))
            if read_mail(NEXT,probe,password)[:2]!=['tester-00@example.test','verify']:
                sys.exit('Mailbox round trip failed.')
        install_client(key,cert)
        print('New client installed. Mailbox encryption and decryption passed.')
        proc.stdin.write(b'ACTIVATE\n')
        proc.stdin.close()
        if proc.wait(timeout=30):
            sys.exit('Linux activation failed. Keep staging stopped.')
    finally:
        if not proc.stdin.closed:
            proc.stdin.close()
        proc.wait(timeout=30)
    try:
        KIT.rename(OLD)
        NEXT.rename(KIT)
    except OSError:
        sys.exit('Linux already switched. Keep staging stopped. Preserve both Windows kits for recovery.')
    verify_kit(KIT,stage_directory(),password)
    print('Replacement active. Both archives retained. Start staging with stage_wsl.py chrome.')
    print('Select the Chrome client named',cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)[0].value)


if __name__=='__main__':
    os.umask(0o077)
    try:
        if sys.argv[1:]==['prepare']:
            prepare()
        elif sys.argv[1:]==['activate']:
            activate()
        elif sys.platform=='linux' and len(sys.argv)==4 and sys.argv[1]=='linux':
            import base64
            sys.path.insert(0,str(Path.home()/'stage-release/backend'))
            linux_switch(Path.home(),Path(sys.argv[2]),base64.b64decode(sys.argv[3],validate=True))
        else:
            sys.exit('Use prepare or activate.')
    except MailError as error:
        sys.exit(str(error))
    except Exception:
        sys.exit('Replacement stopped. Keep staging offline and preserve all kit directories for review.')
