"""FIN360 local desktop launcher. Standard library only; no data modifications."""
from __future__ import annotations
import argparse, os, socket, subprocess, sys, time, urllib.request, webbrowser
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent

@dataclass(frozen=True)
class App:
    key: str
    title: str
    folder: str
    script: str
    port: int
    required: tuple[str, ...]
    description: str

APPS = (
    App('m1', 'Module 1 | Financial intelligence', 'FIN360_AI_Stage12', 'app.py', 8511,
        ('data/output/fin360.sqlite',), 'Valuation, forecasts, M&A, LBO and Monte Carlo risk'),
    App('m2_uci', 'Module 2 | Genuine UCI research + credit risk', 'FIN360_Module2_Final', 'streamlit_app_uci.py', 8512,
        ('output/fin360.sqlite', 'output/workflow/demo.sqlite', 'uci_integrated/fin360_uci.sqlite'), 'Upgraded nine-workspace dashboard with genuine research'),
    App('m2_base', 'Module 2 | Original credit risk', 'FIN360_Module2_Final', 'streamlit_app.py', 8513,
        ('output/fin360.sqlite', 'output/workflow/demo.sqlite'), 'Eight-workspace original synthetic baseline'),
)

@dataclass(frozen=True)
class Resource:
    group: str
    title: str
    relative: str
    description: str = ''
    def path(self, root): return root / self.relative

M1='FIN360_AI_Stage12/'
M2='FIN360_Module2_Final/'
U=M2+'uci_integrated/'
RESOURCES = (
    Resource('Module 1','Power BI saved report', M1+'FIN360_Module1_Valuation.pbix','8-page valuation report'),
    Resource('Module 1','Power BI editable project','FIN360_PowerBI_Module1/FIN360_Module1_Valuation.pbip','Native project; keep companion folders'),
    Resource('Module 1','Excel financial master', M1+'data/source/FIN360_AI_Stage_11_Research_Master.xlsx','Corrected Stage 11 workbook used by Stage 12'),
    Resource('Module 1','Investment research report (PDF)', M1+'docs/FIN360_AI_Stage_11_Investment_Research_Report.pdf'),
    Resource('Module 1','Offline dashboard (HTML)', M1+'docs/offline_dashboard.html','Static data snapshot; no Streamlit needed'),
    Resource('Module 1','Database, CSV datasets and output', M1+'data/output'),
    Resource('Module 1','SQL queries', M1+'sql/queries.sql'),
    Resource('Module 1','Power BI build guide', M1+'powerbi/README.md'),
    Resource('Module 1','Data dictionary', M1+'docs/data_dictionary.md'),
    Resource('Module 1','Project README', M1+'README.md'),
    Resource('Module 1','Entire project folder', M1),
    Resource('Module 2','Power BI saved genuine research report', M2+'FIN360_Module2_Genuine_Research.pbix'),
    Resource('Module 2','Power BI editable research project','FIN360_PowerBI_Research/FIN360_Genuine_Research.pbip'),
    Resource('Module 2','Optional baseline Power BI report', M2+'FIN360_Module2_Credit_Risk.pbix','Only available if built and saved separately'),
    Resource('Module 2','Excel genuine research master', U+'FIN360_Module2_Genuine_Research_Master.xlsx','111-sheet copy if Excel import completed'),
    Resource('Module 2','Excel original Stage 10 master', M2+'source/stage10_master.xlsx','107-sheet original baseline'),
    Resource('Module 2','Excel Stage 9 source', M2+'source/stage9_master.xlsx'),
    Resource('Module 2','Baseline Power BI datasets', M2+'output/powerbi'),
    Resource('Module 2','Baseline SQL reports', M2+'output/sql_reports'),
    Resource('Module 2','SQL queries', M2+'sql/reports.sql'),
    Resource('Module 2','Baseline database and outputs', M2+'output'),
    Resource('Module 2','Power BI build guide', M2+'powerbi/README.md'),
    Resource('Module 2','Data dictionary', M2+'docs/data_dictionary.md'),
    Resource('Module 2','Verification report', M2+'docs/verification.txt'),
    Resource('Module 2','Project README', M2+'README.md'),
    Resource('Module 2','Entire project folder', M2),
    Resource('Genuine research','Taiwan model summary', M2+'legacy/stage3/output_uci/summary.json'),
    Resource('Genuine research','Taiwan model metrics', M2+'legacy/stage3/output_uci/metrics.csv'),
    Resource('Genuine research','Taiwan training outputs', M2+'legacy/stage3/output_uci'),
    Resource('Genuine research','German model summary', M2+'legacy/stage8/output_uci/summary.json'),
    Resource('Genuine research','German model metrics', M2+'legacy/stage8/output_uci/metrics.csv'),
    Resource('Genuine research','German SHAP feature importance', M2+'legacy/stage8/output_uci/shap_global.csv'),
    Resource('Genuine research','German training outputs', M2+'legacy/stage8/output_uci'),
    Resource('Genuine research','Integration manifest', U+'manifest.json'),
    Resource('Genuine research','Integrated database and outputs', U),
    Resource('Genuine research','Integrated Power BI datasets', U+'powerbi'),
    Resource('Genuine research','Integrated Excel import datasets', U+'excel'),
    Resource('Genuine research','Integration guide', M2+'README_UCI.txt'),
    Resource('Genuine research','Research DAX measures', M2+'research_measures.dax'),
)


def interpreter(root, app):
    return root / app.folder / '.venv' / 'Scripts' / 'python.exe'


def missing(root, app):
    folder=root/app.folder
    return [p for p in (interpreter(root,app),folder/app.script,*(folder/r for r in app.required)) if not p.is_file()]


def choose_port(preferred):
    """Probe a local bind, then close immediately. Popen still handles a possible race."""
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(('127.0.0.1',port))
                return sock.getsockname()[1]
            except OSError:
                if port == 0: raise
    raise RuntimeError('No available port')


def command(root,app,port):
    return [str(interpreter(root,app)), '-m','streamlit','run',app.script,
            '--server.address','127.0.0.1','--server.port',str(port),
            '--server.headless','true','--browser.gatherUsageStats','false']


def healthy(port):
    try:
        # Never send local health probes through a corporate HTTP proxy.
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f'http://127.0.0.1:{port}/_stcore/health', timeout=.25) as r:
            return r.status == 200 and r.read(64).strip().lower()==b'ok'
    except (OSError, ValueError): return False


@dataclass
class Session:
    app: App
    process: object
    port: int
    log: Path
    started: float
    opened: bool=False
    @property
    def url(self): return f'http://127.0.0.1:{self.port}'


class Manager:
    def __init__(self,root,logs):
        self.root=Path(root).resolve(); self.logs=Path(logs); self.sessions={}; self.last_logs={}
    def running(self,key):
        s=self.sessions.get(key)
        return s is not None and s.process.poll() is None
    def start(self,app):
        if self.running(app.key): return self.sessions[app.key]
        if app.key.startswith('m2_') and any(self.running(a.key) for a in APPS if a.key.startswith('m2_') and a.key!=app.key):
            raise RuntimeError('Stop the other Module 2 dashboard first. Both use the same simulated workflow database.')
        absent=missing(self.root,app)
        if absent: raise FileNotFoundError('Missing required files:\n'+'\n'.join(map(str,absent)))
        self.logs.mkdir(parents=True,exist_ok=True)
        port=choose_port(app.port)
        log=self.logs/f'{app.key}_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.log'
        env=os.environ.copy(); env.pop('FIN360_OUTPUT',None); env['PYTHONUNBUFFERED']='1'
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
        with log.open('wb') as out:
            p=subprocess.Popen(command(self.root,app,port),cwd=self.root/app.folder,env=env,
                               stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,creationflags=flags)
        s=Session(app,p,port,log,time.monotonic());self.sessions[app.key]=s;self.last_logs[app.key]=log
        return s
    def stop(self,key):
        s=self.sessions.get(key)
        if s is None or s.process.poll() is not None: return
        if os.name=='nt':
            # Target only the exact child tree launched by this instance, never all Python processes.
            result=subprocess.run(['taskkill.exe','/PID',str(s.process.pid),'/T','/F'],capture_output=True,text=True,timeout=12,
                                  creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode and s.process.poll() is None: raise RuntimeError(result.stderr or result.stdout or 'Unable to stop managed process')
        else:
            s.process.terminate()
        try: s.process.wait(timeout=8)
        except subprocess.TimeoutExpired: raise RuntimeError('Process did not stop. Inspect its log or Task Manager.')
    def stop_all(self):
        for key in list(self.sessions): self.stop(key)
    def status(self,app):
        s=self.sessions.get(app.key)
        if s:
            code=s.process.poll()
            if code is not None: return f'Stopped (exit {code})' if code == 0 else f'Stopped (exit {code}); see log'
            if healthy(s.port): return f'Running · {s.url}'
            if time.monotonic()-s.started>45:return 'Starting slowly · inspect log'
            return 'Starting…'
        return 'Missing required files' if missing(self.root,app) else 'Ready to start'


def open_local(path):
    path=Path(path)
    if not path.exists(): raise FileNotFoundError(str(path))
    if os.name!='nt': raise RuntimeError('Open-file buttons are intended for Windows.')
    if path.is_file() and path.suffix.lower() in ('.md','.txt','.json','.sql','.dax','.log','.py'):
        subprocess.Popen(['notepad.exe',str(path)])
    else: os.startfile(str(path))


def run_gui(manager):
    import tkinter as tk
    from tkinter import ttk, messagebox
    root=tk.Tk();root.title('FIN360 AI | Desktop Control Centre');root.geometry('1080x735');root.minsize(840,610)
    root.configure(bg='#f0f3f7')
    style=ttk.Style(root);style.theme_use('clam')
    style.configure('TFrame',background='#f0f3f7');style.configure('Card.TFrame',background='#ffffff')
    style.configure('TLabel',background='#f0f3f7',foreground='#1c3047',font=('Segoe UI',10))
    style.configure('Card.TLabel',background='#ffffff',foreground='#20364f',font=('Segoe UI',10))
    style.configure('CardTitle.TLabel',background='#ffffff',foreground='#16324f',font=('Segoe UI Semibold',13))
    style.configure('TButton',font=('Segoe UI',10),padding=(10,6));style.configure('Primary.TButton',background='#126b73',foreground='white')
    style.map('Primary.TButton',background=[('active','#0d545b')],foreground=[('active','white')])
    style.configure('TNotebook.Tab',font=('Segoe UI Semibold',10),padding=(14,8))
    style.configure('Treeview',font=('Segoe UI',10),rowheight=29);style.configure('Treeview.Heading',font=('Segoe UI Semibold',10))
    banner=tk.Frame(root,bg='#16324f');banner.pack(fill='x')
    tk.Label(banner,text='FIN360 AI',font=('Segoe UI Semibold',25),bg='#16324f',fg='white').pack(anchor='w',padx=24,pady=(14,0))
    tk.Label(banner,text='DESKTOP CONTROL CENTRE  /  Financial valuation · Credit intelligence · Genuine research',font=('Segoe UI',10),bg='#16324f',fg='#d1e5ed').pack(anchor='w',padx=25,pady=(1,15))
    book=ttk.Notebook(root);book.pack(fill='both',expand=True,padx=16,pady=12)
    apps=ttk.Frame(book,padding=12);book.add(apps,text='Applications')
    status_vars={}
    def handle(fn):
        try: return fn()
        except Exception as ex: messagebox.showerror('FIN360 AI',str(ex),parent=root)
    def start(a):
        def action():
            s=manager.start(a)
            if healthy(s.port):webbrowser.open(s.url);s.opened=True
            status_vars[a.key].set('Starting…' if not s.opened else 'Running · '+s.url)
        handle(action)
    def browse(a):
        s=manager.sessions.get(a.key)
        if manager.running(a.key) and healthy(s.port):webbrowser.open(s.url)
        else:messagebox.showinfo('FIN360 AI','Start the application and wait until its status says Running.',parent=root)
    def stop(a):
        if manager.running(a.key) and messagebox.askyesno('Stop application?', 'This stops only the managed server. Finish any simulated review or export first. Continue?',parent=root):handle(lambda:manager.stop(a.key))
    def log(a):
        p=manager.last_logs.get(a.key)
        if p:handle(lambda:open_local(p))
        else:messagebox.showinfo('FIN360 AI','No log yet. Start this application first.',parent=root)
    ttk.Label(apps,text='Launch a dashboard. The browser opens when its local server responds.').pack(anchor='w',pady=(0,5))
    ttk.Label(apps,text='Close old manually launched Module 2 servers first (Ctrl+C in their CMD windows).',wraplength=800).pack(anchor='w',pady=(0,8))
    for a in APPS:
        card=ttk.Frame(apps,style='Card.TFrame',padding=12);card.pack(fill='x',pady=5)
        ttk.Label(card,text=a.title,style='CardTitle.TLabel').pack(anchor='w')
        ttk.Label(card,text=a.description,style='Card.TLabel').pack(anchor='w',pady=(2,3))
        v=tk.StringVar(value=manager.status(a));status_vars[a.key]=v
        ttk.Label(card,textvariable=v,style='Card.TLabel').pack(anchor='w')
        buttons=ttk.Frame(card,style='Card.TFrame');buttons.pack(anchor='w',pady=(6,0))
        for txt,fn,sty in [('Start / open',lambda a=a:start(a),'Primary.TButton'),('Open browser',lambda a=a:browse(a),'TButton'),('Stop',lambda a=a:stop(a),'TButton'),('View log',lambda a=a:log(a),'TButton')]:
            ttk.Button(buttons,text=txt,command=fn,style=sty).pack(side='left',padx=(0,7))
    files=ttk.Frame(book,padding=10);book.add(files,text='Workbooks, reports & resources')
    ttk.Label(files,text='Choose a module or all resources. Double-click a row to open it.').pack(anchor='w')
    group=tk.StringVar(value='All resources');filterbar=ttk.Frame(files);filterbar.pack(fill='x',pady=8)
    selector=ttk.Combobox(filterbar,textvariable=group,values=['All resources','Module 1','Module 2','Genuine research'],state='readonly',width=22);selector.pack(side='left')
    ttk.Button(filterbar,text='Refresh file status',command=lambda:populate()).pack(side='left',padx=8)
    container=ttk.Frame(files);container.pack(fill='both',expand=True)
    tree=ttk.Treeview(container,columns=('group','status','name'),show='headings',selectmode='browse')
    for col,head,width in [('group','Area',130),('status','Status',85),('name','Resource',500)]:tree.heading(col,text=head);tree.column(col,width=width,anchor='w')
    scroll=ttk.Scrollbar(container,orient='vertical',command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');tree.pack(side='left',fill='both',expand=True)
    tree.tag_configure('missing',foreground='#9a4d13');tree.tag_configure('ready',foreground='#21455d')
    details=tk.StringVar(value='Select a row to see its file path.');ttk.Label(files,textvariable=details,wraplength=900).pack(anchor='w',pady=8)
    def selected():
        ids=tree.selection();return RESOURCES[int(ids[0])] if ids else None
    def populate(*args):
        tree.delete(*tree.get_children()); details.set('Select a row to see its file path.')
        for i,r in enumerate(RESOURCES):
            if group.get() not in ('All resources',r.group):continue
            exists=r.path(manager.root).exists(); tree.insert('','end',iid=str(i),values=(r.group,'Ready' if exists else 'Missing',r.title),tags=('ready' if exists else 'missing',))
    def detail(*args):
        r=selected()
        if r:details.set(str(r.path(manager.root))+'\n'+r.description)
    def open_selected(*args):
        r=selected()
        if r:handle(lambda:open_local(r.path(manager.root)))
    def open_parent():
        r=selected()
        if r:
            p=r.path(manager.root);handle(lambda:open_local(p if p.is_dir() else p.parent))
    def copy_path():
        r=selected()
        if r:root.clipboard_clear();root.clipboard_append(str(r.path(manager.root)));root.update_idletasks()
    selector.bind('<<ComboboxSelected>>',populate);tree.bind('<<TreeviewSelect>>',detail);tree.bind('<Double-1>',open_selected)
    foot=ttk.Frame(files);foot.pack(fill='x');ttk.Button(foot,text='Open selected',command=open_selected,style='Primary.TButton').pack(side='left');ttk.Button(foot,text='Open containing folder',command=open_parent).pack(side='left',padx=7);ttk.Button(foot,text='Copy path',command=copy_path).pack(side='left')
    populate()
    help_page=ttk.Frame(book,padding=18);book.add(help_page,text='Help & diagnostics')
    for t in ['Project root: '+str(manager.root),'No project files are installed, updated, recalculated or retrained by this launcher.','Streamlit servers listen on 127.0.0.1 only. Default ports: 8511 / 8512 / 8513. Occupied ports get a free local alternative.','Stop closes only servers launched by this window. Stop is a forced process-tree termination on Windows; finish any review/export first.','Missing files are listed in the Resources tab. The optional baseline PBIX and genuine Excel master may not exist.','Power BI refresh still uses the original CSV locations. Do not move or delete the project folders.','Historical / hypothetical / synthetic / genuine retail research boundaries remain unchanged. No real loan approvals.']:
        ttk.Label(help_page,text=t,wraplength=870).pack(anchor='w',pady=(0,11))
    ttk.Button(help_page,text='Open FIN360_AI folder',command=lambda:handle(lambda:open_local(manager.root))).pack(anchor='w',pady=3)
    ttk.Button(help_page,text='Open launcher logs',command=lambda:handle(lambda:(manager.logs.mkdir(exist_ok=True),open_local(manager.logs)))).pack(anchor='w',pady=3)
    ttk.Button(help_page,text='Open launcher guide',command=lambda:handle(lambda:open_local(HERE/'README.txt'))).pack(anchor='w',pady=3)
    ttk.Label(root,text='LOCAL EDUCATIONAL PLATFORM  •  No actual lending decision  •  '+str(manager.root)).pack(anchor='w',padx=19,pady=(0,10))
    def tick():
        for a in APPS:
            status=manager.status(a);status_vars[a.key].set(status);s=manager.sessions.get(a.key)
            if s and not s.opened and status.startswith('Running'):
                s.opened=True;webbrowser.open(s.url)
        root.after(1200,tick)
    def close():
        if any(manager.running(a.key) for a in APPS):
            if not messagebox.askokcancel('Close FIN360 AI','Stop the managed servers and close the launcher? Finish any reviews/exports first.',parent=root):return
            try:manager.stop_all()
            except Exception as ex:messagebox.showerror('Stop failed',str(ex),parent=root);return
        root.destroy()
    root.protocol('WM_DELETE_WINDOW',close);root.after(200,tick);root.mainloop()


def run_console(manager):
    print('FIN360 AI | Console fallback')
    try:
        while True:
            print('\nApplications:')
            for i,a in enumerate(APPS,1):print(f'{i}. {a.title} — {manager.status(a)}')
            print('S1/S2/S3 = stop app | R = resources | L = logs | Q = quit')
            choice=input('Choose: ').strip().lower()
            try:
                if choice in ('1','2','3'):
                    a=APPS[int(choice)-1];s=manager.start(a)
                    for _ in range(120):
                        if s.process.poll() is not None:break
                        if healthy(s.port):webbrowser.open(s.url);s.opened=True;break
                        time.sleep(.5)
                    print(manager.status(a), 'Log:',s.log)
                elif choice in ('s1','s2','s3'):
                    if input('Finish any review/export first. Stop? [y/N] ').lower()=='y':manager.stop(APPS[int(choice[1])-1].key)
                elif choice=='r':
                    for i,r in enumerate(RESOURCES,1):print(f'{i}. {r.group} | {r.title} | {"Ready" if r.path(manager.root).exists() else "Missing"}')
                    n=input('Resource number (Enter to return): ').strip()
                    if n.isdigit() and 1<=int(n)<=len(RESOURCES):open_local(RESOURCES[int(n)-1].path(manager.root))
                elif choice=='l':manager.logs.mkdir(exist_ok=True);open_local(manager.logs)
                elif choice=='q':
                    if any(manager.running(a.key) for a in APPS) and input('Stop managed apps and quit? [y/N] ').lower()!='y':continue
                    manager.stop_all();break
            except Exception as ex:print('ERROR:',ex)
    except KeyboardInterrupt:
        print('\nStopping managed servers.');manager.stop_all()


def diagnostics(root):
    print('Root:',root)
    for a in APPS:
        absent=missing(root,a);print(a.title, 'READY' if not absent else 'MISSING')
        for p in absent: print('  ',p)
    for r in RESOURCES:print(('READY  ' if r.path(root).exists() else 'MISSING'), r.title, '|', r.path(root))


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=DEFAULT_ROOT);p.add_argument('--check',action='store_true');p.add_argument('--console',action='store_true');a=p.parse_args()
    manager=Manager(a.root,HERE/'logs')
    if a.check:diagnostics(manager.root);return
    if os.name!='nt':print('This desktop launcher is for Windows. Use --check to inspect paths.');return
    # OS releases the advisory lock when this process exits, including after a crash.
    import msvcrt
    with (HERE/'launcher.lock').open('a+b') as lock:
        lock.seek(0,2)
        if lock.tell()==0:lock.write(b'0');lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:print('FIN360 launcher is already open. Use its existing window.');return
        if a.console:run_console(manager)
        else:
            try:run_gui(manager)
            except ImportError:run_console(manager)
            except Exception as ex:
                # Tk initialization may fail in Store Python or noninteractive sessions.
                if type(ex).__name__=='TclError':print('Desktop UI unavailable; switching to console.',ex);run_console(manager)
                else:raise

if __name__=='__main__':main()
