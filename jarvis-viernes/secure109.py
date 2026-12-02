"""Local authenticated storage and agent envelopes. No private key is sent to a model."""
import os, json, base64, ctypes, secrets, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ed25519,x25519
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

def b64(b): return base64.urlsafe_b64encode(b).decode()
def un64(s): return base64.urlsafe_b64decode(s)
def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def atomic(p,b):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def dpapi(data,decrypt=False):
    if os.name!='nt': raise RuntimeError('DPAPI sólo Windows')
    class Blob(ctypes.Structure): _fields_=[('cbData',ctypes.c_ulong),('pbData',ctypes.POINTER(ctypes.c_ubyte))]
    buf=ctypes.create_string_buffer(data);src=Blob(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte)));dst=Blob()
    crypt=ctypes.windll.crypt32;fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(dst)): raise ctypes.WinError()
    try:return ctypes.string_at(dst.pbData,dst.cbData)
    finally:
        free=ctypes.windll.kernel32.LocalFree;free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p;free(ctypes.cast(dst.pbData,ctypes.c_void_p))
class Vault:
    def __init__(self,key): self.key=key;self.aes=AESGCM(key)
    @classmethod
    def windows(cls,path):
        p=Path(path)
        if os.name!='nt': raise RuntimeError('El lanzador seguro necesita Windows; tests usan claves efímeras.')
        if not p.exists():atomic(p,dpapi(secrets.token_bytes(32)))
        return cls(dpapi(p.read_bytes(),True))
    def seal(self,data,aad):
        n=secrets.token_bytes(12);return 'jv1:'+b64(n+self.aes.encrypt(n,data,aad))
    def open(self,value,aad):
        if not value.startswith('jv1:'):raise ValueError('Registro no cifrado')
        b=un64(value[4:]);return self.aes.decrypt(b[:12],b[12:],aad)
    def backup(self,data,password):
        if len(password)<16:raise ValueError('Frase de recuperación de al menos 16 caracteres')
        salt=secrets.token_bytes(16);key=Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password.encode());return canon({'salt':b64(salt),'body':Vault(key).seal(data,b'jv-backup-v1')})
    @staticmethod
    def restore(blob,password):
        x=json.loads(blob);key=Scrypt(salt=un64(x['salt']),length=32,n=2**15,r=8,p=1).derive(password.encode());return Vault(key).open(x['body'],b'jv-backup-v1')
def raw_private(k):return k.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption())
def raw_public(k):return k.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
class Identity:
    def __init__(self,sign=None,exchange=None):self.sign=sign or ed25519.Ed25519PrivateKey.generate();self.exchange=exchange or x25519.X25519PrivateKey.generate()
    @classmethod
    def load(cls,path,vault,name):
        p=Path(path);aad=('identity:'+name).encode()
        if not p.exists():
            i=cls();atomic(p,vault.seal(raw_private(i.sign)+raw_private(i.exchange),aad).encode());return i
        b=vault.open(p.read_text(),aad);return cls(ed25519.Ed25519PrivateKey.from_private_bytes(b[:32]),x25519.X25519PrivateKey.from_private_bytes(b[32:]))
    def envelope(self,sender,recipient,peer,content):
        ephemeral=x25519.X25519PrivateKey.generate();header={'v':1,'from':sender,'to':recipient,'id':secrets.token_hex(16),'ephemeral':b64(raw_public(ephemeral))};aad=canon(header)
        key=HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=aad).derive(ephemeral.exchange(peer.exchange.public_key()));msg={'header':header,'body':Vault(key).seal(content,aad)};msg['signature']=b64(self.sign.sign(canon(msg)));return msg
    def receive(self,msg,sender,recipient,peer,seen):
        h=msg['header'];body={'header':h,'body':msg['body']};peer.sign.public_key().verify(un64(msg['signature']),canon(body))
        if h['v']!=1 or h['from']!=sender or h['to']!=recipient or h['id'] in seen:raise ValueError('Destinatario o repetición inválidos')
        aad=canon(h);key=HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=aad).derive(self.exchange.exchange(x25519.X25519PublicKey.from_public_bytes(un64(h['ephemeral']))));out=Vault(key).open(msg['body'],aad);seen.add(h['id']);return out
