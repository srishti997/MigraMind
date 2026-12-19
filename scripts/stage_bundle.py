"""Allowlisted runtime files only. Run after a clean stage build."""
from pathlib import Path
import hashlib
import re
import sys
import tarfile

root = Path(__file__).resolve().parents[1]
assets = root/'frontend/personal-stage/dist'
files = [root/'backend/app'/(name+'.py') for name in (
    'stage_host','personal_stage','staging_auth','stage_policy','auth','security',
    'deployment','models','prospective_models','assistance_defaults')]
files.extend(root/'backend'/name for name in ('requirements-stage.txt','requirements.lock.txt'))
index = assets/'index.html'
html = index.read_text(encoding='utf-8')
refs = re.findall(r'"/assets/([A-Za-z0-9_-]+\.(?:css|js))"',html)
if 'personal-stage-v1' not in html or sorted(Path(f).suffix for f in refs)!=['.css','.js']:
    sys.exit('Unexpected frontend build')
files += [index]+[assets/'assets'/f for f in refs]
for f in files:
    if f.resolve()!=f or not f.is_file():
        sys.exit('Missing or linked file')
    if re.search(rb'PRIVATE KEY-----|postgres(?:ql)?(?:\+psycopg)?://[^/\s]+:[^/\s]+@|VITE_.*?SECRET',f.read_bytes()):
        sys.exit('Unexpected credential marker')
if len(sys.argv)==2:
    out = Path(sys.argv[1]).resolve()
    if out.is_relative_to(root):
        sys.exit('Use a fresh path outside the repository')
    with tarfile.open(out,'x:gz',dereference=True) as tar:
        for f in files:
            tar.add(f,arcname=f.relative_to(root).as_posix(),recursive=False)
    print('Release SHA-256',hashlib.sha256(out.read_bytes()).hexdigest())
print(len(files),'allowlisted staging files verified')
