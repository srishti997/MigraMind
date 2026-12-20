"""Private operator-run browser check. Read-only database assertions. No TLS overrides or code logs."""
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
import hashlib
import re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage_identity import secret_dialog, verify_public_files, unlock_mailbox, read_mail, MailError

ROOT = Path(__file__).resolve().parents[1]
from stage_wsl import KIT, stage_directory, WSL
STAGE = stage_directory()
MAIL = STAGE/'mail'


def receive_new(before, password, address, purpose):
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        for f in set(MAIL.glob('*.mail'))-before:
            if f.is_symlink() or not f.is_file() or f.stat().st_size!=384:
                continue
            who,kind,code=read_mail(KIT,f,password,check_host=True)
            if (who,kind)==(address,purpose):
                before.add(f)
                return code
        time.sleep(.25)
    raise MailError('No matching new envelope. Check delivery and the account request.')


def listener():
    result=subprocess.check_output(WSL+['ss','-ltnp','sport = :8443'],text=True)
    pid=re.search(r'pid=(\d+)',result)
    if not pid:
        raise SystemExit('No private listener. Start staging first.')
    return pid[1]


def vacant(stage, ca, runtime, ids, owners):
    addresses=['tester-'+str(n)+'@example.test' for n in ids]
    with stage.connect(stage.ROLE,runtime,ca) as db:
        db.execute('SET TRANSACTION READ ONLY')
        if db.execute("""SELECT EXISTS (
            SELECT 1 FROM migramind_stage.users WHERE email=ANY(%s)
            UNION ALL SELECT 1 FROM migramind_stage.stage_codes WHERE address=ANY(%s)
        )""",(addresses,addresses)).fetchone()[0]:
            return False
        if owners:
            for table,column in [('users','id'),('episodes','owner_id'),('early_symptoms','owner_id'),
                                 ('wellness','owner_id'),('login_sessions','user_id')]:
                if db.execute(stage.sql.SQL('SELECT EXISTS (SELECT 1 FROM migramind_stage.{} WHERE {}=ANY(%s))')
                              .format(stage.sql.Identifier(table),stage.sql.Identifier(column)),(owners,)).fetchone()[0]:
                    return False
    return True


def main():
    if sys.platform!='win32' or not sys.stdin.isatty():
        sys.exit('Use interactive Windows PowerShell.')
    if not sys.flags.isolated or len(sys.argv)!=2:
        sys.exit('Use staging Python -I -B with the CA path.')
    for key in list(os.environ):
        if key.startswith(('PG','DATABASE_')) or key=='SSLKEYLOGFILE':
            del os.environ[key]
    sys.path.insert(0,str(ROOT/'backend'))
    import supabase_stage as stage
    ca=Path(sys.argv[1]).resolve(strict=True)
    if hashlib.sha256(ca.read_bytes()).hexdigest()!=stage.CA_HASH:
        sys.exit('CA mismatch.')
    initial=listener()
    verify_public_files(KIT,STAGE)
    password=secret_dialog('Fictional mailbox passphrase')
    unlock_mailbox(KIT,password,STAGE)
    runtime=secret_dialog('Supabase mm_stage_runtime password for read-only fixture checks').decode()
    print('Selecting the verified staging client automatically. Leave the Chrome dialog untouched.',flush=True)
    ids=secrets.SystemRandom().sample(range(20,100),2)
    if not vacant(stage,ca,runtime,ids,[]):
        sys.exit('Reserved address unavailable. No browser changes.')
    owners={}
    allowed={str(n) for n in ids}
    before=set(MAIL.glob('*.mail'))
    env={k:v for k,v in os.environ.items() if k.upper() not in ('DEBUG','PWDEBUG','NODE_OPTIONS','NODE_TLS_REJECT_UNAUTHORIZED','SSLKEYLOGFILE')}
    with subprocess.Popen(['node','personal-stage/private-check.mjs',*map(str,ids)],cwd=ROOT/'frontend',
                          env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
        for line in child.stdout:
            fields=line.strip().split()
            if len(fields)==3 and fields[0]=='MAIL' and fields[1] in allowed and fields[2] in ('verify','reset'):
                try:
                    code=receive_new(before,password,'tester-'+fields[1]+'@example.test',fields[2])
                except (MailError,OSError):
                    code='abort'
                child.stdin.write(code+'\n')
                child.stdin.flush()
                del code
            elif len(fields)==3 and fields[0]=='OWNED' and fields[1] in allowed:
                owners[fields[1]]=int(fields[2])
            elif fields==['RESTART']:
                print('Stop the staging launcher with Ctrl+C. In that terminal run python -B .\\scripts\\stage_wsl.py and enter the restricted runtime password privately.',flush=True)
                from tkinter import messagebox
                messagebox.showinfo('Private staging restart','Restart the staging server in its other terminal. '
                                    'Click OK only after entering the runtime password there.')
                for _ in range(90):
                    try:
                        if listener()!=initial:
                            break
                    except SystemExit:
                        pass
                    time.sleep(1)
                else:
                    child.stdin.write('abort\n')
                    child.stdin.flush()
                    continue
                child.stdin.write('resume\n')
                child.stdin.flush()
            elif fields and fields[0] in ('PASS','FAIL','INFO'):
                print(line.strip(),flush=True)
        result=child.wait()
    if not vacant(stage,ca,runtime,ids,list(owners.values())):
        sys.exit('FAIL residual test data. Stop before another run.')
    if result or len(set(owners.values()))!=2:
        sys.exit('FAIL incomplete browser check.')
    print('PASS PostgreSQL cleanup of both accounts, codes, sessions and associated records')
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except MailError as err:
        sys.exit(str(err))
    except Exception:
        sys.exit('Private check stopped. Check the operator kit, Windows and WSL access.')
