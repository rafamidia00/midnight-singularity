import importlib.util, tempfile, sys, types, subprocess, json, os
from pathlib import Path
from unittest.mock import patch
p=Path(__file__).resolve().parent/'install.py'
spec=importlib.util.spec_from_file_location('midnight',p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for family,manager in [('fedora','dnf'),('nobara','dnf'),('arch','pacman'),('cachyos','pacman'),('debian','apt'),('ubuntu','apt'),('linuxmint','apt'),('opensuse-tumbleweed','zypper'),('nixos',None)]: assert m.detect_manager({'ID':family})==manager
print('PASS: 9 distro profiles')
for expected in ('colors-dark','colors.dark','colors'):
 def run(args,**kw): return subprocess.CompletedProcess(args,0 if f'[{expected}]' in Path(args[-1]).read_text() else 1,'','')
 with patch.object(m.subprocess,'run',side_effect=run): assert m.foot_color_section()==expected
print('PASS: 3 Foot section variants (mock parser)')
monitor='''HDMI-A-3 "KTC"\n  Enabled: yes\n  Modes:\n    1920x1080 px, 60.000000 Hz (current)\n    1920x1080 px, 239.723007 Hz\n    1280x720 px, 300.000000 Hz\n  Position: 0,0\n  Transform: normal\n  Scale: 1.000000\n'''
with patch.object(m,'in_mango',return_value=True),patch.object(m.subprocess,'check_output',return_value=monitor),patch.object(m.sys.stdin,'isatty',return_value=True),patch('builtins.input',return_value='s'):
 rules=m.monitor_rules(); assert len(rules)==1 and '239.723007' in rules[0] and '300.000000' not in rules[0]
print('PASS: max-refresh mode selection (mock output)')
gi=types.ModuleType('gi'); gi.require_version=lambda *a:None; gi.require_foreign=lambda *a:None; repo=types.ModuleType('gi.repository'); repo.Gtk=object(); gi.repository=repo
sys.modules['gi']=gi; sys.modules['gi.repository']=repo
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)/'mango'/'midnight'; old_d=m.D; old_files=m.FILES
 m.D=d; m.C=d.parent/'config.conf'; m.SELF=d/'singularity.py'; m.WALL=d/'wallpaper.png'; m.STATE=d/'singularity.json'; m.BAR=d/'waybar.jsonc'; m.CSS=d/'waybar.css'; m.FILES=[d.parent/'config.conf' if f==old_d.parent/'config.conf' else d/f.name for f in old_files]
 m.OPT=m.options(['--keyboard','br']); m.default_config=lambda:'bind=SUPER,r,reload_config\nxkb_rules_layout=us\nmonitor_rule=name:^DP-9$,width:2560,height:1440,refresh:165,x:0,y:0,scale:1\n'
 with patch.object(m.shutil,'which',return_value='/usr/bin/mock'),patch.object(m,'in_mango',return_value=False),patch.object(m,'foot_color_section',return_value='colors-dark'):
  m.install(); original=m.C.read_text(); assert 'xkb_rules_layout=br' in original and 'DP-9' in original and 'HDMI-A-3' not in original
  assert m.WALL.exists() and '[colors-dark]' in (d/'foot.ini').read_text()
  for f in d.glob('*.sh'): subprocess.run(['bash','-n',str(f)],check=True)
  subprocess.run(['bash','-n',str(d/'bashrc')],check=True)
  m.OPT=m.options([]); m.install(); assert m.C.read_text()==original
  assert m.C.read_text().count('bindn=SUPER+CTRL,r,')==1
  backups=sorted((d/'singularity-backups').iterdir()); m.restore(backups[-1],live=False); assert m.C.read_text()==original
  m.restore(backups[0],live=False); assert not m.C.exists() and not m.WALL.exists()
print('PASS: simulated install, reinstallation, bash syntax, and rollback')

# Exercise actual FFmpeg decoding when available and mock only the Wayland renderer.
import shutil, socket
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp); m.D=d; m.WALL=d/'wallpaper.png'; m.STATE=d/'singularity.json'
 source=d/'sample.mp4'; static=d/'static.png'
 m.Image.new('RGB',(32,32),(22,120,210)).save(static)
 assert m.is_video(source) and m.is_video(d/'clip.GIF') and not m.is_video(static)
 if shutil.which('ffmpeg'):
  subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=red:s=64x48:r=12','-t','0.5','-c:v','mpeg4',str(source)],check=True)
  m.video_frame(source,d/'poster.png','480:270')
  with m.Image.open(d/'poster.png') as im:
   assert im.size[0]<=480 and im.size[1]<=270 and im.convert('RGB').getpixel((10,10))[0]>180
  def fake_apply(s): m.save(s)
  actual=shutil.which
  with patch.object(m,'apply',side_effect=fake_apply),patch.object(m,'restart_wall',return_value=True),patch.object(m.shutil,'which',side_effect=lambda n:'/usr/bin/mpvpaper' if n=='mpvpaper' else actual(n)):
   assert m.select_wallpaper(source); assert m.live_source()==source
   assert m.select_wallpaper(static); assert m.live_source() is None
  print('PASS: real FFmpeg frame extraction; video/image state transition')
  m.save({'live_wallpaper':str(source)})
  with patch.object(m,'stop'),patch.object(m.shutil,'which',return_value='/usr/bin/mpvpaper'),patch.object(m,'spawn') as spawn:
   spawn.return_value.wait.side_effect=subprocess.TimeoutExpired('mpvpaper',.7)
   assert m.restart_wall(); assert spawn.call_args.args[0][-2:]==['ALL',str(source)]
   spawn.reset_mock(); spawn.return_value.wait.side_effect=None; spawn.return_value.wait.return_value=1
   assert not m.restart_wall(); assert spawn.call_args.args[0][0]=='swaybg'
  print('PASS: mocked live renderer and startup fallback')
 else: print('SKIP: FFmpeg decoding test (FFmpeg unavailable)')
 with patch.dict(os.environ,{'XDG_RUNTIME_DIR':str(d),'WAYLAND_DISPLAY':'test-51'}):
  lock,server=m.wallpaper_toggle_socket()
  assert m.wallpaper_toggle_socket() is None
  assert server.recv(32)==b'close'
  server.close(); lock.close()
  lock,server=m.wallpaper_toggle_socket(); server.close(); lock.close()
 print('PASS: real Unix socket toggle and stale-socket recovery')

# Real image decoding and hue matching. No GTK display is needed.
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for label,rgb,hue in [('red',(240,15,15),0),('blue',(10,20,240),.66),('neutral',(170,170,170),-1)]:
  p=d/(label+'.jpg'); m.Image.new('RGB',(3840,2160),rgb).save(p)
  im,tone=m.carousel_image(p)
  assert im.width<=640 and im.height<=400 and m.carousel_matches(tone,hue)
  assert m.carousel_matches(tone,None)
  if label!='neutral': assert not m.carousel_matches(tone,-1)
 assert not m.carousel_matches(None,0)
 print('PASS: real 4K thumbnail downscaling and hue filtering')
 if shutil.which('ffmpeg'):
  import time
  out=d/'preview.gif'
  args=['-f','lavfi','-i','color=c=blue:s=64x48:r=8','-t','.5'.replace('.5','0.5'),'-loop','0',str(out)]
  assert m.carousel_ffmpeg(args,lambda:False) and out.exists()
  assert not m.carousel_ffmpeg(args,lambda:True)
  started=time.monotonic()
  assert not m.carousel_ffmpeg(['-re','-f','lavfi','-i','color=c=red:s=64x48:r=8','-t','10','-f','null','-'],lambda:time.monotonic()-started>.2)
  assert time.monotonic()-started<2
  print('PASS: real FFmpeg generation and cancellation of active process')
