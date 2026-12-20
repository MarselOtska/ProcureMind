"""Small single-host access profile. Only explicitly configured identities are accepted."""
from contextvars import ContextVar
from pathlib import Path
import base64,os,hashlib,hmac,json,re,secrets
principal=ContextVar('principal',default=('local','demo','reviewer'))
def identify(header):
    path=os.getenv('PM_USERS')
    if not path:
        return None if os.getenv('VCAP_APPLICATION') or os.getenv('PM_REQUIRE_AUTH') else ('local','demo','reviewer')
    if not header.startswith('Basic '):return None
    try:
        user,password=base64.b64decode(header[6:],validate=True).decode().split(':',1)
        entry=json.loads(Path(path).read_text())[user]
        expected=hashlib.scrypt(password.encode(),salt=bytes.fromhex(entry['salt']),n=16384,r=8,p=1).hex()
        if not hmac.compare_digest(expected,entry['hash']):return None
        if entry['role'] not in ('analyst','reviewer') or not re.fullmatch('[a-zA-Z0-9_-]{1,32}',entry['org']):return None
        return (user,entry['org'],entry['role'])
    except (ValueError,KeyError,OSError,TypeError):return None
def create(password,org,role):
    salt=secrets.token_bytes(16)
    return dict(salt=salt.hex(),hash=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1).hex(),role=role,org=org)
if __name__=='__main__':
    import getpass,sys
    user,org,role=sys.argv[1:]
    if role not in ('analyst','reviewer') or not re.fullmatch('[A-Za-z0-9_-]{1,32}',org):raise SystemExit('Invalid role or organization')
    password=getpass.getpass('New password (minimum 14 characters): ')
    if len(password)<14:raise SystemExit('Password too short')
    path=Path('.private/users.json')
    path.parent.mkdir(exist_ok=True,mode=0o700)
    users=json.loads(path.read_text()) if path.exists() else {}
    users[user]=create(password,org,role)
    path.write_text(json.dumps(users));path.chmod(0o600)
