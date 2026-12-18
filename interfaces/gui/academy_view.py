"""Lucy Academy companion: one existing Academy process, read-only dashboard."""
import argparse, collections, functools, json, math, os, queue, re, signal
import sqlite3, subprocess, sys, threading, time
from pathlib import Path
from contextlib import closing

BASE = Path(__file__).resolve().parents[2]
PREFIX = '@LUCY_GUI@ '
TABLES = {'lessons': ('knowledge.db','lessons'), 'verified': ('verified.db','verified_knowledge'), 'recognition': ('mastery.db','recognition_progress')}

def counts(base=BASE):
    result = {}
    for key,(filename,table) in TABLES.items():
        try:
            uri = (base/'memory'/filename).resolve().as_uri()+'?mode=ro'
            with closing(sqlite3.connect(uri,uri=True,timeout=.15)) as db:
                result[key] = db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
        except (sqlite3.Error,OSError):
            result[key] = None
    return result

def emit(kind, **data):
    print(PREFIX+json.dumps({'kind':kind,**data}),flush=True)

def phase_wrapper(fn, phase):
    @functools.wraps(fn)
    def wrapped(*a,**kw):
        emit('phase',name=phase)
        try: return fn(*a,**kw)
        except Exception:
            emit('problem',message=phase+' encountered an error'); raise
    return wrapped

class ClockProxy:
    def __init__(self, original): self.original=original
    def __getattr__(self, name): return getattr(self.original,name)
    def sleep(self, seconds):
        seconds=float(seconds)
        emit('break',seconds=seconds)
        try: return self.original.sleep(seconds)
        finally: emit('phase',name='Resuming Academy')

def worker(cycles):
    # Patch only functions in this child process before the existing coordinator imports them.
    from learning import researcher, revision_runner, academy
    for mod,phase in ((researcher,'Research and indexing'),(revision_runner,'Scheduled revision'),(academy,'Practical examination')):
        mod.run=phase_wrapper(mod.run,phase)
    from learning import night_academy as night
    if getattr(night,'time',None) is time:
        night.time=ClockProxy(time)
    elif getattr(night,'sleep',None) is time.sleep:
        night.sleep=ClockProxy(time).sleep
    else:
        print('[GUI] No recognized cooldown hook; break animation unavailable.',flush=True)
    emit('phase',name='Starting Academy')
    night.run(max_cycles=cycles)
    emit('finished')

def log_event(line):
    # Avoid treating preliminary syntax checks as evidence of mastery.
    s=line.strip(); low=s.lower()
    if re.search(r'\b(?:error|failed|failure|exception|skipped)\b',low) and (s.startswith('[') or 'traceback' in low):
        if not ('exception handling' in low or 'exceptions and' in low or '0 errors' in low):
            return 'problem'
    if re.search(r'^\[(?:exam|revision|academy|mastery)\].*\b(?:revision passed)\b',low) and 'preliminary' not in low:
        return 'recognition'
    return None

class StudyState:
    def __init__(self):
        self.phase='Starting Academy'; self.deadline=0; self.anim=collections.deque(); self.previous={}; self.session=0
    def event(self,event,now):
        k=event.get('kind')
        if k=='phase': self.phase=event['name']; self.deadline=0
        elif k=='break': self.phase='Cooldown'; self.deadline=now+max(0,event['seconds'])
        elif k=='problem': self.anim.append(('shake',1.0))
        elif k=='recognition': self.anim.append(('nod',.85))
        elif k=='finished': self.phase='Session finished'; self.deadline=0
    def update_counts(self,current):
        for k,v in current.items():
            old=self.previous.get(k)
            if v is None: continue
            if old is not None and v>old:
                if k=='lessons':
                    self.session+=v-old
                    for _ in range(min(v-old,100)): self.anim.append(('blink',.38))
                elif k=='verified': self.anim.append(('nod',.95))
                # The mastery table count alone is not proof of a passed assessment.
            self.previous[k]=v

class View:
    def __init__(self,root,cycles,demo=False):
        import tkinter as tk
        self.tk=tk; self.root=root; self.cycles=cycles; self.demo=demo; self.q=queue.Queue(); self.state=StudyState(); self.process=None; self.closing=False; self.done=False; self.active=None; self.anim_start=0; self.last_blink=time.monotonic(); self.last_poll=0; self.current={}; self.seen_reports=set((BASE/'reports/examinations').glob('*.json')); self.last_line='Awaiting Academy output'; self.full=False
        root.title('LUCY // SNAKE NEXUS SECURITY | ACADEMY'); root.configure(bg='#07110e'); root.geometry('1120x760'); root.minsize(640,540)
        self.canvas=tk.Canvas(root,bg='#07110e',highlightthickness=0); self.canvas.pack(fill='both',expand=True)
        bottom=tk.Frame(root,bg='#101e18'); bottom.pack(fill='x',side='bottom')
        self.status=tk.StringVar(value='Starting...'); tk.Label(bottom,textvariable=self.status,anchor='w',bg='#101e18',fg='#9cebb9',font=('DejaVu Sans Mono',10)).pack(side='left',fill='x',expand=True,padx=12,pady=10)
        for name,cmd in [('STOP SESSION',self.close),('FULLSCREEN',self.toggle)]: tk.Button(bottom,text=name,command=cmd,bg='#153b28',fg='#b7ffcc',activebackground='#246541',relief='flat',padx=12,pady=6).pack(side='right',padx=5)
        self.log=tk.Text(root,height=7,bg='#0b1711',fg='#9ee8b0',font=('DejaVu Sans Mono',10),wrap='word',relief='flat',state='disabled'); self.log.pack(fill='x',side='bottom',padx=12,pady=(0,8))
        root.bind('<F11>',lambda e:self.toggle()); root.bind('<Escape>',lambda e:self.exit_full()); root.protocol('WM_DELETE_WINDOW',self.close)
        if demo:
            self.state.update_counts({'lessons':572,'verified':1,'recognition':2}); self.current=dict(self.state.previous); self.state.phase='Research and indexing (DEMO)'
        else:
            self.current=counts(); self.state.update_counts(self.current); self.start()
        root.after(40,self.tick)
    def toggle(self): self.full=not self.full; self.root.attributes('-fullscreen',self.full)
    def exit_full(self): self.full=False; self.root.attributes('-fullscreen',False)
    def start(self):
        cmd=[sys.executable,'-u','-m','interfaces.gui.academy_view','--worker','--cycles',str(self.cycles)]
        self.process=subprocess.Popen(cmd,cwd=BASE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True,errors='replace')
        def read():
            try:
                for line in self.process.stdout: self.q.put(line.rstrip('\n'))
            finally: self.q.put({'exit':self.process.wait()})
        threading.Thread(target=read,daemon=True).start()
    def append(self,line):
        self.last_line=line[:200]; self.log.configure(state='normal'); self.log.insert('end',line[:1800]+'\n')
        if int(self.log.index('end-1c').split('.')[0])>120: self.log.delete('1.0','21.0')
        self.log.see('end'); self.log.configure(state='disabled')
    def close(self):
        if self.closing: return
        self.closing=True
        if self.process and self.process.poll() is None:
            self.state.phase='Stopping safely'; self.status.set('Stopping Academy process...'); self.stop_started=time.monotonic()
            try: os.killpg(self.process.pid,signal.SIGINT)
            except ProcessLookupError: pass
            self.root.after(150,self.wait_close)
        else: self.root.destroy()
    def wait_close(self):
        if self.process.poll() is not None: self.root.destroy(); return
        if time.monotonic()-self.stop_started>8:
            try: os.killpg(self.process.pid,signal.SIGTERM)
            except ProcessLookupError: pass
        if time.monotonic()-self.stop_started>12:
            try: os.killpg(self.process.pid,signal.SIGKILL)
            except ProcessLookupError: pass
        self.root.after(200,self.wait_close)
    def tick(self):
        now=time.monotonic()
        for _ in range(80):
            try: item=self.q.get_nowait()
            except queue.Empty: break
            if isinstance(item,dict):
                self.done=True; self.state.event({'kind':'finished'},now); self.append('Academy process exited: '+str(item['exit']))
                if item['exit'] and not self.closing: self.state.event({'kind':'problem'},now)
            elif item.startswith(PREFIX):
                try: self.state.event(json.loads(item[len(PREFIX):]),now)
                except (ValueError,KeyError): self.append('Invalid GUI event')
            else:
                self.append(item); kind=log_event(item)
                if kind: self.state.event({'kind':kind},now)
        if not self.demo and now-self.last_poll>=2:
            self.last_poll=now; self.current=counts(); self.state.update_counts(self.current)
            # Only explicit examination outcomes, not syntax-only laboratory passes.
            for path in (BASE/'reports/examinations').glob('*.json'):
                if path in self.seen_reports: continue
                try:
                    data=json.loads(path.read_text()); passed=data.get('passed')
                except (OSError,ValueError): continue
                self.seen_reports.add(path)
                if passed is True: self.state.event({'kind':'recognition'},now)
                elif passed is False: self.state.event({'kind':'problem'},now)
        if self.active and now-self.anim_start>=self.active[1]: self.active=None
        if not self.active and self.state.anim: self.active=self.state.anim.popleft(); self.anim_start=now
        if not self.active and now-self.last_blink>=5.5:
            self.active=('blink',.22); self.anim_start=now; self.last_blink=now
        self.draw(now)
        self.root.after(40,self.tick)
    def draw(self,now):
        c=self.canvas; c.delete('all'); w=max(c.winfo_width(),1); h=max(c.winfo_height(),1); s=min(w/960,h/520)
        ox=(w-960*s)/2; oy=(h-520*s)/2
        def P(x,y): return (ox+x*s,oy+y*s)
        def coords(vals): return [v for i in range(0,len(vals),2) for v in P(vals[i],vals[i+1])]
        def line(*a,fill='#16452e',width=1): c.create_line(*coords(a),fill=fill,width=max(1,width*s))
        def oval(x,y,x2,y2,**kw): c.create_oval(*coords((x,y,x2,y2)),**kw)
        def rect(x,y,x2,y2,**kw): c.create_rectangle(*coords((x,y,x2,y2)),**kw)
        def poly(*a,**kw): c.create_polygon(*coords(a),**kw)
        def text(x,y,t,size=12,color='#92c9a4',anchor='center',bold=False): c.create_text(*P(x,y),text=t,fill=color,anchor=anchor,font=('DejaVu Sans Mono',max(8,int(size*s)), 'bold' if bold else 'normal'))
        green='#5cff91'; dim='#276043'; dark='#10251a'; face='#122d20'; state=self.state.phase; rest=state=='Cooldown'; studying=not rest and not self.done and not self.closing
        text(24,24,'SNAKE NEXUS SECURITY  //  LUCY AI',15,green,'w',True); text(936,24,'ACADEMY  /  LIVE' if not self.demo else 'ACADEMY  /  DEMO',12,green,'e'); line(24,48,936,48,fill=dim)
        for x in (20,940): line(x,65,x,498,fill=dim)
        # Head tilt and eye motion are tied to actual session state.
        dx=0; dy=12 if studying else -12 if rest else 0; blink=1.; anim=''; glow=green
        if self.active:
            anim,dur=self.active; t=min(1,(now-self.anim_start)/dur)
            if anim=='shake': dx=13*math.sin(t*math.pi*6)*(1-t*.4); glow='#ffab66'
            elif anim=='nod': dy+=16*math.sin(t*math.pi*4); glow='#a8ffc0'
            elif anim=='blink': blink=max(.07,1-math.sin(math.pi*t)**2)
        X=480+dx; Y=252+dy; gaze=10 if studying else -9 if rest else 0
        for r in (181,169,157): oval(480-r,252-r,480+r,252+r,outline='#143524',width=max(1,int(s)))
        poly(X-125,Y-102,X-86,Y-141,X+86,Y-141,X+125,Y-102,X+137,Y+45,X+83,Y+114,X+42,Y+144,X-42,Y+144,X-83,Y+114,X-137,Y+45,fill='#0b1a13',outline=dim,width=max(1,int(3*s)))
        poly(X-108,Y-88,X-72,Y-116,X+72,Y-116,X+108,Y-88,X+118,Y+40,X+71,Y+96,X+35,Y+126,X-35,Y+126,X-71,Y+96,X-118,Y+40,fill=face,outline='#377b50',width=max(1,int(2*s)))
        for side in (-1,1):
            ex=X+side*58; ey=Y-31
            poly(ex-39,ey-15,ex+33,ey-16,ex+42,ey+8,ex+26,ey+24,ex-32,ey+23,fill='#06100b',outline=dim)
            eh=12*blink; oval(ex-23,ey+gaze-eh,ex+23,ey+gaze+eh,fill=glow,outline='')
            if blink>.3: oval(ex-6,ey+gaze-eh*.75,ex+6,ey+gaze+eh*.75,fill='#0a3820',outline='')
            line(ex-33,ey-27,ex+31,ey-27,fill=dim,width=3)
            oval(X+side*145-12,Y-30,X+side*145+12,Y+28,fill=dark,outline=dim,width=max(1,int(2*s)))
            line(X+side*104,Y+20,X+side*87,Y+63,X+side*50,Y+83,fill=dim,width=2)
        line(X,Y-14,X-9,Y+27,X+9,Y+27,fill='#44835b',width=2)
        line(X-32,Y+68,X-12,Y+73,X+12,Y+73,X+32,Y+68,fill=glow,width=2)
        oval(X-7,Y-103,X+7,Y-89,fill=glow,outline='')
        text(480,435,'REVIEW REQUIRED' if anim=='shake' else 'CHECK PASSED' if anim=='nod' else 'COOLDOWN' if rest else 'LESSON / STUDY' if studying else 'IDLE',16,glow,bold=True)
        text(480,460,state,12,'#b9f3ca');
        if rest: text(480,483,f'{max(0,math.ceil(self.state.deadline-now)):02d} SEC REMAINING',11,green)
        def metric(y,label,key):
            rect(31,y,264,y+66,fill='#0d1f15',outline='#214c33'); text(45,y+15,label,10,anchor='w'); v=self.current.get(key); text(45,y+43,'--' if v is None else str(v),25,green,'w',True)
        metric(90,'INDEXED LESSONS','lessons'); metric(171,'RECOGNITION RECORDS','recognition'); metric(252,'VERIFIED KNOWLEDGE','verified');
        text(45,354,'NEW LESSONS / SESSION',10,anchor='w'); text(45,382,str(self.state.session),24,green,'w',True)
        text(711,103,'LIVE EXPRESSIONS',11,green,'w',True)
        for i,t in enumerate(('LOOK DOWN  /  studying','LOOK UP    /  cooldown','BLINK      /  new lesson','SHAKE NO   /  error','NOD YES    /  passed check')): text(711,131+i*31,t,10,anchor='w')
        text(711,320,'Recognition != mastery',10,anchor='w'); text(711,342,'References != verified facts',10,anchor='w');
        line(24,503,936,503,fill=dim)
        self.status.set(f'{state} | {self.last_line[:100]}')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--cycles',type=int,default=100); p.add_argument('--worker',action='store_true'); p.add_argument('--demo',action='store_true'); a=p.parse_args()
    if not 1<=a.cycles<=100: p.error('cycles must be 1..100')
    if a.worker: worker(a.cycles); return
    import tkinter as tk
    try: root=tk.Tk()
    except tk.TclError as exc: raise SystemExit('Cannot open desktop display: '+str(exc))
    View(root,a.cycles,a.demo); root.mainloop()
if __name__=='__main__': main()
