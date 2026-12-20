"""Operator-side only. Generate a fresh private rehearsal kit outside the checkout."""
from datetime import datetime, timedelta, timezone
import os
import re
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import ExtendedKeyUsageOID as EKU


def issue(label, purpose=None, issuer=None):
    key = rsa.generate_private_key(public_exponent=65537,key_size=3072)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,label)])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name)
            .issuer_name(issuer[1].subject if issuer else name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=issuer is None,path_length=None if issuer else 0),True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),False)
            .add_extension(x509.KeyUsage(True,False,False,False,False,not issuer,not issuer,False,False),True))
    if issuer:
        cert = cert.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer[0].public_key()),False)
        cert = cert.add_extension(x509.ExtendedKeyUsage([purpose]),False)
        if purpose==EKU.SERVER_AUTH:
            cert = cert.add_extension(x509.SubjectAlternativeName([x509.DNSName(label)]),False)
    return key,cert.sign(issuer[0] if issuer else key,hashes.SHA256())


def generate(root, password, *, previous=None):
    root.mkdir(mode=0o700)
    server = root/'host'
    server.mkdir(mode=0o700)
    pem = ser.Encoding.PEM
    private = ser.PrivateFormat.PKCS8
    protect = ser.BestAvailableEncryption(password)
    # Independent ephemeral issuers. No CA signing key is saved.
    if previous is None:
        ca = issue('MigraMind isolated server CA')
        key,cert = issue('stage.localhost',EKU.SERVER_AUTH,ca)
        (root/'server-ca.pem').write_bytes(ca[1].public_bytes(pem))
        (server/'server.key').write_bytes(key.private_bytes(pem,private,ser.NoEncryption()))
        (server/'server.pem').write_bytes(cert.public_bytes(pem))
    else:
        import shutil
        for name in ('server-ca.pem','host/server.key','host/server.pem'):
            shutil.copyfile(previous/name,root/name)
    suffix = ' '+os.urandom(4).hex() if previous else ''
    ca = issue('MigraMind isolated client CA'+suffix)
    key,cert = issue('fictional operator'+suffix,EKU.CLIENT_AUTH,ca)
    (server/'client-ca.pem').write_bytes(ca[1].public_bytes(pem))
    (root/'operator.p12').write_bytes(pkcs12.serialize_key_and_certificates(
        b'operator',key,cert,[ca[1]],protect))
    mail = rsa.generate_private_key(public_exponent=65537,key_size=3072)
    (root/'mail-private.pem').write_bytes(mail.private_bytes(pem,private,protect))
    (server/'mail-public.pem').write_bytes(mail.public_key().public_bytes(pem,ser.PublicFormat.SubjectPublicKeyInfo))


class MailError(ValueError):
    """Only fixed, non-sensitive messages may reach the console."""


class UnlockError(MailError):
    """Allow a second attempt with a masked GUI instead of console input."""


def _read(path, label):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        raise MailError(label+' missing. Check the operator kit and WSL path.') from None
    except PermissionError:
        raise MailError(label+' access denied. Check the Windows user and WSL permissions.') from None
    except OSError:
        raise MailError(label+' unavailable. Check WSL and filesystem access.') from None


def unlock_mailbox(root, password, stage=None):
    from cryptography.exceptions import UnsupportedAlgorithm
    public = _read(root/'host/mail-public.pem','Operator mailbox public key')
    if stage is not None and public != _read(stage/'mail-public.pem','WSL mailbox public key'):
        raise MailError('WSL and operator mailbox public keys differ. Stop and check the kit.')
    try:
        expected = ser.load_pem_public_key(public)
    except (ValueError,UnsupportedAlgorithm):
        raise MailError('Invalid or unsupported mailbox public key.') from None
    if not isinstance(expected,rsa.RSAPublicKey) or expected.key_size<3072:
        raise MailError('Unexpected mailbox key type or size.')
    encrypted = _read(root/'mail-private.pem','Encrypted mailbox private key')
    if not encrypted.startswith(b'-----BEGIN ENCRYPTED PRIVATE KEY-----'):
        raise MailError('Invalid encrypted private key format.')
    if not password or any(c<32 for c in password):
        raise UnlockError('Empty input or control character. Type the kit passphrase directly.')
    try:
        key = ser.load_pem_private_key(encrypted,password)
    except ValueError:
        raise UnlockError('Mailbox key unlock failed. Check the active mailbox passphrase '
                        'and keyboard layout. A damaged encrypted key can also cause this.') from None
    except (TypeError,UnsupportedAlgorithm):
        raise MailError('Unsupported encrypted mailbox key or passphrase encoding.') from None
    if not isinstance(key,rsa.RSAPrivateKey) or key.public_key().public_numbers()!=expected.public_numbers():
        raise MailError('Unlocked private key does not match the mailbox public key. Stop and check the kit.')
    return key


def read_mail(root, envelope, password, *, check_host=False):
    from cryptography.hazmat.primitives.asymmetric import padding
    key=unlock_mailbox(root,password,envelope.parent.parent if check_host else None)
    blob = _read(envelope,'Encrypted envelope')
    if len(blob)!=(key.key_size+7)//8:
        raise MailError('Incomplete or invalid envelope length. Request a fresh code.')
    try:
        data = key.decrypt(blob,padding.OAEP(
            mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    except ValueError:
        raise MailError('Key pair verified. Envelope decryption failed. Check for damage or an older delivery key.') from None
    if not re.fullmatch(rb'tester-[0-9]{2}@example\.test (verify|reset) [A-Za-z0-9_-]{43}',data):
        raise MailError('Envelope decrypted but fictional message format is invalid.')
    return data.decode('ascii').split()


def secret_dialog(prompt):
    from tkinter import simpledialog
    value=simpledialog.askstring('MigraMind | Private operator kit',prompt,show='*')
    if value is None:
        sys.exit('Cancelled. No changes made.')
    if not value or any(ord(c)<32 or ord(c)==127 for c in value):
        sys.exit('Empty input or control character. Check the kit passphrase.')
    return value.encode('utf-8')


def verify_public_files(root,stage):
    from cryptography.x509.oid import ExtendedKeyUsageOID as Usage
    public=_read(root/'host/mail-public.pem','Operator mailbox public key')
    if public!=_read(stage/'mail-public.pem','WSL mailbox public key'):
        raise MailError('Windows and WSL mailbox public keys differ.')
    for name in ('client-ca.pem','server.pem'):
        if _read(root/'host'/name,'Operator certificate')!=_read(stage/name,'WSL certificate'):
            raise MailError('Windows and WSL TLS certificates differ.')
    authority=x509.load_pem_x509_certificate(_read(stage/'client-ca.pem','Client CA'))
    server=x509.load_pem_x509_certificate(_read(stage/'server.pem','Server certificate'))
    server.verify_directly_issued_by(x509.load_pem_x509_certificate(_read(root/'server-ca.pem','Server CA')))
    if ('stage.localhost' not in server.extensions.get_extension_for_class(
            x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
            or Usage.SERVER_AUTH not in server.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value):
        raise MailError('Server certificate identity or purpose mismatch.')
    return public,authority


def verify_kit(root,stage,password,*,candidate=None):
    from cryptography.x509.oid import ExtendedKeyUsageOID as Usage
    public,authority=verify_public_files(root,stage)
    if candidate is None:
        mailbox=_read(root/'mail-private.pem','Encrypted mailbox private key')
        archive=_read(root/'operator.p12','Client identity')
    else:
        mailbox,archive=candidate
    try:
        private=ser.load_pem_private_key(mailbox,password)
    except ValueError:
        private=None
    try:
        key,cert,chain=pkcs12.load_key_and_certificates(archive,password)
    except ValueError:
        if private is None:
            raise UnlockError('Neither file unlocked. Check the active kit passphrase and keyboard layout. After replacement, use the passphrase saved for the replacement kit.') from None
        raise UnlockError('Mailbox unlocked but the client archive did not. Check the archive or its passphrase.') from None
    if private is None:
        raise UnlockError('Client archive unlocked but the mailbox key did not. Check the encrypted key file.')
    if not key or not cert or key.public_key()!=cert.public_key():
        raise MailError('Client key and certificate mismatch.')
    cert.verify_directly_issued_by(authority)
    if Usage.CLIENT_AUTH not in cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value:
        raise MailError('Wrong client certificate purpose.')
    if not isinstance(private,rsa.RSAPrivateKey) or private.key_size<3072 or private.public_key()!=ser.load_pem_public_key(public):
        raise MailError('Mailbox private and public keys differ.')
    return private,key,cert,chain


def prepare_rewrap(root,stage,current,new):
    """In-memory rehearsal only. No file writes or command-line rotation path."""
    if new==current or len(new.decode('utf-8'))<20 or any(c<32 or c==127 for c in new):
        raise MailError('Use a different passphrase with 20 or more characters.')
    mailbox,key,cert,chain=verify_kit(root,stage,current)
    protection=ser.BestAvailableEncryption(new)
    candidate=(
        mailbox.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,protection),
        pkcs12.serialize_key_and_certificates(b'operator',key,cert,chain,protection))
    _,_,verified,issuers=verify_kit(root,stage,new,candidate=candidate)
    if verified!=cert or issuers!=chain:
        raise MailError('Certificate identity changed. Stop.')
    return candidate


def private_view(root, envelope):
    import tkinter as tk
    check_host=str(envelope).lower().startswith('\\\\wsl.localhost\\')
    try:
        address,purpose,code=read_mail(root,envelope,secret_dialog('Fictional mailbox passphrase'),check_host=check_host)
    except MailError as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Unexpected mailbox reader failure. No message displayed.')
    print('Mailbox key pair and encrypted envelope verified.')
    window=tk.Tk()
    window.title('Private fictional mailbox')
    tk.Label(window,text=address+' / '+purpose).pack()
    value=tk.Entry(window,width=48,show='*',exportselection=False)
    value.insert(0,code)
    value.configure(state='readonly')
    value.pack()
    button=tk.Button(window,text='Hold to view privately')
    button.bind('<ButtonPress-1>',lambda _:value.configure(show=''))
    button.bind('<ButtonRelease-1>',lambda _:value.configure(show='*'))
    button.pack()
    window.after(60000,window.destroy)
    window.mainloop()


if __name__=='__main__':
    os.umask(0o077)
    destination = Path.home()/'.migramind-operator'
    if sys.argv[1:]==['check']:
        try:
            from stage_wsl import stage_directory
            verify_kit(destination,stage_directory(),
                       secret_dialog('Read-only check: active operator-kit passphrase'))
            print('Verified both encrypted identities, mailbox key pair, TLS issuers and WSL public files.')
        except MailError as exc:
            sys.exit(str(exc))
        except Exception:
            sys.exit('Cannot verify the kit. Check the graphical session, certificate files and signatures.')
        sys.exit()
    if len(sys.argv)==2:
        private_view(destination,Path(sys.argv[1]))
        sys.exit()
    if len(sys.argv)!=1:
        sys.exit('Expected no arguments or one encrypted envelope path.')
    password = secret_dialog('New offline kit passphrase (20+ characters)')
    if len(password.decode())<20 or password!=secret_dialog('Confirm passphrase'):
        raise SystemExit('Passphrase check failed')
    if destination.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit('Keep operator material outside the repository')
    generate(destination,password)
