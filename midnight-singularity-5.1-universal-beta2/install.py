#!/usr/bin/env python3
"""Midnight Singularity 5.1 beta — portable MangoWC rice installer."""
import argparse, colorsys, fcntl, json, math, os, random, re, shutil, signal, subprocess, sys, time, shlex
from datetime import datetime
from pathlib import Path

VERSION='5.1-beta2'
COMMON=['waybar','foot','fastfetch','swaybg','fuzzel','wlr-randr','thunar','wl-clipboard','grim','slurp','swaylock','cava','cmatrix','wf-recorder','xdg-user-dirs','mpvpaper']
# Names are repository candidates, not a promise that a specific release has them.
DISTROS={
 'dnf': {'mango':['mango','mangowc','mangowm'],'python':['python3-pillow','python3-gobject','python3-cairo','gtk3','gtk-layer-shell'], 'extras':['SwayNotificationCenter','wdisplays','libnotify','xkeyboard-config','ffmpeg-free']},
 'pacman': {'mango':['mangowm','mangowc'],'python':['python-pillow','python-gobject','python-cairo','gtk3','gtk-layer-shell'], 'extras':['swaync','wdisplays','libnotify','xkeyboard-config','ffmpeg']},
 'apt': {'mango':['mangowm','mangowc'],'python':['python3-pil','python3-gi','python3-gi-cairo','python3-cairo','gir1.2-gtk-3.0','gir1.2-gtklayershell-0.1'], 'extras':['sway-notification-center','wdisplays','libnotify-bin','xkb-data','ffmpeg']},
 'zypper': {'mango':['mangowm','mangowc'],'python':['python3-Pillow','python3-gobject','python3-gobject-cairo','python3-cairo','typelib-1_0-Gtk-3_0','typelib-1_0-GtkLayerShell-0_1'], 'extras':['swaynotificationcenter','wdisplays','libnotify-tools','xkeyboard-config','ffmpeg']},
}

def stage(n,text):
    prefix=f'[{n}/5]'
    if sys.stdout.isatty() and 'NO_COLOR' not in os.environ: prefix='\033[1;36m'+prefix+'\033[0m'
    print(f'\n{prefix} {text}',flush=True)

def banner():
    art=r"""
   __  __ ___ ____  _   _ ___ ____ _   _ _____
  |  \/  |_ _|  _ \| \ | |_ _/ ___| | | |_   _|
  | |\/| || || | | |  \| || | |  _| |_| | | |
  | |  | || || |_| | |\  || | |_| |  _  | | |
  |_|  |_|___|____/|_| \_|___\____|_| |_| |_|

       S I N G U L A R I T Y
       5.1 BETA 2 / SMOOTH CAROUSEL
       Designed by Rafa // MangoWC
"""
    print(('\033[1;36m'+art+'\033[0m') if sys.stdout.isatty() and 'NO_COLOR' not in os.environ else art,flush=True)

def os_info():
    data={}
    for line in Path('/etc/os-release').read_text().splitlines():
        if '=' in line and not line.startswith('#'):
            key,value=line.split('=',1); data[key]=value.strip('"\'')
    return data

def detect_manager(info):
    family=set((info.get('ID','')+' '+info.get('ID_LIKE','')).lower().split())
    if family & {'fedora','rhel','nobara','centos','rocky','almalinux'}: return 'dnf'
    if family & {'arch','archlinux','manjaro','cachyos','endeavouros','garuda'}: return 'pacman'
    if family & {'debian','ubuntu','linuxmint','pop','zorin','kali'}: return 'apt'
    if family & {'suse','opensuse','opensuse-tumbleweed','opensuse-leap','sles'}: return 'zypper'
    return None

def system_install(manager,packages):
    if not packages: return
    cmds={'dnf':['dnf','install'],'pacman':['pacman','-S','--needed'],'apt':['apt-get','install'],'zypper':['zypper','install']}
    cmd=['sudo',*cmds[manager],*packages]
    print('> '+shlex.join(cmd),flush=True)
    subprocess.run(cmd,check=True)

def package_available(manager,pkg):
    cmd={'dnf':['dnf','-q','list','--available',pkg], 'pacman':['pacman','-Si',pkg], 'apt':['apt-cache','show',pkg], 'zypper':['zypper','--non-interactive','search','--match-exact','--type','package',pkg]}[manager]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
        if r.returncode!=0: return False
        if manager=='apt': return bool(re.search(r'^Package: '+re.escape(pkg)+r'$',r.stdout,re.M))
        if manager=='zypper': return bool(re.search(r'\|\s*'+re.escape(pkg)+r'\s*\|',r.stdout))
        return bool(r.stdout.strip())
    except (OSError,subprocess.TimeoutExpired): return False

def package_installed(manager,pkg):
    cmd={'dnf':['rpm','-q',pkg],'zypper':['rpm','-q',pkg], 'pacman':['pacman','-Q',pkg], 'apt':['dpkg-query','-W','-f=${Status}',pkg]}[manager]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
        return r.returncode==0 and (manager!='apt' or r.stdout.strip()=='install ok installed')
    except (OSError,subprocess.TimeoutExpired): return False

def find_encoder():
    if not shutil.which('ffmpeg'): return None
    for encoder in ('libx264','libopenh264'):
        try:
            result=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i','color=s=128x128:r=30','-frames:v','1','-pix_fmt','yuv420p','-c:v',encoder,'-f','null','-'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
            if result.returncode==0: return encoder
        except (OSError,subprocess.TimeoutExpired): pass
    return None

SKI_VERSION='0.7.11'
SKI_ASSETS={
 'dnf':('ski-0.7.11-1.x86_64.rpm','a9d807a17da2875c38492965f9bd63dae239198b0b40ea21e11a45ff7119f066'),
 'zypper':('ski-0.7.11-1.x86_64.rpm','a9d807a17da2875c38492965f9bd63dae239198b0b40ea21e11a45ff7119f066'),
 'apt':('ski_0.7.11_amd64.deb','5aa8e0f003ae284eba2ac04f645b855cb83c026a1e13fef6a1f32dab26057ea5'),
}

def ski_available():
    exe=shutil.which('ski')
    if not exe: return False
    if shutil.which('rpm'):
        r=subprocess.run(['rpm','-q','--qf','%{SUMMARY}','ski'],capture_output=True,text=True)
        if r.returncode==0 and 'simulator' in r.stdout.lower(): return False
    return True

def ensure_ski(manager):
    import platform, hashlib, tempfile, urllib.request
    if ski_available(): return
    if shutil.which('ski') or manager not in SKI_ASSETS or platform.machine()!='x86_64':
        print('Ski não instalado automaticamente nesta plataforma; usando Thunar.'); return
    filename,digest=SKI_ASSETS[manager]
    if not sys.stdin.isatty():
        print('Instalação externa do Ski requer confirmação interativa; usando Thunar.'); return
    if input(f'Baixar Ski {SKI_VERSION} do GitHub oficial (SHA-256 fixado)? [s/N] ').strip().lower() not in ('s','sim','y','yes'): return
    try:
        with tempfile.TemporaryDirectory(prefix='midnight-ski-') as td:
            target=Path(td)/filename
            url=f'https://github.com/ilyamiro/Ski/releases/download/v{SKI_VERSION}/{filename}'
            req=urllib.request.Request(url,headers={'User-Agent':'Midnight-Singularity/5.1'})
            with urllib.request.urlopen(req,timeout=60) as response, target.open('wb') as out:
                shutil.copyfileobj(response,out)
            if hashlib.sha256(target.read_bytes()).hexdigest()!=digest: raise RuntimeError('SHA-256 incorreto; arquivo rejeitado.')
            system_install(manager,[str(target)])
    except (OSError,subprocess.CalledProcessError,RuntimeError) as exc:
        print('Ski opcional indisponível; usando Thunar:',exc,file=sys.stderr)

def ensure_dependencies():
    info=os_info(); manager=detect_manager(info)
    if not manager or not shutil.which(manager):
        sys.exit('Gerenciador não suportado ou indisponível. Instale as dependências manualmente e use --skip-deps.')
    print('Distro:',info.get('PRETTY_NAME',info.get('ID')),'|',manager,flush=True)
    if Path('/run/ostree-booted').exists(): sys.exit('Sistema imutável: instale os pacotes pelo mecanismo da distro e use --skip-deps após reiniciar.')
    if manager=='apt': subprocess.run(['sudo','apt-get','update'],check=True)
    profile=DISTROS[manager]
    if not shutil.which('mango'):
        mango=next((p for p in profile['mango'] if package_installed(manager,p) or package_available(manager,p)),None)
        if not mango: sys.exit('MangoWC indisponível nos repositórios habilitados. Instale uma versão 0.19.8+ da série 0.19 primeiro: https://mangowm.github.io/ — nenhum arquivo do rice alterado.')
        system_install(manager,[mango])
    check_mango()
    missing=[]; unavailable=[]
    for p in dict.fromkeys(COMMON+profile['python']+profile['extras']):
        if package_installed(manager,p): continue
        if package_available(manager,p): missing.append(p)
        else: unavailable.append(p)
    if unavailable: print('Não encontrados nos repositórios (recursos podem ficar indisponíveis): '+', '.join(unavailable),flush=True)
    system_install(manager,missing)
    if manager=='dnf' and not find_encoder() and package_available(manager,'openh264'): system_install(manager,['openh264'])
    if not find_encoder(): print('AVISO: gravação H.264 indisponível até instalar um encoder funcional.')
    if not shutil.which('mpvpaper'): print('AVISO: mpvpaper opcional não encontrado. Wallpapers estáticos continuam disponíveis. Consulte https://github.com/GhostNaN/mpvpaper')
    if not OPT.no_ski: ensure_ski(manager)

def check_mango():
    if not shutil.which('mango'): sys.exit('MangoWC não encontrado no PATH.')
    try:
        r=subprocess.run(['mango','-v'],capture_output=True,text=True,timeout=5)
        version=re.search(r'\b(\d+)\.(\d+)\.(\d+)\b',r.stdout+r.stderr)
    except (OSError,subprocess.TimeoutExpired): version=None
    if not version or tuple(map(int,version.groups()))[:2]!=(0,19) or int(version.group(3))<8:
        if not OPT.allow_unsupported: sys.exit('Versão do MangoWC fora da faixa alvo 0.19.8–0.19.x. Use --allow-unsupported apenas para testes.')
        print('AVISO: versão não verificada do compositor.')

def foot_color_section():
    # Try the actual parser; avoids guessing across releases with renamed sections.
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'foot.ini'
            for section in ('colors-dark','colors.dark','colors'):
                path.write_text(f'[{section}]\nbackground=0b1220\n')
                p=subprocess.run(['foot','--check-config','-c',str(path)],capture_output=True,text=True,timeout=5)
                if p.returncode==0 and 'invalid section' not in (p.stdout+p.stderr).lower(): return section
    except (OSError,subprocess.TimeoutExpired): pass
    return 'colors-dark'

def options(argv):
    parser=argparse.ArgumentParser(description='Midnight Singularity 5.1 beta — MangoWC multi-distro rice')
    parser.add_argument('--install',action='store_true',help='install/update rice (default for downloaded script)')
    parser.add_argument('--skip-deps',action='store_true',help='do not install packages')
    parser.add_argument('--no-ski',action='store_true',help='skip optional Ski download')
    parser.add_argument('--keyboard',metavar='LAYOUT',help='XKB layout, e.g. br, us, de; default preserves existing layout')
    parser.add_argument('--max-refresh',action='store_true',help='opt-in: choose fastest advertised mode at current resolution in MangoWC; existing monitor rules preserved')
    parser.add_argument('--allow-unsupported',action='store_true',help='experimental compositor version override')
    parser.add_argument('--plan',action='store_true',help='show distro and package plan without changes')
    parser.add_argument('--restore',metavar='BACKUP',help='restore user configuration backup')
    return parser.parse_args(argv)

OPT=None
MODES={'--start','--sync','--menu','--launcher','--wallpaper','--settings','--lock','--record-toggle','--record-worker','--record-status','--files'}
if __name__=='__main__' and (len(sys.argv)<2 or sys.argv[1] not in MODES):
    OPT=options(sys.argv[1:]); installed=Path.home()/'.config/mango/midnight/singularity.py'
    if OPT.plan:
        info=os_info(); manager=detect_manager(info)
        print(json.dumps({'distro':info.get('PRETTY_NAME'),'manager':manager,'packages':COMMON+DISTROS[manager]['python']+DISTROS[manager]['extras'] if manager else [],'mango_candidates':DISTROS[manager]['mango'] if manager else []},indent=2)); sys.exit(0)
    if os.geteuid()==0: sys.exit('Execute como usuário normal, sem sudo.')
    if OPT.keyboard and not re.fullmatch(r'[a-zA-Z0-9_-]+',OPT.keyboard): sys.exit('Layout XKB inválido.')
    if not OPT.restore and (OPT.install or Path(__file__).resolve()!=installed.resolve()):
        # Use the distro interpreter so apt/dnf/pacman Python bindings are visible.
        if Path('/usr/bin/python3').exists() and Path(sys.executable).resolve()!=Path('/usr/bin/python3').resolve(): os.execv('/usr/bin/python3',['/usr/bin/python3',str(Path(__file__).resolve()),*sys.argv[1:]])
        banner(); stage(1,'Detectando sistema e verificando dependências...')
        try:
            if not OPT.skip_deps: ensure_dependencies()
            else: check_mango()
        except (OSError,subprocess.CalledProcessError,RuntimeError) as exc: sys.exit('Instalação de dependências interrompida; rice não alterado: '+str(exc))
        sys.argv=[sys.argv[0],'--install']
    elif OPT.restore: sys.argv=[sys.argv[0],'--restore',OPT.restore]
    else: sys.argv=[sys.argv[0],'--settings']
try:
    from PIL import Image, ImageOps, ImageDraw, ImageFilter
except ImportError:
    sys.exit('Pillow ausente. Instale o pacote Python da sua distribuição.')
D = Path.home()/'.config/mango/midnight'
C = D.parent/'config.conf'
SELF = D/'singularity.py'
WALL = D/'wallpaper.png'
STATE = D/'singularity.json'
BAR = D/'waybar.jsonc'
CSS = D/'waybar.css'
PYTHON = '/usr/bin/python3'
FILES = [C, BAR, CSS, D/'foot.ini', D/'fuzzel.ini', D/'start.sh', D/'settings.sh', SELF, STATE, WALL, D/'terminal.sh', D/'wallpaper-folders.json', D/'open.sh', D/'bashrc', D/'cava.conf', D/'lock.sh', D/'screenshot.sh', D/'record.sh']
DEFAULT = {'adaptive':True,'opacity':70,'terminal':72,'radius':18,'gaps':16,'blur':True,'animations':True,'live_wallpaper':None}

def atomic(p, s):
    t = p.with_name(p.name+'.singularity-tmp')
    t.write_text(s); t.replace(p)

def state():
    return DEFAULT | (json.loads(STATE.read_text()) if STATE.exists() else {})

def save(s): atomic(STATE,json.dumps(s,indent=2))
def mix(a,b,t): return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def rgb(c): return '#%02x%02x%02x'%tuple(c)
def rgba(c,a): return f'rgba({c[0]}, {c[1]}, {c[2]}, {a:.2f})'
def palette(s):
    accent=(137,180,250); base=(11,19,36)
    if s['adaptive'] and WALL.exists():
        with Image.open(WALL) as im:
            im=im.convert('RGB'); im.thumbnail((160,160)); q=im.quantize(colors=10)
            raw=q.getpalette(); colors=[(n,tuple(raw[3*i:3*i+3])) for n,i in q.getcolors()]
        dominant=max(colors,key=lambda x:x[0])[1]
        def score(item):
            n,c=item; h,ss,v=colorsys.rgb_to_hsv(*(x/255 for x in c))
            return n**.55 * (.12+ss) * (.2+v)
        chosen=max(colors,key=score)[1]
        h,ss,v=colorsys.rgb_to_hsv(*(x/255 for x in chosen))
        accent=tuple(round(x*255) for x in colorsys.hsv_to_rgb(h,min(.65,ss*.75),.96))
        base=mix((9,12,20),dominant,.16)
    return base,accent,mix(base,accent,.23),mix(accent,(255,255,255),.70)

def setconf(values):
    text=C.read_text()
    for k,v in values.items():
        pattern=rf'(?m)^[ \t]*{re.escape(k)}[ \t]*=.*$'
        text,n=re.subn(pattern,lambda m:f'{k}={v}',text)
        if not n:
            marker='# >>> MIDNIGHT SINGULARITY'
            if marker in text: text=text.replace(marker,f'{k}={v}\n'+marker,1)
            else: text=text.rstrip()+f'\n{k}={v}\n'
    atomic(C,text)

def spawn(args,log=None):
    try:
        if log:
            with open(log,'a') as out: return subprocess.Popen(args,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
        return subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    except OSError as e: print(e,file=sys.stderr)

def processes(name, required=None):
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            if p.stat().st_uid!=os.getuid(): continue
            args=(p/'cmdline').read_bytes().decode(errors='replace').strip('\0').split('\0')
            if not args or Path(args[0]).name!=name: continue
            if required and not all(a in args for a in required): continue
            # Avoid touching another graphical session if the environment is available.
            env=(p/'environ').read_bytes().split(b'\0')
            wd=os.environ.get('WAYLAND_DISPLAY')
            if wd and any(x.startswith(b'WAYLAND_DISPLAY=') for x in env) and ('WAYLAND_DISPLAY='+wd).encode() not in env: continue
            yield int(p.name)
        except (OSError,ValueError): continue

def stop(name,required):
    for pid in list(processes(name,required)):
        try: os.kill(pid,signal.SIGTERM)
        except ProcessLookupError: pass

def restart_bar():
    stop('waybar',['-c',str(BAR)])
    spawn(['waybar','-c',str(BAR),'-s',str(CSS)],D/'waybar.log')

VIDEO_EXTS={'.mp4','.webm','.gif','.mkv','.mov','.m4v'}
LIVE_OPTIONS='no-config no-audio loop-file=inf hwdec=auto-safe panscan=1 title=Midnight-Singularity-Wallpaper'

def is_video(path):
    return Path(path).suffix.lower() in VIDEO_EXTS

def video_frame(path, target, size="1920:1080"):
    # Decode a local video frame; never invoke a shell or pass a remote URL.
    path=Path(path).resolve(strict=True); target=Path(target)
    if not shutil.which('ffmpeg'): raise RuntimeError('FFmpeg necessário para wallpapers animados.')
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(path),'-map','0:v:0','-frames:v','1','-vf',f'scale={size}:force_original_aspect_ratio=decrease','-f','image2',str(target)],check=True,timeout=15,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    with Image.open(target) as im: im.verify()

def carousel_matches(tone, hue):
    if hue is None: return True
    if tone is None: return False
    return tone[1] < .18 if hue == -1 else (tone[1] >= .18 and min(abs(tone[0]-hue),1-abs(tone[0]-hue)) < .105)


def carousel_image(path):
    """Decode once, downscale before quantizing; callers run this off the GTK thread."""
    with Image.open(path) as source:
        source.draft('RGB', (640, 400))
        source.thumbnail((640,400), Image.Resampling.BILINEAR)
        im=ImageOps.exif_transpose(source).convert('RGB')
        im.thumbnail((640,400), Image.Resampling.BILINEAR)
    small=im.copy(); small.thumbnail((36,36), Image.Resampling.BILINEAR)
    q=small.quantize(colors=5); pal=q.getpalette(); _,idx=max(q.getcolors())
    tone=colorsys.rgb_to_hsv(*(x/255 for x in pal[3*idx:3*idx+3]))
    return im,tone


def carousel_ffmpeg(args, cancelled, timeout=15):
    """Limit decoding CPU and cancel stale previews rather than waiting for them."""
    if cancelled(): return False
    proc=subprocess.Popen(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-threads','2','-filter_threads','1',*args],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    deadline=time.monotonic()+timeout
    try:
        while proc.poll() is None:
            if cancelled() or time.monotonic()>=deadline: return False
            time.sleep(.04)
        return proc.returncode==0 and not cancelled()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=.25)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()


def live_source(s=None):
    value=(state() if s is None else s).get('live_wallpaper')
    if isinstance(value,str) and value:
        p=Path(value)
        if p.is_absolute() and p.is_file() and is_video(p): return p
    return None

def stop_wall():
    stop('mpvpaper',['-o',LIVE_OPTIONS]); stop('swaybg',['-i',str(WALL)]); stop('swaybg',['-c','#0b1220'])

def restart_wall():
    stop_wall()
    video=live_source()
    if video and shutil.which('mpvpaper'):
        proc=spawn(['mpvpaper','-p','-o',LIVE_OPTIONS,'ALL',str(video)],D/'live-wallpaper.log')
        if proc:
            try: proc.wait(timeout=.7)
            except subprocess.TimeoutExpired: return True
        print('mpvpaper não iniciou; usando imagem estática. Veja live-wallpaper.log.',file=sys.stderr)
    if WALL.exists(): spawn(['swaybg','-i',str(WALL),'-m','fill'])
    else: spawn(['swaybg','-c','#0b1220'])
    return not bool(video)

def select_wallpaper(path, s=None):
    import tempfile
    p=Path(path).resolve(strict=True)
    s=state() if s is None else dict(s)
    video=is_video(p)
    if video and not shutil.which('mpvpaper'):
        raise RuntimeError('Instale mpvpaper para aplicar vídeos. Imagens estáticas continuam disponíveis.')
    with tempfile.TemporaryDirectory(dir=D,prefix='wallpaper-stage-') as td:
        frame=Path(td)/'frame.png'
        if video: video_frame(p,frame)
        else:
            with Image.open(p) as im: ImageOps.exif_transpose(im).convert('RGB').save(frame,format='PNG')
        frame.replace(WALL)
    s['live_wallpaper']=str(p) if video else None
    apply(s)
    return restart_wall()


def reload_mango():
    try: subprocess.run(['mmsg','dispatch','reload_config'],timeout=3,check=False)
    except (OSError,subprocess.TimeoutExpired): print('Use Super+R para recarregar o Mango.',file=sys.stderr)

def in_mango():
    return bool(os.environ.get('WAYLAND_DISPLAY')) and (
        'mango' in (os.environ.get('XDG_CURRENT_DESKTOP','')+' '+os.environ.get('XDG_SESSION_DESKTOP','')).lower()
        or bool(os.environ.get('MANGO_INSTANCE_SIGNATURE')))

def apply(s,live=True):
    base,accent,edge,fg=palette(s); b,a,e,f=map(rgb,(base,accent,edge,fg)); glass=rgba(base,s['opacity']/100)
    save(s)
    setconf({'blur':int(s['blur']),'blur_layer':int(s['blur']),'blur_params_radius':8,'blur_optimized':0,'blur_params_num_passes':2,'border_radius':s['radius'],'border_px':2,'focus_color':'0x'+a[1:]+'ff','border_color':'0x'+e[1:]+'ff','root_color':'0x'+b[1:]+'ff','gap_outer_horizontal':s['gaps'],'gap_outer_vertical':s['gaps'],'gap_inner_horizontal':max(0,s['gaps']//2),'gap_inner_vertical':max(0,s['gaps']//2),'animations':int(s['animations']),'layer_animations':int(s['animations'])})
    atomic(CSS,f'''* {{ font-family: "JetBrains Mono", monospace; font-size: 12px; font-weight: bold; border: none; min-height: 0; }}
window#waybar {{ background: transparent; color: {f}; }}
.modules-left, .modules-center, .modules-right {{ background: {glass}; border: 1px solid {e}; border-radius: 20px; padding: 2px 9px; }}
#workspaces button {{ background: transparent; color: {f}; border-radius: 20px; padding: 0 9px; margin: 4px 2px; }}
#workspaces button.active, #workspaces button.focused {{ background: {a}; color: {b}; padding: 0 15px; }}
#workspaces button:hover {{ background: {e}; color: {f}; }}
#custom-launcher {{ color: {a}; font-size: 18px; padding: 0 8px; }}
#clock {{ color: {f}; padding: 0 16px; }}
#custom-recording {{ color: #ff6767; font-weight: bold; padding: 0 4px; }}
#custom-recording.idle {{ padding: 0; min-width: 0; }}
#cpu, #memory, #pulseaudio, #network, #battery, #tray {{ color: {a}; padding: 0 8px; }}
tooltip {{ background: {b}; color: {f}; border: 1px solid {e}; border-radius: 12px; }}
''')
    atomic(D/'fuzzel.ini',f'''[main]
font=monospace:size=13
terminal=foot
prompt="Apps > "
width=40
lines=10
horizontal-pad=20
vertical-pad=18
inner-pad=10
[colors]
background={b[1:]}e8
text={f[1:]}ff
match={a[1:]}ff
selection={e[1:]}ff
selection-text=ffffffff
selection-match={a[1:]}ff
border={a[1:]}ff
[border]
width=2
radius=16
''')
    atomic(D/'foot.ini',f'''[main]
font=monospace:size=12
pad=16x16
[{foot_color_section()}]
alpha={s['terminal']/100:.2f}
background={b[1:]}
foreground={f[1:]}
regular2={a[1:]}
bright2={f[1:]}
regular4={a[1:]}
bright4={f[1:]}
''')
    atomic(D/'cava.conf', f"""[general]
live-config = 1
framerate = 60

[output]
method = ncurses

[color]
background = 'default'
foreground = '{a}'
gradient = 0
""")
    if live and in_mango(): reload_mango(); restart_bar()

def backup():
    dest=D/'singularity-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    dest.mkdir(parents=True,exist_ok=False)
    manifest={}
    for i,p in enumerate(FILES):
        manifest[str(p)]=str(i) if p.exists() else None
        if p.exists(): shutil.copy2(p,dest/str(i))
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return dest

def default_config():
    for candidate in (Path('/etc/mango/config.conf'),Path('/usr/share/mango/config.conf')):
        if candidate.is_file(): return candidate.read_text()
    # Minimal fallback using the original 0.19.8 config syntax.
    return """animations=1
layer_animations=1
animation_type_open=zoom
animation_type_close=zoom
animation_duration_open=300
animation_duration_close=250
animation_duration_move=300
blur=1
blur_layer=1
shadows=1
border_radius=18
xkb_rules_layout=us
bind=SUPER,r,reload_config
bind=SUPER,m,quit
bind=ALT,Return,spawn,foot
bind=ALT,q,killclient,
bind=SUPER,q,killclient,
bind=SUPER,Tab,toggleworkspaceoverview,all
bind=ALT,Tab,overcircle,next
bind=ALT,f,togglefullscreen,
bind=ALT,backslash,togglefloating,
mousebind=SUPER,btn_left,moveresize,curmove
mousebind=SUPER,btn_right,moveresize,curresize
""" + ''.join(f'bind=Ctrl,{n},view,{n},0\nbind=Alt,{n},tag,{n},0\ntag_rule=id:{n},layout_name:tile\n' for n in range(1,10))

def monitor_rules():
    if not in_mango():
        print('Detecção de frequência exige sessão MangoWC ativa; nenhum monitor alterado.'); return []
    try: data=subprocess.check_output(['wlr-randr'],text=True,timeout=5)
    except (OSError,subprocess.SubprocessError): return []
    rules=[]
    for block in re.split(r'(?m)(?=^\S+ )',data):
        name=re.match(r'^(\S+) ',block)
        if not name or 'Enabled: yes' not in block: continue
        if not re.fullmatch(r'[A-Za-z0-9_.-]+',name[1]): continue
        pos=re.search(r'Position: (\d+),(\d+)',block); scale=re.search(r'Scale: ([0-9.]+)',block)
        if not pos or not scale or 'Transform: normal' not in block: continue
        modes=re.findall(r'(\d+)x(\d+) px, ([0-9.]+) Hz([^\n]*)',block)
        current=next((m for m in modes if 'current' in m[3]),None)
        if not current: continue
        best=max((m for m in modes if m[:2]==current[:2]),key=lambda m:float(m[2]))
        if float(best[2])<=float(current[2]): continue
        rule=f'monitor_rule=name:^{re.escape(name[1])}$,width:{best[0]},height:{best[1]},refresh:{best[2]},x:{pos[1]},y:{pos[2]},scale:{scale[1]}'
        print('Modo anunciado:',rule)
        if sys.stdin.isatty() and input('Persistir este modo? [s/N] ').strip().lower() in ('s','sim','y','yes'): rules.append(rule)
    return rules

def default_bar():
    return {'name':'midnight','layer':'top','position':'top','height':40,
        'margin-top':12,'margin-left':16,'margin-right':16,'spacing':8,
        'modules-left':['custom/launcher','ext/workspaces'], 'modules-center':['clock'],
        'modules-right':['cpu','memory','pulseaudio','network','battery','tray'],
        'custom/launcher':{'format':'◆','tooltip':False},
        'ext/workspaces':{'format':'●','on-click':'activate','sort-by-id':True},
        'clock':{'format':'{:%a · %H:%M}','tooltip-format':'{:%d/%m/%Y}'},
        'cpu':{'format':'CPU {usage}%'},'memory':{'format':'RAM {}%'},
        'pulseaudio':{'format':'VOL {volume}%','format-muted':'MUTE'},
        'network':{'format-wifi':'WiFi {signalStrength}%','format-ethernet':'LAN','format-disconnected':'Offline'},
        'battery':{'format':'BAT {capacity}%'}}

def default_wallpaper():
    w,h=1920,1080; im=Image.new('RGB',(w,h)); draw=ImageDraw.Draw(im); rng=random.Random(42)
    for y in range(h):
        t=y/h; draw.line((0,y,w,y),fill=(int(8+15*t),int(12+24*t),int(25+38*t)))
    for _ in range(350):
        x,y=rng.randrange(w),rng.randrange(int(h*.7)); r=rng.choice([1,1,1,2]); v=rng.randint(80,200)
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(v,v,min(255,v+40)))
    glow=Image.new('RGBA',(w,h)); g=ImageDraw.Draw(glow)
    for i in range(7):
        g.line([(x,290+90*math.sin(x/300+i*.2)+i*18) for x in range(-100,w+100,10)],fill=(80+i*8,110,230,65),width=45)
    im=Image.alpha_composite(im.convert('RGBA'),glow.filter(ImageFilter.GaussianBlur(45))); draw=ImageDraw.Draw(im)
    draw.ellipse((1420,180,1690,450),fill='#9bb4e0'); draw.polygon([(0,850),(320,470),(660,780),(1080,420),(1500,800),(1920,460),(1920,1080),(0,1080)],fill='#1c2b4b'); draw.polygon([(0,930),(420,680),(810,950),(1380,650),(1920,920),(1920,1080),(0,1080)],fill='#10192d')
    im.convert('RGB').save(WALL.with_suffix('.tmp'),format='PNG'); WALL.with_suffix('.tmp').replace(WALL)

BASHRC = r"""[[ -f /etc/bashrc ]] && source /etc/bashrc
midnight_accent() {
    local c
    c=$(sed -nE 's/^regular4[[:space:]]*=[[:space:]]*([0-9a-fA-F]{6})$/\1/p' "$HOME/.config/mango/midnight/foot.ini" | head -n1)
    printf '%s' "${c:-89b4fa}"
}
midnight_prompt() {
    local color r g b
    color=$(midnight_accent)
    r=$((16#${color:0:2})); g=$((16#${color:2:2})); b=$((16#${color:4:2}))
    PS1="\[\e[90m\]\w\[\e[0m\]\n"
    PS1+="\[\e[1;38;2;${r};${g};${b}m\]---"
    PS1+="\[\e[0;97m\]>\[\e[0m\] "
}
PROMPT_COMMAND=midnight_prompt
midnight_prompt
if command -v fastfetch >/dev/null; then
    accent="#$(midnight_accent)"
    fastfetch --logo-type small --logo-color-1 "$accent" --logo-color-2 "$accent" --color "$accent" --structure title:os:wm:kernel:memory
    unset accent
fi
# These commands are scoped to Midnight's Bash shell only.
cmatrix() { command cmatrix -C green "$@"; }
cava() { command cava -p "$HOME/.config/mango/midnight/cava.conf" "$@"; }
"""


SCREENSHOT_SH = r"""#!/bin/bash
set -u
if [ "${1:-full}" = region ]; then
    area=$(slurp) || exit 0
    [ -n "$area" ] || exit 0
else
    area=''
fi
pictures=$(xdg-user-dir PICTURES 2>/dev/null || true)
pictures=${pictures:-$HOME/Pictures}
dir="$pictures/Screenshots"
mkdir -p "$dir" || exit 1
file="$dir/Screenshot-$(date +%Y%m%d-%H%M%S-%N).png"
if [ -n "$area" ]; then grim -g "$area" "$file"; else grim "$file"; fi
if [ $? -ne 0 ]; then
    rm -f -- "$file"
    command -v notify-send >/dev/null && notify-send 'Midnight' 'Falha ao capturar a tela.'
    exit 1
fi
if wl-copy --type image/png < "$file"; then
    message="Salva e copiada: $file"
else
    message="Salva: $file (clipboard indisponível)"
fi
command -v notify-send >/dev/null && notify-send 'Midnight · Screenshot' "$message"
exit 0
"""
LOCK_SH = r"""#!/bin/bash
D="$HOME/.config/mango/midnight"
exec /usr/bin/python3 "$D/singularity.py" --lock >> "$D/singularity-lock.log" 2>&1
"""

RECORD_SH = r"""#!/bin/bash
exec /usr/bin/python3 "$HOME/.config/mango/midnight/singularity.py" --record-toggle >> "$HOME/.config/mango/midnight/recording.log" 2>&1
"""

def recording_dir():
    try: videos=subprocess.check_output(['xdg-user-dir','VIDEOS'],text=True).strip()
    except (OSError,subprocess.CalledProcessError): videos=''
    folder=Path(videos or str(Path.home()/'Videos'))/'Midnight Recordings'
    folder.mkdir(parents=True,exist_ok=True)
    return folder

def record_runtime():
    import hashlib
    root=Path(os.environ.get('XDG_RUNTIME_DIR',str(D)))
    key=hashlib.sha256(os.environ.get('WAYLAND_DISPLAY','default').encode()).hexdigest()[:12]
    return root/('midnight-rec-'+key)

def proc_identity(pid):
    try:
        return (Path('/proc')/str(pid)/'stat').read_text().rsplit(')',1)[1].split()[19]
    except (OSError,IndexError): return None

def read_recording():
    try:
        data=json.loads(record_runtime().with_suffix('.json').read_text())
        if proc_identity(data['pid'])==data['start'] and data['start'] is not None:
            return data
    except (OSError,ValueError,KeyError,TypeError): pass
    return None

def rec_notice(message):
    spawn(['notify-send','Midnight · Gravação',message])

def record_status():
    rec=read_recording()
    print(json.dumps({'text':'● REC' if rec else '', 'class':'recording' if rec else 'idle', 'tooltip':'Gravação em andamento' if rec else ''},ensure_ascii=False))

def record_toggle():
    if not os.environ.get('WAYLAND_DISPLAY'):
        print('Gravação requer sessão Wayland.',file=sys.stderr); return
    if not shutil.which('wf-recorder'):
        rec_notice('wf-recorder não instalado.'); return
    base=record_runtime()
    with base.with_suffix('.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        rec=read_recording()
        if rec:
            if rec.get('stopping'): return
            rec['stopping']=True; atomic(base.with_suffix('.json'),json.dumps(rec))
            try: os.kill(rec['pid'],signal.SIGUSR1)
            except ProcessLookupError: pass
            return
        if not find_encoder():
            rec_notice('Nenhum encoder H.264 funcional. Verifique o FFmpeg.'); return
        proc=spawn([PYTHON,str(SELF),'--record-worker',str(base)],D/'recording.log')
        if not proc: rec_notice('Não foi possível iniciar a gravação.'); return
        # Wait briefly for worker registration, while holding the toggle lock.
        for _ in range(50):
            if read_recording() or proc.poll() is not None: break
            time.sleep(.1)

def record_worker(base):
    import tempfile
    child=None; stop_requested=False
    def stop_capture(*_):
        nonlocal stop_requested
        stop_requested=True
        if child is not None and child.poll() is None:
            try: child.send_signal(signal.SIGINT)
            except ProcessLookupError: pass
    signal.signal(signal.SIGUSR1,stop_capture)
    signal.signal(signal.SIGTERM,stop_capture)
    status=base.with_suffix('.json')
    atomic(status,json.dumps({'pid':os.getpid(),'start':proc_identity(os.getpid())}))
    temp=None
    try:
        encoder=find_encoder()
        if not encoder: raise RuntimeError('Encoder H.264 indisponível.')
        folder=recording_dir()
        fd,name=tempfile.mkstemp(prefix='Midnight-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-',suffix='.mkv',dir=folder)
        os.close(fd); temp=Path(name); temp.unlink()
        out=temp.with_suffix('.mp4')
        args=['wf-recorder','-c',encoder,'-x','yuv420p','-r','30','-f',str(temp)]
        if encoder=='libx264': args+=['-p','preset=veryfast','-p','crf=20']
        try:
            outputs=subprocess.check_output(['wlr-randr'],text=True,timeout=3)
            enabled=re.findall(r'(?m)^(\S+) [^\n]+\n(?:(?:[ \t]+[^\n]*\n)*?)[ \t]+Enabled: yes',outputs)
            if enabled: args+=['-o',enabled[0]]
        except (OSError,subprocess.SubprocessError): pass
        if stop_requested: return
        child=subprocess.Popen(args,stdin=subprocess.DEVNULL)
        if stop_requested: stop_capture()
        try: child.wait(timeout=.8)
        except subprocess.TimeoutExpired:
            if not stop_requested: rec_notice('Gravando em H.264 • 30 FPS. Pressione o atalho novamente para parar.')
            child.wait()
        if not temp.exists() or temp.stat().st_size==0: raise RuntimeError('wf-recorder não produziu vídeo; consulte recording.log.')
        # Remux H.264 without quality loss, with MP4 faststart for sharing.
        result=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-n','-i',str(temp),'-map','0:v:0','-c:v','copy','-movflags','+faststart',str(out)],check=False)
        if result.returncode!=0: raise RuntimeError('Falha ao finalizar MP4. MKV original preservado: '+str(temp))
        temp.unlink(); rec_notice('Vídeo salvo: '+str(out))
    except Exception as exc:
        print('Gravação:',exc,file=sys.stderr); rec_notice(str(exc))
    finally:
        status.unlink(missing_ok=True)
        if temp is not None and temp.exists() and temp.stat().st_size==0: temp.unlink()

def lock_art(path, s):
    # Render a local opaque background; never capture the desktop for the lock.
    from PIL import ImageFont
    w,h=1920,1080
    base,accent,edge,fg=palette(s)
    im=Image.new('RGB',(w,h),base)
    if WALL.exists():
        with Image.open(WALL) as src:
            im=ImageOps.fit(src.convert('RGB'),(w,h)).filter(ImageFilter.GaussianBlur(40))
    im=Image.blend(im,Image.new('RGB',(w,h),(4,6,13)),.78).convert('RGBA')
    # Right-hand black hole, center left clear for swaylock's indicator.
    cx,cy=1490,515
    layer=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(layer)
    rng=random.Random(42)
    for _ in range(200):
        x,y=rng.randrange(w),rng.randrange(h); r=rng.choice((1,1,1,2))
        d.ellipse((x-r,y-r,x+r,y+r), fill=(*fg,rng.randrange(30,150)))
    im=Image.alpha_composite(im,layer)
    glow=Image.new('RGBA',(w,h)); g=ImageDraw.Draw(glow)
    for r in range(380,140,-12):
        g.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(*accent, max(2,int((380-r)*.11))))
    im=Image.alpha_composite(im,glow.filter(ImageFilter.GaussianBlur(55)))
    disk=Image.new('RGBA',(w,h)); dr=ImageDraw.Draw(disk)
    tilt=-.23
    def pos(r,t):
        x=r*math.cos(t); y=r*.34*math.sin(t)
        return (cx+x*math.cos(tilt)-y*math.sin(tilt),cy+x*math.sin(tilt)+y*math.cos(tilt))
    def half(front):
        start,end=(0,math.pi) if front else (math.pi,2*math.pi)
        for i in range(24):
            r=180+i*8
            c=mix(accent,(255,240,218),max(0,.65-i*.025))
            dr.line([pos(r,start+(end-start)*j/160) for j in range(161)],fill=(*c,max(16,180-i*5)),width=6)
        for _ in range(1000):
            t=rng.uniform(start,end); r=rng.uniform(176,370); x,y=pos(r,t)
            c=mix(accent,(255,245,235),rng.random()*.8); z=rng.choice((1,1,2))
            dr.ellipse((x-z,y-z,x+z,y+z),fill=(*c,rng.randrange(35,210)))
    half(False)
    im=Image.alpha_composite(im,disk)
    d=ImageDraw.Draw(im); r=151
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(2,3,7),outline=(*accent,255),width=3)
    disk=Image.new('RGBA',(w,h)); dr=ImageDraw.Draw(disk); half(True)
    im=Image.alpha_composite(im,disk)
    d=ImageDraw.Draw(im)
    def font(n):
        for name in ('/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf'):
            try: return ImageFont.truetype(name,n)
            except OSError: pass
        return ImageFont.load_default()
    d.text((110,100),'M I D N I G H T',fill=fg,font=font(44))
    d.text((112,166),'S I N G U L A R I T Y   /   5.0',fill=accent,font=font(21))
    d.text((960,690),'SESSION LOCK',fill=fg,font=font(26),anchor='mm')
    d.text((960,731),'Type your system password',fill=fg,font=font(19),anchor='mm')
    d.text((cx,940),'E V E N T   H O R I Z O N',fill=accent,font=font(20),anchor='mm')
    im.convert('RGB').save(path,format='PNG')

def lock_screen():
    # Use the native session-lock protocol and PAM via swaylock, not a fake lock.
    import tempfile
    locker=shutil.which('swaylock')
    if not locker:
        spawn(['notify-send','Midnight','swaylock não instalado. Sessão NÃO bloqueada.'])
        return 1
    try:
        with tempfile.TemporaryDirectory(prefix='midnight-lock-') as td:
            p=Path(td)/'lock.png'; cfg=Path(td)/'swaylock.conf'
            cfg.write_text('')
            s=state(); base,accent,edge,fg=map(rgb,palette(s))
            args=[locker,'--config',str(cfg),'--color','05070d','--indicator-idle-visible',
                  '--indicator-radius','72','--indicator-thickness','5','--inside-color',base[1:]+'ff',
                  '--ring-color',accent[1:]+'ff','--key-hl-color',fg[1:]+'ff','--line-color','00000000',
                  '--separator-color','00000000','--text-color',fg[1:]+'ff','--ignore-empty-password']
            try: lock_art(p,s); args+=['--image',str(p),'--scaling','fill']
            except Exception as e: print('Arte indisponível; usando fundo sólido:',e,file=sys.stderr)
            rc=subprocess.run(args,check=False).returncode
            if rc:
                spawn(['notify-send','Midnight','swaylock falhou; verifique se a sessão está bloqueada.'])
            return rc
    except Exception as e:
        print('Falha no bloqueio:',e,file=sys.stderr)
        spawn(['notify-send','Midnight','Falha no bloqueio. Sessão NÃO bloqueada.'])
        return 1


def install():
    import gi
    gi.require_version('Gtk','3.0'); gi.require_foreign('cairo'); from gi.repository import Gtk
    import cairo
    if C.with_suffix('.toml').exists(): sys.exit('Configuração TOML detectada; esta versão usa config.conf. Migração automática não disponível.')
    if not shutil.which('mango'): sys.exit('Mango não instalado. Execute --install sem --skip-deps.')
    missing=[x for x in ('foot','waybar','swaybg','swaylock','grim','slurp','wl-copy','mmsg','thunar') if not shutil.which(x)]
    if missing: sys.exit('Dependências essenciais ausentes: '+', '.join(missing)+' — nenhuma configuração alterada.')
    if re.search(r'[\s,\n]',str(D)): sys.exit('Caminho HOME com espaços ou vírgulas não suportado pelos atalhos desta versão.')
    D.mkdir(parents=True,exist_ok=True)
    old=json.loads(BAR.read_text()) if BAR.exists() else default_bar()
    top=next((x for x in old if x.get('position','top')=='top'),None) if isinstance(old,list) else old
    if not isinstance(top,dict): top=default_bar()
    s=state()
    stage(2, 'Salvando backup da configuração atual...')
    dest=backup(); print('Backup:',dest,flush=True)
    stage(3, 'Instalando interface e atalhos...')
    try:
        if Path(__file__).resolve()!=SELF.resolve(): shutil.copy2(__file__,SELF)
        if not WALL.exists(): default_wallpaper()
        top['name']='midnight'; top['position']='top'
        right=top.setdefault('modules-right',[])
        if 'custom/recording' not in right: right.insert(0,'custom/recording')
        top['custom/recording']={'exec':f'{PYTHON} {SELF} --record-status','interval':1,'return-type':'json','tooltip':True}
        top.setdefault('custom/launcher',{})['on-click']=f'bash {D}/open.sh --menu'
        atomic(BAR,json.dumps(top,indent=2,ensure_ascii=False))
        text=C.read_text() if C.is_file() else default_config()
        text=re.sub(r'(?m)^# >>> MIDNIGHT SINGULARITY\n.*?^# <<< MIDNIGHT SINGULARITY\n?', '',text,flags=re.S)
        text=re.sub(r'(?mi)^[ \t]*bind\s*=\s*super\s*,\s*(space|s|w|d|return|v|l|e|control_l)\s*,[^\n]*\n?', '',text)
        text=re.sub(r'(?mi)^[ \t]*bind\s*=\s*alt\s*,\s*space\s*,[^\n]*\n?', '',text)
        text=re.sub(r'(?mi)^[ \t]*bind[nr]*\s*=\s*(?:super\s*,\s*control_l|(?:ctrl\+alt|alt\+ctrl|super\+ctrl|ctrl\+super)\s*,\s*r)\s*,[^\n]*\n?', '',text)
        text=re.sub(r'(?mi)^[ \t]*bind\s*=\s*(none|shift)\s*,\s*print\s*,[^\n]*\n?', '',text)
        text=re.sub(r'(?mi)^[ \t]*exec_once\s*=.*?/mango/midnight/start\.sh[^\n]*\n?', '',text)
        if OPT and OPT.max_refresh and not re.search(r'(?m)^\s*monitor_rule\s*=',text):
            rules=monitor_rules()
            if rules: text+='\n'+'\n'.join(rules)+'\n'
        text=text.rstrip()+f'''
# >>> MIDNIGHT SINGULARITY
exec_once=bash {D}/start.sh
bind=SUPER,Return,spawn,bash {D}/terminal.sh
bind=SUPER,space,spawn,bash {D}/open.sh --menu
bind=SUPER,d,spawn,bash {D}/open.sh --launcher
bind=ALT,space,spawn,bash {D}/open.sh --launcher
bind=SUPER,s,spawn,bash {D}/open.sh --settings
bind=SUPER,w,spawn,bash {D}/open.sh --wallpaper
bind=SUPER,v,spawn,swaync-client -t
bind=SUPER,l,spawn,bash {D}/lock.sh
bind=SUPER,e,spawn,bash {D}/open.sh --files
bindn=SUPER+CTRL,r,spawn,bash {D}/record.sh
bindn=CTRL+ALT,r,spawn,bash {D}/record.sh
bind=NONE,Print,spawn,bash {D}/screenshot.sh full
bind=SHIFT,Print,spawn,bash {D}/screenshot.sh region
window_rule=title:^Singularity Settings$,is_floating:1,width:850,height:620
window_rule=title:^Singularity Menu$,is_floating:1,width:820,height:480
window_rule=title:^Singularity Wallpapers$,is_floating:1,width:1100,height:530
# <<< MIDNIGHT SINGULARITY
'''
        atomic(C,text)
        # Preserve existing keyboard unless the user explicitly requests a layout.
        if OPT and OPT.keyboard:
            setconf({'xkb_rules_layout':OPT.keyboard})
            text=re.sub(r'(?mi)^[ \t]*xkb_rules_variant[ \t]*=.*(?:\n|$)','',C.read_text())
            atomic(C,text)
        for name,args in [('start.sh','--start'),('settings.sh','--settings')]:
            body=f'#!/bin/bash\nexec "{PYTHON}" "{SELF}" {args}\n'
            if name=='settings.sh': body=f'#!/bin/bash\nif [ "$1" = wallpaper ]; then exec "{PYTHON}" "{SELF}" --wallpaper; fi\nexec "{PYTHON}" "{SELF}" --settings\n'
            atomic(D/name,body); (D/name).chmod(0o755)
        atomic(D/'open.sh', '#!/bin/bash\nexec /usr/bin/python3 "$HOME/.config/mango/midnight/singularity.py" "$@" >>"$HOME/.config/mango/midnight/singularity-launch.log" 2>&1\n')
        (D/'open.sh').chmod(0o755)
        atomic(D/'terminal.sh', '#!/bin/bash\nD="$HOME/.config/mango/midnight"\nexec foot -c "$D/foot.ini" bash --rcfile "$D/bashrc" -i\n')
        (D/'terminal.sh').chmod(0o755); atomic(D/'bashrc',BASHRC)
        atomic(D/'lock.sh', LOCK_SH); (D/'lock.sh').chmod(0o755)
        atomic(D/'screenshot.sh', SCREENSHOT_SH); (D/'screenshot.sh').chmod(0o755)
        atomic(D/'record.sh', RECORD_SH); (D/'record.sh').chmod(0o755)
        stage(4, 'Gerando paleta adaptativa, terminal e temas...')
        apply(s,live=False)
    except Exception:
        restore(dest,live=False); raise
    stage(5, 'Finalizando a instalação...')
    if in_mango():
        reload_mango(); restart_bar(); restart_wall(); start()
    print('\n[ OK ] Midnight Singularity 5.1 beta 2 instalado!')
    print('[ OK ] Teclado: '+(OPT.keyboard if OPT and OPT.keyboard else 'layout existente/padrão preservado'))
    print('[ OK ] KDE e ~/.bashrc global preservados')
    print('Use Super+R ou entre novamente na sessão MangoWC para aplicar o teclado.')
    print(f'Para desfazer: {PYTHON} "{Path(__file__).resolve()}" --restore "{dest}"')

def restore(dest,live=True):
    dest=Path(dest).resolve(); root=(D/'singularity-backups').resolve()
    if root not in dest.parents: sys.exit('Backup inválido.')
    manifest=json.loads((dest/'manifest.json').read_text())
    for p in FILES:
        if str(p) not in manifest: continue
        v=manifest[str(p)]
        if v is None: p.unlink(missing_ok=True)
        else: shutil.copy2(dest/v,p)
    if live and in_mango():
        reload_mango(); stop('waybar',['-c',str(BAR)]); stop_wall()
        if BAR.exists(): restart_bar()
        if WALL.exists(): restart_wall()
    print('Backup restaurado.')

def start():
    if not list(processes('waybar',['-c',str(BAR)])): restart_bar()
    if not any(list(processes(n,a)) for n,a in [('mpvpaper',['-o',LIVE_OPTIONS]),('swaybg',['-i',str(WALL)]),('swaybg',['-c','#0b1220'])]): restart_wall()
    if shutil.which('swaync') and not list(processes('swaync')): spawn(['swaync'],D/'swaync.log')

# MIDNIGHT WALLPAPER OVERLAY HOTFIX 1
def wallpaper_toggle_socket():
    import hashlib, socket
    # Separate instances by Wayland session; the directory is private to this user.
    runtime = Path(os.environ.get('XDG_RUNTIME_DIR') or str(D))
    session = hashlib.sha256(os.environ.get('WAYLAND_DISPLAY', '').encode()).hexdigest()[:12]
    directory = runtime / ('midnight-wall-' + session)
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise RuntimeError('Wallpaper runtime directory is not private')
    path = directory / 'toggle.sock'
    lock = open(directory / 'instance.lock', 'a+')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
            for _ in range(30):
                try:
                    client.sendto(b'close', str(path))
                    return None
                except (FileNotFoundError, ConnectionRefusedError):
                    time.sleep(.02)
        # An instance may still be starting or closing. Never spawn a duplicate.
        print('Wallpaper overlay is busy; try again.', file=sys.stderr)
        return None
    path.unlink(missing_ok=True)
    server = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        server.bind(str(path))
        server.setblocking(False)
    except Exception:
        server.close(); lock.close(); raise
    return lock, server


def overlay_gui(mode):
    wallpaper_ipc = wallpaper_toggle_socket() if mode == '--wallpaper' else None
    if mode == '--wallpaper' and wallpaper_ipc is None:
        return
    # Include Flatpak exports even when the compositor has a minimal environment.
    dirs=os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':')
    for p in [Path.home()/'.local/share/flatpak/exports/share',Path('/var/lib/flatpak/exports/share')]:
        if str(p) not in dirs: dirs.append(str(p))
    os.environ['XDG_DATA_DIRS']=':'.join(dirs)
    import gi
    gi.require_version('Gtk','3.0'); gi.require_foreign('cairo')
    from gi.repository import Gtk,Gdk,GLib,Gio,GdkPixbuf,Pango
    import cairo
    s=state(); base,accent,edge,fg=palette(s); b,a,e,f=map(rgb,(base,accent,edge,fg))
    provider=Gtk.CssProvider(); provider.load_from_data(f'''
    window {{background-color:{b};color:{f};}}
    .panel {{background-color:{b};padding:18px;}}
    label {{color:{f};}} .title {{font-size:24px;font-weight:bold;}}
    .sub {{font-size:12px;color:{a};}}
    button {{background-image:none;background-color:{rgba(edge,.62)};color:{f};border:1px solid {e};border-radius:12px;padding:9px;box-shadow:none;text-shadow:none;}}
    button:hover {{background-color:{e};border-color:{a};}}
    entry {{background-color:{e};color:{f};border-radius:10px;padding:8px;}}
    flowboxchild:selected {{background-color:{e};border-radius:12px;}}
    '''.encode()); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    lock=None
    if mode in ('--menu','--launcher'):
        lock=open(Path(os.environ.get('XDG_RUNTIME_DIR',str(D)))/'midnight-singularity-menu.lock','a+')
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            try: os.kill(int(lock.read()),signal.SIGTERM)
            except (ValueError,ProcessLookupError): pass
            return
        lock.seek(0); lock.truncate(); lock.write(str(os.getpid())); lock.flush()
    win=Gtk.Window(title='Singularity Wallpapers' if mode=='--wallpaper' else 'Singularity Menu')
    win.set_decorated(False); win.set_position(Gtk.WindowPosition.CENTER); win.set_default_size(1100,530) if mode=='--wallpaper' else win.set_default_size(820,480)
    wallpaper_layer = None
    active_dialog = [None]
    closing = [False]
    def layer_setup(window, namespace):
        wallpaper_layer.init_for_window(window)
        wallpaper_layer.set_namespace(window, namespace)
        wallpaper_layer.set_layer(window, wallpaper_layer.Layer.OVERLAY)
        # No anchored edges: compositor centers the fixed-size surface.
        for edge in (wallpaper_layer.Edge.TOP, wallpaper_layer.Edge.BOTTOM,
                     wallpaper_layer.Edge.LEFT, wallpaper_layer.Edge.RIGHT):
            wallpaper_layer.set_anchor(window, edge, False)
        wallpaper_layer.set_exclusive_zone(window, 0)
        if hasattr(wallpaper_layer, 'set_keyboard_mode'):
            keyboard = getattr(wallpaper_layer.KeyboardMode, 'ON_DEMAND', wallpaper_layer.KeyboardMode.EXCLUSIVE)
            wallpaper_layer.set_keyboard_mode(window, keyboard)
        else:
            wallpaper_layer.set_keyboard_interactivity(window, True)
    if mode == '--wallpaper':
        win.set_resizable(False)
        try:
            gi.require_version('GtkLayerShell', '0.1')
            from gi.repository import GtkLayerShell as LS
            if LS.is_supported():
                wallpaper_layer = LS
        except (ImportError, ValueError, AttributeError):
            pass
        if wallpaper_layer is not None:
            layer_setup(win, 'midnight-wallpaper')
        else:
            print('Layer shell unavailable: wallpaper selector uses a normal window.', file=sys.stderr)
            win.set_skip_taskbar_hint(True)
            win.set_keep_above(True)
        def close_wallpaper():
            if closing[0]: return
            closing[0] = True
            if active_dialog[0] is not None:
                active_dialog[0].response(Gtk.ResponseType.CANCEL)
                GLib.idle_add(win.destroy)
            else:
                win.destroy()
        def poll_toggle():
            try:
                if wallpaper_ipc[1].recv(32) == b'close':
                    close_wallpaper(); return False
            except BlockingIOError:
                pass
            return not closing[0]
        GLib.timeout_add(40, poll_toggle)
    def run_overlay_dialog(dialog):
        if wallpaper_layer is not None:
            # A layer surface is not an xdg-toplevel transient parent.
            layer_setup(dialog, 'midnight-wallpaper-dialog')
        if mode == '--wallpaper':
            active_dialog[0] = dialog
        try:
            return dialog.run()
        finally:
            active_dialog[0] = None
    win.connect('destroy',lambda *_:Gtk.main_quit())
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12); box.get_style_context().add_class('panel'); win.add(box)
    def label(t,cls=None):
        l=Gtk.Label(label=t); l.set_xalign(0)
        if cls: l.get_style_context().add_class(cls)
        return l
    def button(t,fn):
        w=Gtk.Button(label=t); w.connect('clicked',lambda *_:fn()); return w
    def error(msg):
        d=Gtk.MessageDialog(transient_for=None if wallpaper_layer is not None else win,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(msg)); run_overlay_dialog(d); d.destroy()
    def launch(args):
        if not shutil.which(args[0]): error('Programa não encontrado: '+args[0]); return
        if spawn(args,D/'singularity-launch.log'): win.destroy()
    head=Gtk.Box(spacing=8); box.pack_start(head,False,False,0)
    head.pack_start(label('SINGULARITY / WALLPAPERS' if mode=='--wallpaper' else 'SINGULARITY / APPS','title'),True,True,0)
    head.pack_end(button('Fechar ×',win.destroy),False,False,0)
    if mode!='--wallpaper':
        row=Gtk.Box(spacing=8); box.pack_start(row,False,False,0)
        zen=next(([x] for x in ('zen','zen-browser') if shutil.which(x)),(['flatpak','run','app.zen_browser.zen'] if shutil.which('flatpak') and subprocess.run(['flatpak','info','app.zen_browser.zen'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0 else ['xdg-open','about:blank']))
        for name,args in [('Zen',zen),('Terminal',[str(D/'terminal.sh')]),('Arquivos',[PYTHON,str(SELF),'--files']),('Wallpapers',[PYTHON,str(SELF),'--wallpaper']),('Settings',[PYTHON,str(SELF),'--settings'])]:
            row.pack_start(button(name,lambda a=args:launch(a)),True,True,0)
        search=Gtk.SearchEntry(); search.set_placeholder_text('Buscar aplicativos instalados…'); box.pack_start(search,False,False,0)
        sc=Gtk.ScrolledWindow(); sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC); box.pack_start(sc,True,True,0)
        flow=Gtk.FlowBox(); flow.set_selection_mode(Gtk.SelectionMode.NONE); flow.set_min_children_per_line(3); flow.set_max_children_per_line(6); flow.set_column_spacing(8); flow.set_row_spacing(8); sc.add(flow)
        apps=sorted((app for app in Gio.AppInfo.get_all() if app.should_show()),key=lambda app:app.get_display_name().casefold())
        # Explicitly pick up desktop entries from Flatpak export directories as well.
        seen={app.get_id() for app in apps}
        for root in dirs:
            for p in (Path(root)/'applications').glob('*.desktop'):
                if p.name in seen: continue
                try:
                    app=Gio.DesktopAppInfo.new_from_filename(str(p))
                    if app and app.should_show(): apps.append(app); seen.add(p.name)
                except Exception: pass
        apps.sort(key=lambda app:app.get_display_name().casefold())
        entries=[]
        def open_app(app):
            try:
                app.launch([],Gdk.Display.get_default().get_app_launch_context()); win.destroy()
            except Exception as ex: error(ex)
        for app in apps:
            tile=Gtk.Button(); tile.set_tooltip_text(app.get_display_name()); content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
            icon=app.get_icon(); image=Gtk.Image.new_from_gicon(icon,Gtk.IconSize.DIALOG) if icon else Gtk.Image.new_from_icon_name('application-x-executable',Gtk.IconSize.DIALOG)
            image.set_pixel_size(34); content.pack_start(image,False,False,0)
            text=Gtk.Label(label=app.get_display_name()); text.set_ellipsize(Pango.EllipsizeMode.END); text.set_max_width_chars(15); content.pack_start(text,False,False,0); tile.add(content)
            tile.connect('clicked',lambda _,app=app:open_app(app)); flow.add(tile)
            entries.append((tile.get_parent(),app,(app.get_display_name()+' '+(app.get_executable() or '')).casefold()))
        status=label(f'{len(apps)} aplicativos • Esc para fechar','sub'); box.pack_end(status,False,False,0)
        def filtered(child):
            q=search.get_text().casefold().strip(); return any(c==child and q in terms for c,app,terms in entries)
        flow.set_filter_func(filtered); search.connect('search-changed',lambda *_:flow.invalidate_filter())
        def first(*_):
            q=search.get_text().casefold().strip()
            for _,app,terms in entries:
                if q in terms: open_app(app); break
        search.connect('activate',first)
        win.connect('key-press-event',lambda w,k:(win.destroy() or True) if k.keyval==Gdk.KEY_Escape else False)
        win.show_all(); search.grab_focus(); Gtk.main(); return
    # Wallpaper gallery: skewed, animated cards with a larger selected image.
    library=D/'wallpapers'; library.mkdir(exist_ok=True)
    exts={'.png','.jpg','.jpeg','.webp','.bmp'} | VIDEO_EXTS
    roots=[library,Path.home()/'Pictures',Path.home()/'Imagens',Path.home()/'Wallpapers',Path('/usr/share/backgrounds')]
    try:
        pic=GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        if pic: roots.append(Path(pic))
    except Exception: pass
    folder_file=D/'wallpaper-folders.json'
    try: roots[:0]=[Path(p) for p in json.loads(folder_file.read_text()) if isinstance(p,str)]
    except (OSError,ValueError,TypeError): pass
    photos=[]; thumbs={}; tones={}; selected=0; pos=0.; hit=[]; all_photos=[]
    def scan():
        nonlocal all_photos,photos,selected,pos
        paths=([live_source()] if live_source() else [])+([WALL] if WALL.is_file() else [])
        for root in roots:
            if not root.is_dir(): continue
            for p in root.rglob('*'):
                if len(paths)>=500: break
                if p.is_file() and p.suffix.lower() in exts: paths.append(p)
        all_photos=list(dict.fromkeys(p.resolve() for p in paths)); photos=all_photos[:]; selected=0; pos=0.
    scan()
    tools=Gtk.Box(spacing=8); box.pack_start(tools,False,False,0)
    tools.pack_start(button('Todos',lambda:filter_color(None)),False,False,0)
    for text,hue in [('🔴',0),('🟠',.08),('🟡',.16),('🟢',.33),('🔵',.60),('🟣',.78),('⚪',-1)]:
        tools.pack_start(button(text,lambda h=hue:filter_color(h)),False,False,0)
    tools.pack_end(button('Adicionar pasta',lambda:import_path(True)),False,False,0)
    tools.pack_end(button('+ Imagem / vídeo',lambda:import_path(False)),False,False,0)
    area=Gtk.DrawingArea(); area.set_size_request(850,300); box.pack_start(area,True,True,0)
    bottom=Gtk.Box(spacing=10); box.pack_start(bottom,False,False,0)
    name=label('','sub'); bottom.pack_start(name,True,True,0)
    bottom.pack_end(button('Aplicar wallpaper ▶',lambda:apply_wall()),False,False,0)
    bottom.pack_end(button('›',lambda:move(1)),False,False,0); bottom.pack_end(button('‹',lambda:move(-1)),False,False,0)
    import threading, queue, tempfile, io
    from collections import OrderedDict
    stop_workers=threading.Event()
    jobs=queue.PriorityQueue(); pending={}; sequence=[0]; thumbs=OrderedDict(); tones={}
    preview=[None,None]; desired=[None]; preview_jobs=queue.Queue(maxsize=1)
    current_filter=[None]; filter_dirty=[False]; filter_job=[None]; preview_timer=[0]
    visible=set(); last_tick=[time.monotonic()]
    def enqueue(p, priority=0):
        if p in thumbs or p in pending: return
        sequence[0]+=1; pending[p]=sequence[0]; jobs.put((priority,sequence[0],p))
    def decode_pixbuf(im):
        # The worker owns the pixbuf until it is handed to the GTK thread.
        with io.BytesIO() as out:
            im.save(out,format='PNG'); data=out.getvalue()
        loader=GdkPixbuf.PixbufLoader.new_with_type('png'); loader.write(data); loader.close()
        return loader.get_pixbuf()
    def worker():
        while not stop_workers.is_set():
            try: priority,ticket,p=jobs.get(timeout=.1)
            except queue.Empty: continue
            if priority==0 and p not in visible and (current_filter[0] is None or p in tones):
                GLib.idle_add(finish,p,ticket,None,None,True); continue
            if priority==1 and current_filter[0] is None and p not in visible:
                GLib.idle_add(finish,p,ticket,None,None,True); continue
            pix=tone=None
            try:
                if is_video(p):
                    with tempfile.TemporaryDirectory(prefix='midnight-poster-') as td:
                        dest=Path(td)/'poster.png'
                        if not carousel_ffmpeg(['-i',str(p),'-map','0:v:0','-frames:v','1','-vf','scale=480:270:force_original_aspect_ratio=decrease',str(dest)],stop_workers.is_set): raise RuntimeError('poster unavailable')
                        im,tone=carousel_image(dest)
                else: im,tone=carousel_image(p)
                pix=decode_pixbuf(im)
            except Exception: pass
            if not stop_workers.is_set(): GLib.idle_add(finish,p,ticket,pix,tone,False)
    def next_filter_job():
        if current_filter[0] is None or filter_job[0] is not None or stop_workers.is_set(): return
        for p in all_photos:
            if p not in tones and p not in pending:
                filter_job[0]=p; enqueue(p,1); return
    def finish(p,ticket,pix,tone,skipped):
        if stop_workers.is_set(): return False
        if pending.get(p)!=ticket: return False
        pending.pop(p,None)
        if filter_job[0]==p: filter_job[0]=None
        if not skipped:
            tones[p]=tone
            thumbs[p]=pix; thumbs.move_to_end(p)
            while len(thumbs)>48:
                victim=next((key for key in thumbs if key not in visible),next(iter(thumbs)))
                thumbs.pop(victim)
            if current_filter[0] is not None: filter_dirty[0]=True
        next_filter_job()
        if p in visible: area.queue_draw()
        return False
    def preview_worker():
        while not stop_workers.is_set():
            try: p=preview_jobs.get(timeout=.1)
            except queue.Empty: continue
            def cancelled(): return stop_workers.is_set() or desired[0]!=p
            if cancelled(): continue
            obj=None
            try:
                with tempfile.TemporaryDirectory(prefix='midnight-preview-') as td:
                    dest=Path(td)/'preview.gif'
                    if carousel_ffmpeg(['-i',str(p),'-t','2','-an','-vf','fps=8,scale=320:180:force_original_aspect_ratio=decrease','-loop','0',str(dest)],cancelled):
                        obj=GdkPixbuf.PixbufAnimation.new_from_file(str(dest))
            except Exception: pass
            if not cancelled(): GLib.idle_add(finish_preview,p,obj)
    def finish_preview(p,obj):
        if not stop_workers.is_set() and desired[0]==p and obj:
            preview[:]=[p,obj.get_iter(None)]; area.queue_draw()
        return False
    def request_preview():
        p=photos[selected] if photos and is_video(photos[selected]) else None
        if p==desired[0]: return
        desired[0]=p; preview[:]=[None,None]
        if preview_timer[0]: GLib.source_remove(preview_timer[0]); preview_timer[0]=0
        if not p: return
        def submit():
            preview_timer[0]=0
            if desired[0]==p and not stop_workers.is_set():
                try: preview_jobs.get_nowait()
                except queue.Empty: pass
                try: preview_jobs.put_nowait(p)
                except queue.Full: pass
            return False
        preview_timer[0]=GLib.timeout_add(350,submit)
    def filter_color(h,keep=False):
        nonlocal photos,selected,pos
        current_filter[0]=h
        previous=photos[selected] if photos else None
        old_selected=selected
        photos=all_photos[:] if h is None else [p for p in all_photos if carousel_matches(tones.get(p),h)]
        selected=photos.index(previous) if keep and previous in photos else 0
        pos=max(0.,min(float(max(0,len(photos)-1)),pos+selected-old_selected)) if keep and previous in photos else float(selected)
        filter_dirty[0]=False; update(); area.queue_draw(); next_filter_job()
    def refresh_filter():
        if stop_workers.is_set(): return False
        if filter_dirty[0] and current_filter[0] is not None: filter_color(current_filter[0],keep=True)
        return True
    workers=[threading.Thread(target=fn,daemon=True) for fn in (worker,preview_worker)]
    for thread in workers: thread.start()
    GLib.timeout_add(120,refresh_filter)
    win.connect('destroy',lambda *_:stop_workers.set())
    def import_path(folder):
        dlg=Gtk.FileChooserDialog(title='Adicionar pasta' if folder else 'Adicionar imagem ou vídeo',parent=None if wallpaper_layer is not None else win,action=Gtk.FileChooserAction.SELECT_FOLDER if folder else Gtk.FileChooserAction.OPEN)
        dlg.add_buttons('Cancelar',Gtk.ResponseType.CANCEL,'Adicionar',Gtk.ResponseType.OK)
        if not folder:
            filt=Gtk.FileFilter(); filt.set_name('Imagens e vídeos')
            for ext in sorted(exts): filt.add_pattern('*'+ext); filt.add_pattern('*'+ext.upper())
            dlg.add_filter(filt)
        result=run_overlay_dialog(dlg); path=dlg.get_filename(); dlg.destroy()
        if result!=Gtk.ResponseType.OK or not path: return
        p=Path(path)
        if folder:
            roots.insert(0,p)
            atomic(folder_file,json.dumps(list(dict.fromkeys(str(root) for root in roots)),ensure_ascii=False))
        else:
            try:
                if is_video(p):
                    import tempfile
                    with tempfile.TemporaryDirectory() as td: video_frame(p,Path(td)/'frame.png')
                else:
                    with Image.open(p) as im: im.verify()
                dest=library/p.name
                if dest.resolve()!=p.resolve():
                    if dest.exists(): dest=library/(p.stem+'-'+str(time.time_ns())+p.suffix)
                    shutil.copy2(p,dest)
            except Exception as ex: error(ex); return
        scan(); current_filter[0]=None; update(); area.queue_draw()
    def update():
        name.set_text(f'{selected+1}/{len(photos)}  •  {photos[selected].name} {"[LIVE]" if is_video(photos[selected]) else ""}  |  ← → navegar · Enter aplicar' if photos else 'Nenhum wallpaper neste filtro. Adicione uma pasta ou escolha Todos.')
        if current_filter[0] is not None:
            remaining=sum(p not in tones for p in all_photos)
            if remaining: name.set_text(name.get_text()+f'  |  Analisando {len(all_photos)-remaining}/{len(all_photos)}…')
        request_preview()
    def move(step):
        nonlocal selected
        if photos: selected=max(0,min(len(photos)-1,selected+step)); update(); area.queue_draw()
    def apply_wall():
        if not photos: return
        try:
            if not select_wallpaper(photos[selected]): error('Vídeo não iniciou. A imagem de fallback foi aplicada; confira live-wallpaper.log.')
            else: win.destroy()
        except Exception as ex: error(ex)
    def thumb(p):
        if preview[0]==p and preview[1] is not None: return preview[1].get_pixbuf()
        if p in thumbs:
            thumbs.move_to_end(p); return thumbs[p]
        enqueue(p); return None
    def draw(w,cr):
        hit.clear(); width=w.get_allocated_width(); height=w.get_allocated_height(); cx=width/2
        cr.set_source_rgb(*(v/255 for v in base)); cr.paint()
        visible.clear()
        if not photos: return False
        indices=range(max(0,int(pos)-3),min(len(photos),int(pos)+4)); order=sorted(indices,key=lambda i:abs(i-pos),reverse=True)
        visible.update(photos[i] for i in indices)
        visible.add(photos[selected])
        # Queue selected card first; drawing itself never opens files.
        enqueue(photos[selected])
        for i in sorted(indices,key=lambda i:abs(i-selected)): enqueue(photos[i])
        for i in order:
            dist=i-pos; scale=max(.54,1-.19*abs(dist)); cw=min(width*.45,480)*scale; ch=min(height*.86,300)*scale; center=cx+dist*min(width*.25,240); x=center-cw/2; y=(height-ch)/2; skew=-.25
            hit.append((i,x,y,cw,ch)); cr.save(); cr.translate(center,height/2); cr.transform(cairo.Matrix(1,0,skew,1,0,0)); cr.rectangle(-cw/2,-ch/2,cw,ch); cr.clip()
            pix=thumb(photos[i]); cr.set_source_rgb(*(v/255 for v in edge)); cr.paint()
            if pix:
                pw,ph=pix.get_width(),pix.get_height(); z=max(cw/pw,ch/ph); cr.save(); cr.translate(-pw*z/2,-ph*z/2); cr.scale(z,z); Gdk.cairo_set_source_pixbuf(cr,pix,0,0); cr.paint(); cr.restore()
            if abs(dist)>.05: cr.set_source_rgba(0,0,0,min(.5,abs(dist)*.15)); cr.paint()
            cr.reset_clip(); cr.rectangle(-cw/2,-ch/2,cw,ch); cr.set_line_width(3 if i==selected else 1); cr.set_source_rgba(*(v/255 for v in accent),.95 if i==selected else .35); cr.stroke(); cr.restore()
            if i==selected and abs(dist)<.1:
                cr.set_source_rgba(0,0,0,.42); cr.arc(center,height/2,27,0,math.tau); cr.fill(); cr.set_source_rgb(1,1,1); cr.move_to(center-7,height/2-13); cr.line_to(center+14,height/2); cr.line_to(center-7,height/2+13); cr.close_path(); cr.fill()
        return False
    area.connect('draw',draw); area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.SCROLL_MASK|Gdk.EventMask.SMOOTH_SCROLL_MASK)
    def click(w,event):
        nonlocal selected
        for i,x,y,cw,ch in reversed(hit):
            if x<=event.x<=x+cw and y<=event.y<=y+ch:
                if i==selected: apply_wall()
                else: selected=i; update()
                return True
        return False
    area.connect('button-press-event',click)
    def scroll(w,event):
        if event.direction==Gdk.ScrollDirection.SMOOTH:
            ok,dx,dy=event.get_scroll_deltas(); delta=dx if abs(dx)>abs(dy) else dy
            if abs(delta)>.15: move(1 if delta>0 else -1)
        else: move(1 if event.direction in (Gdk.ScrollDirection.DOWN,Gdk.ScrollDirection.RIGHT) else -1)
        return True
    area.connect('scroll-event',scroll)
    def key(w,k):
        if k.keyval==Gdk.KEY_Escape or (Gdk.keyval_to_lower(k.keyval)==Gdk.KEY_w and k.state & (Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.MOD4_MASK)):
            close_wallpaper()
        elif k.keyval==Gdk.KEY_Left: move(-1)
        elif k.keyval==Gdk.KEY_Right: move(1)
        elif k.keyval in (Gdk.KEY_Return,Gdk.KEY_KP_Enter): apply_wall()
        else: return False
        return True
    win.connect('key-press-event',key)
    def tick():
        nonlocal pos
        if stop_workers.is_set(): return False
        now=time.monotonic(); dt=min(.10,now-last_tick[0]); last_tick[0]=now
        if preview[1] is not None and preview[1].advance(None): area.queue_draw()
        if abs(selected-pos)>.005: pos+=(selected-pos)*(1-math.exp(-16*dt)); area.queue_draw()
        elif pos!=selected: pos=float(selected); area.queue_draw()
        return True
    GLib.timeout_add(33,tick); update(); win.show_all(); Gtk.main()
    stop_workers.set()
    for thread in workers: thread.join(timeout=.6)


def gui(mode):
    import gi
    gi.require_version('Gtk','3.0'); gi.require_foreign('cairo')
    from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
    import cairo
    s=state(); provider=Gtk.CssProvider()
    def style():
        base,acc,edge,fg=palette(s); b,a,e,f=map(rgb,(base,acc,edge,fg))
        provider.load_from_data(f'''window {{ background-color: transparent; color: {f}; }}
        .shell {{ background-color: {rgba(base,.91)}; border: 1px solid {e}; border-radius: 22px; padding: 18px; color: {f}; }}
        .tile {{ background-color: {rgba(edge,.45)}; border-radius: 15px; padding: 12px; }}
        label {{ color: {f}; }} .heading {{ font-size: 25px; font-weight: bold; }} .muted {{ color: {a}; font-size: 12px; }}
        button {{ background-image: none; background-color: {rgba(edge,.72)}; color: {f}; border: 1px solid {e}; border-radius: 12px; padding: 9px; box-shadow: none; text-shadow: none; }}
        button:hover {{ background-color: {e}; border-color: {a}; }}
        button.suggested-action {{ background-color: {a}; color: {b}; }}
        scale highlight, switch:checked {{ background-color: {a}; }}
        '''.encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    style()
    def label(t,cls=None):
        w=Gtk.Label(label=t); w.set_xalign(0)
        if cls: w.get_style_context().add_class(cls)
        return w
    def button(t,fn):
        b=Gtk.Button(label=t); b.connect('clicked',lambda _:fn()); return b
    def choose(parent=None):
        dlg=Gtk.FileChooserDialog(title='Escolher wallpaper',parent=parent,action=Gtk.FileChooserAction.OPEN)
        dlg.add_buttons('Cancelar',Gtk.ResponseType.CANCEL,'Aplicar',Gtk.ResponseType.OK)
        filt=Gtk.FileFilter(); filt.set_name('Imagens'); filt.add_pixbuf_formats(); dlg.add_filter(filt)
        preview=Gtk.Image(); dlg.set_preview_widget(preview)
        def update(d):
            try:
                preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(d.get_preview_filename(),300,220,True)); d.set_preview_widget_active(True)
            except Exception: d.set_preview_widget_active(False)
        dlg.connect('update-preview',update)
        result=dlg.run(); filename=dlg.get_filename(); dlg.destroy()
        if result!=Gtk.ResponseType.OK: return
        try:
            with Image.open(filename) as im:
                ImageOps.exif_transpose(im).convert('RGB').save(WALL.with_suffix('.tmp'),format='PNG')
            WALL.with_suffix('.tmp').replace(WALL)
            apply(s); restart_wall(); style()
        except Exception as ex:
            err=Gtk.MessageDialog(transient_for=parent,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(ex)); err.run(); err.destroy()
    if mode=='--wallpaper': choose(); return
    lock=None
    if mode=='--menu':
        runtime=Path(os.environ.get('XDG_RUNTIME_DIR',str(D)))
        lock=open(runtime/'midnight-singularity-menu.lock','a+')
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            try: os.kill(int(lock.read()),signal.SIGTERM)
            except (ValueError,ProcessLookupError): pass
            return
        lock.seek(0); lock.truncate(); lock.write(str(os.getpid())); lock.flush()
    win=Gtk.Window(title='Singularity Menu' if mode=='--menu' else 'Singularity Settings')
    win.set_decorated(False); win.set_resizable(mode!='--menu'); win.set_app_paintable(True)
    visual=win.get_screen().get_rgba_visual()
    if visual: win.set_visual(visual)
    win.connect('destroy',lambda *_:Gtk.main_quit())
    win.connect('key-press-event',lambda w,e: (w.destroy() or True) if e.keyval==Gdk.KEY_Escape else False)
    shell=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12); shell.get_style_context().add_class('shell'); win.add(shell)
    if mode=='--menu':
        win.set_default_size(720,120)
        try:
            gi.require_version('GtkLayerShell','0.1'); from gi.repository import GtkLayerShell as LS
            if LS.is_supported():
                LS.init_for_window(win); LS.set_namespace(win,'midnight-menu'); LS.set_layer(win,LS.Layer.OVERLAY)
                LS.set_anchor(win,LS.Edge.TOP,True); LS.set_margin(win,LS.Edge.TOP,65); LS.set_keyboard_mode(win,getattr(LS.KeyboardMode,'ON_DEMAND',LS.KeyboardMode.EXCLUSIVE))
        except (ImportError,ValueError,AttributeError): pass
        shell.pack_start(label('◆   S I N G U L A R I T Y','muted'),False,False,0)
        row=Gtk.Box(spacing=7); shell.pack_start(row,True,True,0)
        def launch(args): spawn(args); win.destroy()
        zen=next(([x] for x in ['zen','zen-browser'] if shutil.which(x)),(['flatpak','run','app.zen_browser.zen'] if shutil.which('flatpak') and subprocess.run(['flatpak','info','app.zen_browser.zen'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0 else ['xdg-open','about:blank']))
        for name,args in [('Apps',['fuzzel','-c',str(D/'fuzzel.ini')]),('Zen',zen),('Terminal',['bash',str(D/'terminal.sh')]),('Arquivos',[PYTHON,str(SELF),'--files']),('Wallpaper',[PYTHON,str(SELF),'--wallpaper']),('Settings',[PYTHON,str(SELF),'--settings'])]:
            row.pack_start(button(name,lambda a=args:launch(a)),True,True,0)
    else:
        win.set_default_size(850,620)
        head=Gtk.Box(spacing=10); shell.pack_start(head,False,False,0)
        head.pack_start(label('Singularity Settings','heading'),True,True,0); head.pack_end(button('Fechar ×',win.destroy),False,False,0)
        shell.pack_start(label('MIDNIGHT 5.1 BETA 2   /   APPEARANCE & DISPLAY','muted'),False,False,0)
        cols=Gtk.Box(spacing=14); shell.pack_start(cols,True,True,0)
        left=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10); left.get_style_context().add_class('tile'); cols.pack_start(left,True,True,0)
        art=Gtk.DrawingArea(); art.set_size_request(310,240); left.pack_start(art,True,True,0)
        stars=[(random.Random(i).random(),random.Random(i+300).random(),.4+(i%5)*.2) for i in range(95)]
        born=time.monotonic()
        def draw(w,cr):
            width=w.get_allocated_width(); height=w.get_allocated_height(); t=time.monotonic()-born
            base,acc,_,_=palette_cache[0]; ar,ag,ab=(x/255 for x in acc)
            cr.set_source_rgb(.025,.025,.045); cr.paint()
            for x,y,r in stars:
                cr.set_source_rgba(.8,.85,1,.23+.35*(1+math.sin(t*.7+x*20))/2); cr.arc(x*width,y*height,r,0,math.tau); cr.fill()
            cx,cy=width/2,height/2; r=min(width,height)*.225
            cr.save(); cr.translate(cx,cy)
            glow=cairo.RadialGradient(0,0,r*.9,0,0,r*2.7); glow.add_color_stop_rgba(0,ar,ag,ab,.35); glow.add_color_stop_rgba(1,ar,ag,ab,0); cr.set_source(glow); cr.arc(0,0,r*2.7,0,math.tau); cr.fill()
            def disk(front):
                cr.save(); cr.rotate(-.28); cr.scale(1,.37)
                for i in range(10):
                    rr=r*(1.15+i*.13); cr.set_line_width(4.5); cr.set_source_rgba(ar,ag,ab,.10+.055*(9-i)); cr.arc(0,0,rr,0 if front else math.pi,math.pi if front else math.tau); cr.stroke()
                for i in range(150):
                    rr=r*(1.15+(i%11)*.12); theta=(i*2.399+t*(1.3-.04*(i%11)))%math.tau
                    if (theta<math.pi)!=front: continue
                    cr.set_source_rgba(1,.86,.64,.25+.1*(i%5)); cr.arc(math.cos(theta)*rr,math.sin(theta)*rr,1.1+(i%3)*.5,0,math.tau); cr.fill()
                cr.restore()
            disk(False); cr.set_source_rgb(.006,.006,.012); cr.arc(0,0,r,0,math.tau); cr.fill_preserve(); cr.set_source_rgba(ar,ag,ab,.8); cr.set_line_width(1.4); cr.stroke(); disk(True); cr.restore(); return False
        palette_cache=[palette(s)]
        art.connect('draw',draw); GLib.timeout_add(33,lambda:(art.queue_draw() or True))
        left.pack_start(label('EVENT HORIZON   /   LIVE','muted'),False,False,0)
        swatches=Gtk.Box(spacing=8); left.pack_start(swatches,False,False,0)
        def refresh_swatches():
            palette_cache[0]=palette(s)
            for child in swatches.get_children(): swatches.remove(child)
            for color in palette_cache[0]:
                l=Gtk.Label(); l.set_markup(f'<span foreground="{rgb(color)}" size="xx-large">●</span>'); swatches.pack_start(l,False,False,0)
            swatches.show_all()
        refresh_swatches()
        def pick():
            proc=spawn([PYTHON,str(SELF),'--wallpaper'],D/'singularity-launch.log')
            if not proc: return
            def check():
                if proc.poll() is None: return True
                s.update(state()); style(); refresh_swatches(); return False
            GLib.timeout_add(250,check)
        left.pack_start(button('Escolher wallpaper…',pick),False,False,0)
        right=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10); cols.pack_start(right,True,True,0)
        for key,title in [('adaptive','Tema adaptativo'),('blur','Glass blur'),('animations','Animações')]:
            row=Gtk.Box(spacing=6); row.pack_start(label(title),True,True,0); sw=Gtk.Switch(); sw.set_active(s[key]); sw.connect('notify::active',lambda w,p,k=key:s.__setitem__(k,w.get_active())); row.pack_end(sw,False,False,0); right.pack_start(row,False,False,0)
        for key,title,lo,hi in [('opacity','Opacidade da barra (%)',35,95),('terminal','Opacidade do terminal (%)',40,100),('radius','Bordas (px)',0,32),('gaps','Espaçamento (px)',0,40)]:
            right.pack_start(label(title),False,False,0); scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,lo,hi,1); scale.set_digits(0); scale.set_value(s[key]); scale.connect('value-changed',lambda w,k=key:s.__setitem__(k,int(w.get_value()))); right.pack_start(scale,False,False,0)
        right.pack_start(button('Monitor e frequência',lambda:spawn(['wdisplays'])),False,False,0)
        def commit(): s['live_wallpaper']=state().get('live_wallpaper'); apply(s); style(); refresh_swatches()
        b=button('Aplicar configurações',commit); b.get_style_context().add_class('suggested-action'); right.pack_end(b,False,False,0)
    win.show_all(); Gtk.main()

if __name__=='__main__':
    mode='--install' if '--install' in sys.argv else (sys.argv[1] if len(sys.argv)>1 else '--settings')
    if mode=='--install': install()
    elif mode=='--restore': restore(sys.argv[2])
    elif mode=='--start': start()
    elif mode=='--sync':
        apply(state())
        if in_mango(): restart_wall()
    elif mode in ('--menu','--launcher','--wallpaper'): overlay_gui(mode)
    elif mode=='--settings': gui(mode)
    elif mode=='--lock': sys.exit(lock_screen())
    elif mode=='--record-toggle': record_toggle()
    elif mode=='--record-worker': record_worker(Path(sys.argv[2]))
    elif mode=='--record-status': record_status()
    elif mode=='--files':
        os.execvp('ski' if ski_available() else 'thunar',['ski' if ski_available() else 'thunar'])
    else: sys.exit('Opção desconhecida')
