"""3.0.4 (V.I.E.R.N.E.S., orden de Gonza): V.I.E.R.N.E.S. (Claude) responde con la SUSCRIPCIÓN de Claude de Gonza, sin API paga.

Cómo funciona:
  - Usa el programa oficial Claude Code («claude») instalado en la Lenovo y con la sesión iniciada con la cuenta de Claude de Gonza.
  - La app le pasa SOLO la pregunta actual (igual que a ChatGPT), por la entrada estándar, y lee la respuesta en JSON.
  - Sin herramientas (--tools ""), un solo turno, en una carpeta vacía: Claude no puede leer, escribir ni ejecutar nada en la PC.
  - Entorno filtrado: nunca se pasan ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN, CLAUDE_CODE_OAUTH_TOKEN ni proveedores de nube,
    así Claude Code no puede cobrar por API: usa la sesión de la suscripción o falla.
  - Queda habilitado solo cuando Gonza ejecuta CONECTAR_CLAUDE.bat y la prueba responde (archivo claude304.json en la carpeta de datos).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

MARKER = 'claude304.json'
TIMEOUT = 180
MAX_OUT = 2_000_000
SYSTEM = ('Sos V.I.E.R.N.E.S., asistente personal de Gonza dentro de J.A.R.V.I.S. – V.I.E.R.N.E.S. '
          'Respondé en español rioplatense, claro y breve. No inventes fuentes ni datos. '
          'No tenés herramientas: no digas que ejecutaste, abriste, buscaste ni enviaste nada.')
# Lista PERMITIDA (no una lista negra): nada de claves, tokens ni proxies de proveedores.
ALLOW = {'PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA',
         'PROGRAMFILES', 'PROGRAMFILES(X86)', 'PROGRAMDATA', 'SYSTEMDRIVE', 'COMSPEC', 'PATHEXT', 'HOMEDRIVE', 'HOMEPATH',
         'USERNAME', 'COMPUTERNAME', 'OS', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS', 'LANG', 'LC_ALL',
         'CLAUDE_CODE_GIT_BASH_PATH', 'HTTPS_PROXY', 'HTTP_PROXY', 'NO_PROXY'}
FORBIDDEN = re.compile(r'^(ANTHROPIC_|CLAUDE_CODE_OAUTH|CLAUDE_CODE_USE_|AWS_|GOOGLE_|VERTEX|BEDROCK|AZURE_)', re.I)


def clean_env(env=None):
    src = os.environ if env is None else env
    out = {k: v for k, v in src.items() if k.upper() in ALLOW and not FORBIDDEN.match(k)}
    out.update(DISABLE_AUTOUPDATER='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1', PYTHONIOENCODING='utf-8')
    return out


def find_cli(env=None):
    env = os.environ if env is None else env
    p = shutil.which('claude', path=env.get('PATH'))
    if p: return p
    home = env.get('USERPROFILE') or env.get('HOME') or str(Path.home())
    for c in (Path(home) / '.local' / 'bin' / 'claude.exe', Path(home) / '.local' / 'bin' / 'claude',
              Path(env.get('APPDATA', home)) / 'npm' / 'claude.cmd'):
        if c.is_file(): return str(c)
    return None


class ClaudePlan:
    """Proveedor «viernes» por la suscripción. run= permite probarlo sin el programa real."""
    def __init__(self, data, env=None, run=None):
        self.data = Path(data) if data else None; self.env = os.environ if env is None else env
        self.run = run or subprocess.run

    def marker(self):
        return self.data / MARKER if self.data else None

    def config(self):
        m = self.marker()
        try:
            c = json.loads(m.read_text(encoding='utf-8')) if m and m.is_file() else {}
            return c if isinstance(c, dict) else {}
        except (OSError, ValueError):
            return {}

    def cli(self):
        c = self.config().get('cli')
        if isinstance(c, str) and c and Path(c).is_file(): return c
        return find_cli(self.env)

    def ready(self):
        return self.config().get('enabled') is True and self.cli() is not None

    def command(self, cli):
        cmd = [cli, '-p', '--output-format', 'json', '--max-turns', '1', '--tools', '', '--strict-mcp-config',
               '--system-prompt', SYSTEM]
        model = self.env.get('JV_CLAUDE_MODEL', '')
        if re.fullmatch(r'[A-Za-z0-9._-]{1,60}', model or ''): cmd += ['--model', model]
        return cmd

    def ask(self, q):
        from server import ProviderError
        cli = self.cli()
        if not cli: raise ProviderError('Claude Code no está instalado o no se encontró.')
        if not isinstance(q, str) or not q.strip(): raise ProviderError('Pregunta vacía.')
        # Carpeta vacía: sin CLAUDE.md ni archivos del proyecto. En Windows el borrado puede fallar si algo la retiene: no importa.
        cwd = tempfile.mkdtemp(prefix='jv-claude-')
        try:
            r = self.run(self.command(cli), input=q, text=True, encoding='utf-8', errors='replace', capture_output=True,
                         timeout=TIMEOUT, env=clean_env(self.env), cwd=cwd)
        except subprocess.TimeoutExpired:
            raise ProviderError('Claude tardó demasiado en responder.') from None
        except OSError:
            raise ProviderError('No se pudo abrir Claude Code.') from None
        finally:
            shutil.rmtree(cwd, ignore_errors=True)
        out = (r.stdout or '')
        data = None
        if len(out) <= MAX_OUT and out.strip():
            for cand in (out.strip(), out.strip().splitlines()[-1]):  # JSON entero, o la última línea si antes hubo avisos
                try:
                    data = json.loads(cand); break
                except ValueError:
                    continue
        if not isinstance(data, dict):
            raise ProviderError(explain(r.stderr or out, r.returncode))
        text = data.get('result')
        if data.get('is_error') is True or r.returncode != 0 or not isinstance(text, str) or not text.strip():
            raise ProviderError(explain(text if isinstance(text, str) else (r.stderr or ''), r.returncode))
        u = data.get('usage'); usage = {k: v for k, v in u.items() if type(v) is int} if isinstance(u, dict) else {}
        return text.strip(), usage


def explain(msg, code):
    m = (msg or '').lower()
    if re.search(r'log ?in|auth|credential|unauthori[sz]ed|401|/login', m): return 'Claude no tiene la sesión iniciada. Ejecutá CONECTAR_CLAUDE.bat.'
    if re.search(r'rate|limit|usage|quota|429|overload', m): return 'Se alcanzó el límite de uso de tu plan de Claude por ahora. Probá más tarde.'
    if re.search(r'network|connect|enotfound|econn|timed? ?out|dns', m): return 'Claude no pudo conectarse a internet.'
    return f'Claude no respondió (código {code}).'


def enable(data, env=None, run=None, verbose=True):
    """Lo llama CONECTAR_CLAUDE.bat: prueba una consulta real y recién ahí habilita la ruta."""
    env = os.environ if env is None else env
    cli = find_cli(env)
    if not cli:
        if verbose: print('No encontré Claude Code. Instalalo con CONECTAR_CLAUDE.bat y volvé a intentar.')
        return False
    data = Path(data); data.mkdir(parents=True, exist_ok=True)
    tmp = ClaudePlan(None, env, run)
    tmp.cli = lambda: cli
    try:
        text, _ = tmp.ask('Respondé solamente con la palabra: LISTO')
    except Exception as e:
        if verbose: print('La prueba con Claude falló:', str(e) or e.__class__.__name__)
        return False
    from secure109 import atomic
    atomic(data / MARKER, json.dumps({'enabled': True, 'cli': cli, 'since': time.strftime('%Y-%m-%d %H:%M')}).encode())
    if verbose: print('Claude respondió:', text[:80]); print('V.I.E.R.N.E.S. quedó conectada con tu plan de Claude. Abrí J.A.R.V.I.S. – V.I.E.R.N.E.S. normalmente.')
    return True


def disable(data):
    m = Path(data) / MARKER
    try: m.unlink()
    except FileNotFoundError: pass
    print('V.I.E.R.N.E.S. desconectada de Claude. La sesión de Claude Code sigue en la PC: cerrala con «claude» y /logout si querés.')


if __name__ == '__main__':
    from server import DATA_VERSION
    data = Path(os.getenv('LOCALAPPDATA', str(Path.home()))) / 'JarvisViernes' / DATA_VERSION
    if '--buscar' in sys.argv: print(find_cli() or ''); raise SystemExit(0 if find_cli() else 1)
    if '--desconectar' in sys.argv: disable(data); raise SystemExit(0)
    raise SystemExit(0 if enable(data) else 1)
