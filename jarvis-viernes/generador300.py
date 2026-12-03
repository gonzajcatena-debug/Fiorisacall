"""Explicit offline cached-model worker; no persistent unencrypted memory."""
import json,sys,os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
from generativo012 import HFBackend
if __name__=='__main__':
    q=sys.stdin.read(4001)
    if not q.strip() or len(q)>4000:raise SystemExit(2)
    backend=HFBackend(sys.argv[1],allow_download=False,max_new=192,max_time=60)
    print(json.dumps({'text':backend.generate(q)},ensure_ascii=False))
