#!/usr/bin/env python3
"""Downlink • single-video YouTube downloader for Linux and Windows."""
import os, re, sys, shutil, signal, subprocess as sp, tempfile, threading, queue, json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

VIDEO = {'MP4':'libx264 -preset veryfast -crf 19', 'MKV':'copy',
         'WebM':'libvpx-vp9 -row-mt 1 -speed 4 -crf 30 -b:v 0',
         'MOV':'libx264 -preset veryfast -crf 19', 'AVI':'mpeg4 -q:v 3',
         'WMV':'wmv2 -q:v 3', 'OGV':'libtheora -q:v 7',
         'TS':'libx264 -preset veryfast -crf 19', 'FLV':'libx264 -preset veryfast -crf 19'}
AUDIO = {'MP3':'libmp3lame -q:a 2','M4A':'aac -b:a 192k','WAV':'pcm_s16le',
         'FLAC':'flac','Opus':'libopus -b:a 160k','OGG':'libvorbis -q:a 6',
         'AAC':'aac -b:a 192k','AIFF':'pcm_s16be','WMA':'wmav2 -b:a 160k -ar 44100'}
HEIGHTS = ('Best available','2160p','1440p','1080p','720p','480p','360p','240p','144p')
WINDOWS = os.name == 'nt'
FLAGS = sp.CREATE_NO_WINDOW if WINDOWS else 0
DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'downlink'
ENV = DATA/'venv'

def canonical(raw):
    raw=raw.strip()
    u=urlsplit(raw if '://' in raw else 'https://'+raw)
    parts=u.path.strip('/').split('/')
    vid=''
    if u.scheme in ('http','https'):
        if u.hostname in ('youtu.be','www.youtu.be'):
            vid=parts[0]
        elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com','www.youtube-nocookie.com'):
            if parts[0]=='watch':
                vid=parse_qs(u.query).get('v',[''])[0]
            elif len(parts)>1 and parts[0] in ('shorts','live','embed','v'):
                vid=parts[1]
    if not re.fullmatch(r'[a-zA-Z0-9_-]{11}',vid):
        raise ValueError('Paste a YouTube video or Shorts link.')
    return 'https://www.youtube.com/watch?v='+vid

class Cancelled(Exception): pass

class Job:
    def __init__(self,report):
        self.report=report
        self.stop=threading.Event()
        self.tools=None

    def tool(self,name):
        if WINDOWS and self.tools: return self.tools/(name+'.exe')
        if self.tools and name in ('ffmpeg','ffprobe'): return self.tools/name
        return name

    def check(self):
        if self.stop.is_set(): raise Cancelled()

    def run(self,cmd,handle=None):
        self.check()
        lines=[]
        with sp.Popen(cmd, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT,
                      creationflags=FLAGS, start_new_session=not WINDOWS) as proc:
            def reader():
                for data in proc.stdout:
                    line=data.decode('utf-8',errors='replace').rstrip()
                    lines.append(line)
                    del lines[:-12]
                    if handle: handle(line)
            thread=threading.Thread(target=reader,daemon=True)
            thread.start()
            while proc.poll() is None:
                if self.stop.wait(.1):
                    if WINDOWS:
                        sp.run([str(Path(os.environ['SystemRoot'])/'System32/taskkill.exe'),
                                '/PID',str(proc.pid),'/T','/F'],creationflags=FLAGS,
                               stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                        if proc.poll() is None: proc.kill()
                    else:
                        try: os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError: pass
                    proc.wait()
                    break
            thread.join()
            self.check()
            if proc.returncode:
                raise RuntimeError(next((x for x in reversed(lines) if 'ERROR:' in x), chr(10).join(lines[-4:])) or 'Command failed.')

    def setup(self,update=False):
        if WINDOWS:
            from windows_tools import install
            self.tools=install(self)
            binary=self.tool('yt-dlp')
            if update:
                self.report('Updating yt-dlp…',None)
                self.run([binary,'--ignore-config','-U'])
            return binary
        from fedora_tools import prepare
        if not shutil.which('node'): raise RuntimeError('Install Node.js 22 or newer first.')
        self.tools=prepare(self,DATA)
        binary=ENV/'bin/yt-dlp'
        if update or not binary.exists() or not (ENV/'bin/python').exists():
            self.report('Installing downloader…',None)
            if not (ENV/'bin/python').exists():
                self.run([sys.executable,'-m','venv',ENV])
            self.run([ENV/'bin/python','-m','pip','install','--upgrade','yt-dlp[default]'])
        return binary

    def convert(self,source,target,fmt):
        self.report('Preparing '+fmt+'…',None)
        meta=json.loads(sp.check_output([self.tool('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',source],creationflags=FLAGS))
        duration=float(meta['format'].get('duration',0))
        codecs={s['codec_type']:s.get('codec_name') for s in meta['streams']}
        args=[self.tool('ffmpeg'),'-nostdin','-v','error','-progress','pipe:1','-nostats','-i',source]
        if fmt in AUDIO:
            args+=['-map','0:a:0','-c:a',*AUDIO[fmt].split()]
        else:
            v=VIDEO[fmt]
            a={'MKV':'copy','WebM':AUDIO['Opus'],'AVI':AUDIO['MP3'],'WMV':AUDIO['WMA'],'OGV':AUDIO['OGG']}.get(fmt,AUDIO['AAC'])
            if v.startswith('libx264') and codecs.get('video')=='h264': v='copy'
            if a.startswith('aac') and codecs.get('audio')=='aac': a='copy'
            args+=['-map','0:v:0','-map','0:a:0?','-c:v',*v.split(),'-c:a',*a.split()]
            if v!='copy': args+=['-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p']
            if fmt in ('MP4','MOV'): args+=['-movflags','+faststart']
        def progress(line):
            m=re.match(r'out_time_us=(\d+)',line)
            if duration and m: self.report('Saving '+fmt,min(99,int(m[1])/duration/10000))
        self.run(args+[target],progress)

    def download(self,url,fmt,height,folder):
        url=canonical(url)
        binary=self.setup()
        folder.mkdir(parents=True,exist_ok=True)
        cap='' if height==HEIGHTS[0] else '[height<='+height[:-1]+']'
        spec='ba/b' if fmt in AUDIO else f'bv{cap}+ba/b{cap}'
        with tempfile.TemporaryDirectory(dir=folder,prefix='.downlink-') as tmp:
            tmp=Path(tmp)
            info=tmp/'result.json'
            self.report('Checking available streams…',None)
            def status(line):
                m=re.search(r'DL:(.*?)\|\s*([\d.]+)%',line)
                if m: self.report('Downloading '+m[1],float(m[2]))
                elif '[Merger]' in line: self.report('Combining streams…',None)
            self.run([binary,'--ignore-config','--no-playlist','--no-colors','--newline',
                '--js-runtimes',('node:'+str(self.tool('node')) if WINDOWS else 'node'),
                *(['--ffmpeg-location',str(self.tools)] if self.tools else []),
                '--encoding','utf-8','--match-filter','!is_live','-f',spec,
                '--merge-output-format','mkv','--progress-template','download:DL:%(info.ext)s|%(progress._percent_str)s',
                '--print-to-file','after_move:%(.{title,filepath})j',info,
                '--no-simulate','-o',str(tmp/'source.%(ext)s'),url],status)
            if not info.exists(): raise RuntimeError('Choose a finished video. Live streams are unsupported.')
            result=json.loads(info.read_text(encoding='utf-8'))
            title=re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',result['title']).strip('. ') or 'Video'
            limit=max(1,min(190,240-len(str(folder)))) if WINDOWS else 190
            title=title.encode()[:limit].decode(errors='ignore').rstrip('. ') or 'Video'
            if WINDOWS and re.match(r'(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:[.]|$)',title): title='_'+title
            ext='.'+fmt.lower()
            target=tmp/('converted'+ext)
            self.convert(result['filepath'],target,fmt)
            self.check()
            for i in range(10000):
                dest=folder/(title+(f' ({i})' if i else '')+ext)
                try:
                    with dest.open('xb'): pass
                except FileExistsError: continue
                try: target.replace(dest)
                except Exception:
                    dest.unlink(missing_ok=True)
                    raise
                return dest
            raise RuntimeError('Too many files with this name.')

def open_destination_folder(path):
    try:
        path.mkdir(exist_ok=True, parents=True)
        if WINDOWS:
            os.startfile(path)
        else:
            sp.Popen(['xdg-open', str(path)])
    except OSError as error:
        messagebox.showerror('Downlink', f'Could not open the save folder:\n{error}')

def main():
    root=tk.Tk()
    root.title('Downlink  •  YouTube downloader')
    bg,ink,muted,accent='#f5f6fb','#171d35','#525d75','#493aca'
    root.configure(bg=bg)
    root.option_add('*Font','{DejaVu Sans} 10')
    root.resizable(False,False)
    body=tk.Frame(root,bg=bg,padx=28,pady=24)
    body.pack()
    def label(parent,text,size=10,color=ink,bold=True):
        return tk.Label(parent,text=text,bg=bg,fg=color,font=('DejaVu Sans',size,'bold' if bold else 'normal'),anchor='w')
    def row(top=8):
        frame=tk.Frame(body,bg=bg)
        frame.pack(fill='x',pady=(top,0))
        return frame
    def button(parent,text,cmd,primary=False):
        return tk.Button(parent,text=text,command=cmd,fg='white' if primary else accent,
            bg=accent if primary else '#e7e6fa',relief='flat',cursor='hand2',padx=14,
            pady=11 if primary else 7,font=('DejaVu Sans',11 if primary else 10,'bold'))
    head=row(0)
    label(head,'↓  Downlink',22,accent).pack(side='left')
    update=button(head,'Update downloader',lambda:start(True))
    update.pack(side='right')
    label(body,'Save a YouTube video or extract its audio.',10,muted,False).pack(anchor='w',pady=(4,20))
    label(body,'YouTube link').pack(anchor='w')
    link=row()
    url=ttk.Entry(link,width=46)
    url.pack(side='left',fill='both',expand=True,padx=(0,8))
    url.focus_set()
    def paste():
        try: value=root.clipboard_get().strip()
        except tk.TclError: return
        url.delete(0,'end')
        url.insert(0,value)
    button(link,'Paste',paste).pack(side='right')
    prefs=row(18)
    def select(name,values):
        box=tk.Frame(prefs,bg=bg)
        box.pack(side='left',expand=True,fill='x')
        label(box,name).pack(anchor='w')
        field=ttk.Combobox(box,values=list(values),width=15,state='readonly')
        field.current(0)
        field.pack(anchor='w',pady=(6,0),ipady=5)
        return field
    kind=select('Save as',['Video','Audio only'])
    fmt=select('Format',VIDEO)
    quality=select('Max. resolution',HEIGHTS)
    hint=label(body,'',9,muted,False)
    hint.pack(anchor='w',pady=(9,0))
    def describe(event=None):
        hint.config(text=('MKV keeps the original streams without re-encoding.' if fmt.get()=='MKV'
            else 'Uses the best available audio stream.' if fmt.get() in AUDIO
            else 'Uses the highest available resolution within your limit.'))
    def switch(event=None):
        video=kind.current()==0
        fmt.configure(values=list(VIDEO if video else AUDIO))
        fmt.current(0)
        quality.configure(state='readonly' if video else 'disabled')
        describe()
    kind.bind('<<ComboboxSelected>>',switch)
    fmt.bind('<<ComboboxSelected>>',describe)
    describe()
    folder=tk.StringVar(value=str(Path.home()/'Downloads'))
    label(body,'Save folder').pack(anchor='w',pady=(18,0))
    location=row()
    ttk.Entry(location,textvariable=folder,state='readonly').pack(side='left',expand=True,fill='both',padx=(0,8))
    def browse():
        picked=filedialog.askdirectory(initialdir=folder.get())
        if picked: folder.set(picked)
    button(location,'Browse',browse).pack(side='right')
    action=button(body,'Download',lambda:start(False),True)
    action.pack(fill='x',pady=(22,14))
    bar=ttk.Progressbar(body,length=525)
    bar.pack(fill='x')
    status=label(body,'Ready',10,muted,False)
    status.configure(wraplength=520,justify='left')
    status.pack(anchor='w',pady=(8,0))
    foot=row(14)
    label(foot,'Only save content you have permission to download.',9,muted,False).pack(side='left')
    def open_folder():
        open_destination_folder(Path(folder.get()))
    button(foot,'Open folder',open_folder).pack(side='right')
    events=queue.Queue()
    job=None
    closing=False
    def start(upgrade):
        nonlocal job
        if job:
            job.stop.set()
            action.config(text='Cancelling…',state='disabled')
            return
        args=(url.get(),fmt.get(),quality.get(),Path(folder.get()))
        job=Job(lambda msg,pct:events.put(('progress',msg,pct)))
        action.config(text='Cancel')
        update.config(state='disabled')
        def worker():
            try:
                if upgrade:
                    job.setup(True)
                    msg='Downloader updated.'
                else:
                    path=job.download(*args)
                    msg='Saved to '+str(path)
                events.put(('done',msg,100))
            except Cancelled: events.put(('done','Cancelled',0))
            except Exception as e: events.put(('error',str(e),0))
        threading.Thread(target=worker,daemon=True).start()
    def refresh():
        nonlocal job
        while not events.empty():
            event,msg,pct=events.get()
            bar.stop()
            if pct is None:
                bar.configure(mode='indeterminate')
                bar.start(12)
            else:
                bar.configure(mode='determinate',value=pct)
            if event!='progress':
                job=None
                if closing:
                    root.destroy()
                    return
                action.config(text='Download',state='normal')
                update.config(state='normal')
                if event=='error':
                    messagebox.showerror('Downlink',msg)
                    msg='Could not finish. Check the link or try updating the downloader.'
            status.configure(text=msg+(f'  •  {pct:.0f}%' if pct is not None and event=='progress' else ''))
        root.after(100,refresh)
    def close():
        nonlocal closing
        if job:
            closing=True
            job.stop.set()
        else: root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    root.bind('<Return>',lambda e: start(False) if not job else None)
    refresh()
    if sys.argv[1:]==['--smoke-test']:
        root.update()
        root.destroy()
        job=Job(lambda *_:None)
        job.run([job.setup(),'--ignore-config','--version'])
        job.run([job.tool('node'),'--version'])
        with tempfile.TemporaryDirectory(prefix='Downlink test ') as tmp:
            source=Path(tmp)/'test.mkv'
            job.run([job.tool('ffmpeg'),'-v','error','-f','lavfi','-i','color=size=160x120',
                     '-f','lavfi','-i','anullsrc','-t','0.5','-c:v','mpeg4','-c:a','aac',source])
            for name in VIDEO | AUDIO:
                target=Path(tmp)/('sample.'+name.lower())
                job.convert(source,target,name)
                if not target.stat().st_size: raise RuntimeError(name)
        return
    root.mainloop()

if __name__=='__main__':
    if sys.argv[1:]==['--smoke-test']:
        try: main()
        except Exception:
            import traceback
            with open('smoke-error.log','w',encoding='utf-8') as log:
                traceback.print_exc(file=log)
            sys.exit(1)
    else: main()
