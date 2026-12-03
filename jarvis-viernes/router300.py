"""Private 3.0.0 candidate router. No new paid or model-download calls by default.
Legacy ChatGPT session is reused only if authorized. Anthropic is opt-in;
generation uses cached weights or an explicitly authorized encrypted Colab mailbox; no public tunnel or automatic download.
"""
import os, re, time, threading, json, sys, subprocess, sqlite3, unicodedata
from pathlib import Path

NAMES={'chatgpt':'ChatGPT','viernes':'V.I.E.R.N.E.S.','own':'J.A.R.V.I.S. – V.I.E.R.N.E.S.'}
MODES={'auto','chatgpt','viernes','own'}
BASE=Path(__file__).resolve().parent
_UNSET=object()
# Audit builds cannot incur Anthropic charges, even if inherited env is contaminated.
# A future explicitly approved release must implement an owner-consent gate before enabling.
PAID_PRODUCTION_ENABLED=False

def clean_text(text):
    return ''.join(c for c in text if c in '\n\t' or unicodedata.category(c) not in ('Cc','Cs'))[:16000]

def worker_environment():
    # Explicit allowlist, not a suffix blacklist. No provider secrets/proxy config.
    allow={'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA','SYSTEMDRIVE','COMSPEC','PATHEXT','LD_LIBRARY_PATH','CUDA_PATH','CUDA_VISIBLE_DEVICES'}
    env={k:v for k,v in os.environ.items() if k.upper() in allow}
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',PYTHONIOENCODING='utf-8')
    return env

def category(q):
    if re.search(r'program|c[oó]digo|\bcode\b|python|javascript|debug|arquitect|architect|software|funci[oó]n|\bfunction\b',q,re.I): return 'codigo'
    if re.search(r'analiz|analy[sz]|compar|revis|review|evalu|investig|razon|reason|demostr',q,re.I): return 'analisis'
    if re.search(r'redact|escrib|traduc|translat|resum|summari[sz]|\bwrite\b|mensaje|message|mail',q,re.I): return 'texto'
    return 'general'

def select(candidates, cat, records):
    # Cold-start preference, NOT a benchmark or claim of superiority.
    order=['own','chatgpt','viernes'] if cat=='general' else ['chatgpt','own','viernes']
    rated={k:[] for k in candidates}
    for r in records:
        p=r.get('route300_used')
        if p in rated and r.get('route300_category')==cat and r.get('route300_kind')=='model' and not r.get('demo') and r.get('status')=='done' and type(r.get('route300_rating')) is int and r['route300_rating'] in (1,-1):
            rated[p].append(r)
    eligible=[k for k in candidates if len(rated[k])>=3]
    if len(eligible)>=2:
        def score(k):
            rs=rated[k]; positive=sum(r['route300_rating']==1 for r in rs)
            # Smoothed human ratings; latency is a tie-breaker, not quality evidence.
            latency=sorted(r.get('timing',{}).get('provider_ms',10**9) for r in rs)
            return ((positive+1)/(len(rs)+2),-latency[len(rs)//2],-order.index(k))
        return max(eligible,key=score),'Valoraciones tuyas en esta categoría (mínimo 3 por modelo comparado).'
    return next(k for k in order if k in candidates),'Preferencia inicial por tipo de tarea y disponibilidad; faltan valoraciones comparables.'

class Router:
    def __init__(self,bridge,env=None,worker=None,anthropic=None,claude=None):
        self.b=bridge; self.env=os.environ if env is None else env
        self._claude=claude  # 3.0.4: V.I.E.R.N.E.S. por la suscripción de Claude (claude304.py)
        self.worker=worker or self.local_generate; self.anthropic=anthropic or self.ask_anthropic
        self._injected_anthropic=anthropic is not None
        self.state_lock=threading.Lock();self.active=None;self.active_turn=None;self.verified=set();self.failed=set()
    def local_path(self):
        raw=self.env.get('JV_LOCAL_MODEL_DIR','')
        if self.env.get('JV_ENABLE_LOCAL_GENERATION')!='SI' or not raw:return None
        p=Path(raw).expanduser()
        # Directory explicitly chosen by owner; no model ID or download.
        if not p.is_dir() or not (p/'config.json').is_file():return None
        if not any(p.glob('*.safetensors')):return None
        return p.resolve()
    def colab_client(self):
        if self.env.get('JV_ENABLE_COLAB')!='SI':return None
        folder=self.env.get('JV_COLAB_DIR');key=self.env.get('JV_COLAB_KEY')
        if not folder or not key or not Path(folder).is_dir():return None
        try:
            from colab300 import Client
            return Client(folder,key.encode())
        except (ValueError,TypeError):return None
    def own_binding(self):
        # Capture the selected endpoint once; never switch after selection.
        c=self.colab_client()
        worker=c.worker() if c else None
        if worker:return ('colab',c,worker)
        p=self.local_path()
        return ('local',p,None) if p else None
    def own_ready(self):
        return self.own_binding() is not None
    def paid_ready(self):
        return (PAID_PRODUCTION_ENABLED or self._injected_anthropic) and self.env.get('JV_ALLOW_PAID_ANTHROPIC')=='SI' and bool(self.env.get('ANTHROPIC_API_KEY') and self.env.get('ANTHROPIC_MODEL'))
    def claude_plan(self):
        # 3.0.4: sin costo extra; se habilita con CONECTAR_CLAUDE.bat (claude304.json en la carpeta de datos).
        if self._claude is not None:return self._claude
        from server import LocalStore
        data=getattr(self.b,'data_dir',None) or (Path(self.b.store.path).parent if isinstance(self.b.store,LocalStore) else None)
        if data is None:return None
        from claude304 import ClaudePlan
        return ClaudePlan(data,self.env)
    def claude_ready(self):
        try:
            c=self.claude_plan();return bool(c and c.ready())
        except Exception:return False
    def paid_marker(self):
        return Path(self.b.store.path).parent/'anthropic300-day.json'
    def paid_used(self):
        from server import now
        try:
            p=self.paid_marker()
            if not p.exists():return False
            value=json.loads(p.read_text(encoding='utf-8')).get('utc_day')
            if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):return True
            return value>=now()[:10]  # Future/corrupt clock marker fails closed.
        except (OSError,ValueError,AttributeError):return True  # fail closed
    def reserve_paid(self):
        from server import now,ProviderError
        from secure109 import atomic
        # SQLite serializes the read + durable marker across processes, not just threads.
        # Retain the legacy marker across upgrades and history deletion. Do not refund on failure.
        db=None
        try:
            db=sqlite3.connect(str(self.paid_marker().with_suffix('.lock.sqlite')),timeout=5,isolation_level=None)
            db.execute('BEGIN IMMEDIATE')
            if self.paid_used():raise ProviderError('Límite diario de Anthropic alcanzado.')
            atomic(self.paid_marker(),json.dumps({'utc_day':now()[:10]}).encode())
            db.execute('COMMIT')
        except (OSError,sqlite3.Error):
            raise ProviderError('No se pudo reservar el cupo de forma segura.') from None
        finally:
            if db is not None:db.close()
    def availability(self,own_binding=_UNSET):
        b=self.b; real=not b.providers.demo
        # Never enable this route in the old multi-API or cloud mode.
        plan=real and getattr(b.providers,'single_agent',False)
        from server import LocalStore
        local=isinstance(b.store,LocalStore) and plan
        return {'chatgpt':bool(plan and b.chatgpt_connected() and b.providers.ready()),'viernes':bool(local and (self.claude_ready() or (self.paid_ready() and not self.paid_used()))),'own':bool(real and local and (self.own_ready() if own_binding is _UNSET else own_binding is not None))}
    def statuses(self):
        a=self.availability()
        with self.state_lock:active=self.active;verified=set(self.verified);failed=set(self.failed)
        return {k:{'state':('processing' if k==active else 'available' if a[k] and k in verified and k not in failed else 'configured' if a[k] else 'disconnected'),'name':name,'last_failure':k in failed} for k,name in NAMES.items()}
    def local_generate(self,q,binding=_UNSET):
        if binding is _UNSET:binding=self.own_binding()
        if binding is None:raise RuntimeError('Modelo no disponible.')
        kind,endpoint,worker=binding
        if kind=='colab':return endpoint.generate(q,expected_worker=worker),{}
        try:
            r=subprocess.run([sys.executable,str(BASE/'generador300.py'),str(endpoint)],input=q,text=True,encoding='utf-8',capture_output=True,timeout=120,env=worker_environment(),check=True)
            text=json.loads(r.stdout)['text']
            if not isinstance(text,str) or not text.strip():raise ValueError()
            return clean_text(text),{}
        except (subprocess.SubprocessError,OSError,ValueError,KeyError,TypeError):
            raise RuntimeError('No se completó la generación local.') from None
    def ask_anthropic(self,q):
        from server import ProviderError
        from urllib import request
        if not PAID_PRODUCTION_ENABLED or not self.paid_ready():raise ProviderError('Anthropic deshabilitado en esta candidata.')
        class NoRedirect(request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        payload={'model':self.env['ANTHROPIC_MODEL'],'system':'Respondé en español. No inventes fuentes ni afirmes ejecutar acciones.','messages':[{'role':'user','content':q}],'max_tokens':600}
        req=request.Request('https://api.anthropic.com/v1/messages',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','x-api-key':self.env['ANTHROPIC_API_KEY'],'anthropic-version':'2023-06-01'},method='POST')
        with request.build_opener(NoRedirect()).open(req,timeout=45) as response:
            raw=response.read(1000001)
        if len(raw)>1000000:raise ProviderError('Respuesta excede el límite.')
        r=json.loads(raw)
        text='\n'.join(c.get('text','') for c in r.get('content',[]) if c.get('type')=='text')
        usage={k:v for k,v in (r.get('usage') or {}).items() if type(v) is int}
        return text,usage
    def rate(self,data):
        from server import Invalid
        if not isinstance(data,dict) or type(data.get('rating')) is not int or data['rating'] not in (1,-1) or not isinstance(data.get('id'),str):raise Invalid('Valoración inválida.')
        b=self.b
        if not b.lock.acquire(False):raise Invalid('Esperá a que termine la consulta.')
        try:
            r=b.store.get(data['id'])
            if not r or r.get('route300_kind')!='model' or r.get('status')!='done' or r.get('demo'):raise Invalid('Esta respuesta no admite valoración.')
            r['route300_rating']=data['rating'];b.store.put(r);return {'ok':True,'rating':data['rating']}
        finally:b.lock.release()
    def run(self,data):
        from server import Invalid,ProviderError,validate,now,J,V,MEM,LocalStore
        if not isinstance(data,dict):raise Invalid('Formato inválido.')
        b=self.b; mode=data.get('route300')
        if not isinstance(mode,str) or mode not in MODES:raise Invalid('Modo de IA inválido.')
        q,target,collab,ident=validate(data);output=data.get('output','both');local_only=data.get('local_only',False)
        if output not in ('pc','phone','both') or type(local_only) is not bool:raise Invalid('Modalidad inválida.')
        if collab:raise Invalid('La selección de IA no admite colaboración simultánea.')
        if local_only and mode in ('chatgpt','viernes'):raise Invalid('Desactivá Solo memoria para permitir esa consulta externa.')
        if not b.lock.acquire(False):raise Invalid('Hay una consulta en curso.')
        try:
            def checked_existing(old):
                if not old or (old.get('question'),old.get('route300'),old.get('output'),old.get('local_only'),old.get('target'),old.get('collaborate'))!=(q,mode,output,local_only,target,False):raise Invalid('Identificador ya utilizado.')
                return old
            old=b.store.get(ident)
            if old:return checked_existing(old)
            rec={'id':ident,'created':now(),'question':q,'target':target,'collaborate':False,'output':output,'local_only':local_only,'route300':mode,'route300_category':category(q),'demo':False,'status':'running','events':[],'answer':None,'error':None,'source':'core_local'}
            if not b.store.create(rec):return checked_existing(b.store.get(ident))
            start=time.monotonic(); local_ms=0; used=None
            try:
                parts,rest=b.local_answer(q) if mode in ('auto','own') else ([],q)
                local_ms=round((time.monotonic()-start)*1000)
                prefix='\n\n'.join(p['answer'] for p in parts)
                if not rest:
                    rec.update(answer=prefix,origin=parts[0]['origin'] if len(parts)==1 else MEM,route300_used='own',route300_kind='memory',route300_reason='Respuesta de memoria o herramienta local; no inferencia generativa.')
                    act=next((x['action'] for x in parts if x.get('action')),None)
                    if act:rec['core_action']=act
                else:
                    if b.core and mode in ('auto','own'):b.core.note_unknown(rest)
                    binding=self.own_binding() if not local_only and mode in ('auto','own') else None
                    a=self.availability(binding)
                    if local_only:a={k:False for k in a}  # Solo memoria significa no inferencia.
                    candidates=[k for k,v in a.items() if v and (mode=='auto' or k==mode)]
                    # Optional future paid routing requires a distinct, explicit authorization.
                    if mode=='auto' and self.env.get('JV_ALLOW_PAID_AUTO')!='SI' and 'viernes' in candidates and not self.claude_ready():candidates.remove('viernes')
                    if not candidates:
                        rec.update(answer=(prefix+'\n\n' if prefix else '')+'No tengo una respuesta aprobada para lo que falta y el modelo solicitado no está disponible o autorizado. No envié la consulta a otra IA.',origin=NAMES['own']+' · abstención',route300_kind='abstention',route300_reason='Sin proveedor elegible.')
                    else:
                        used,reason=select(candidates,rec['route300_category'],b.store.recent(100)) if mode=='auto' else (mode,'Selección manual del usuario.')
                        rec.update(route300_used=used,route300_kind='model',route300_reason=reason,origin=NAMES[used],source='router300')
                        who=V if used=='viernes' else J
                        rec['events'].append({'from':'SISTEMA','to':who,'kind':'request','text':reason,'time':now(),'usage':{}});b.store.put(rec)
                        with self.state_lock:self.active=used;self.active_turn=ident
                        t=time.monotonic()
                        if used=='chatgpt':
                            # Only the current query crosses provider boundaries, no historic or imported private data.
                            ctx={'question':rest,'history':[]}
                            def delta(text):
                                with self.state_lock,b.partial_lock:
                                    if self.active_turn!=ident or self.active!='chatgpt':return
                                    if b.partial is None:b.partial={'id':ident,'text':'','output':output,'agent':J,'first_ms':round((time.monotonic()-t)*1000)}
                                    if b.partial['id']==ident:b.partial['text']=clean_text(b.partial['text']+text)
                            if hasattr(b.providers,'ask_stream'):answer,usage=b.providers.ask_stream(J,'direct',ctx,delta)
                            else:answer,usage=b.providers.ask(J,'direct',ctx)
                        elif used=='viernes':
                            if self.claude_ready():answer,usage=self.claude_plan().ask(rest)  # 3.0.4: suscripción, sin API paga
                            else:
                                self.reserve_paid()
                                answer,usage=self.anthropic(rest)
                        else:
                            if self.worker==self.local_generate:answer,usage=self.local_generate(rest,binding)
                            else:answer,usage=self.worker(rest)
                        if not isinstance(answer,str) or not answer.strip():raise ProviderError('Respuesta vacía.')
                        answer=clean_text(answer).strip()
                        if not answer:raise ProviderError('Respuesta vacía.')
                        with self.state_lock:self.verified.add(used);self.failed.discard(used)
                        rec['answer']=(prefix+'\n\n' if prefix else '')+answer
                        with b.partial_lock:first_ms=b.partial.get('first_ms') if b.partial and b.partial.get('id')==ident else None
                        rec['timing']={'provider_ms':round((time.monotonic()-t)*1000),'first_text_ms':first_ms,'local_ms':local_ms}
                        rec['events'].append({'from':who,'to':'USUARIO','kind':'answer','text':answer,'time':now(),'usage':usage})
                        if used=='own':rec['origin']+=' · generación experimental no verificada'
                        if used=='chatgpt' and mode=='auto' and b.saved:
                            res=b.saved.save(rest,answer);rec['memory_save']=res
                            if res.get('saved'):b.last_saved=res['key']
                rec['status']='done'
                if not rec['events']:rec['events']=[{'from':rec['origin'],'to':'USUARIO','kind':'answer','text':rec['answer'],'time':now(),'usage':{}}]
            except Exception as e:
                # 3.0.4: con Claude se dice el motivo (sin sesión, límite del plan, sin internet); son textos fijos de claude304.explain.
                why=str(e) if used=='viernes' and e.__class__.__name__=='ProviderError' and str(e) else ''
                rec.update(status='error',answer=None,error='No se completó la consulta. '+(why+' ' if why else '')+'No se reintentó ni se cambió de proveedor automáticamente.')
                with self.state_lock:
                    if used:self.failed.add(used)
            finally:
                rec.setdefault('timing',{'provider_ms':round((time.monotonic()-start)*1000),'first_text_ms':None,'local_ms':local_ms})
                with self.state_lock,b.partial_lock:
                    self.active=None;self.active_turn=None
                    if b.partial and b.partial.get('id')==ident:b.partial=None
                b.store.put(rec)
            return rec
        finally:b.lock.release()
