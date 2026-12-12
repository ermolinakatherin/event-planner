"""Запуск: python app.py. Стандартная библиотека Python."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3,json,csv,io,timeit,webbrowser,threading,sys,os
from algorithms import *
ROOT=Path(__file__).resolve().parent
EXAMPLES={'conference':SAMPLE,'small':SMALL,'cycle':CYCLE,'big':BIG}
def connect():
    db=sqlite3.connect(ROOT/'events.sqlite');db.execute('PRAGMA foreign_keys=ON');db.executescript('CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,name TEXT NOT NULL,duration INTEGER NOT NULL CHECK(duration>0));CREATE TABLE IF NOT EXISTS dependencies(predecessor_id INTEGER REFERENCES tasks(id),successor_id INTEGER REFERENCES tasks(id),PRIMARY KEY(predecessor_id,successor_id));CREATE TABLE IF NOT EXISTS settings(initialized INTEGER);');return db
def read(db):
    deps={}
    for p,s in db.execute('SELECT predecessor_id,successor_id FROM dependencies ORDER BY predecessor_id'):deps.setdefault(s,[]).append(p)
    return [(i,n,d,deps.get(i,[])) for i,n,d in db.execute('SELECT id,name,duration FROM tasks ORDER BY id')]
def save(db,tasks):
    graph(tasks)
    if len(tasks)>100:raise ValueError('Не более 100 работ')
    with db:
        db.execute('DELETE FROM dependencies');db.execute('DELETE FROM tasks');db.executemany('INSERT INTO tasks VALUES(?,?,?)',[(i,n,d) for i,n,d,p in tasks]);db.executemany('INSERT INTO dependencies VALUES(?,?)',[(j,i) for i,n,d,p in tasks for j in p])
def parse(rows):
    if not isinstance(rows,list):raise ValueError('Ожидается список задач')
    return sorted([(int(r['id']),r['name'],int(r['duration']),[int(x) for x in (r['deps'] if isinstance(r['deps'],list) else r['deps'].split(',')) if str(x).strip()]) for r in rows])
def evaluate(tasks):
    g,_=graph(tasks);traces={'build':build_trace(tasks)};orders={};cycle=[]
    for k,fn in [('kahn',kahn),('dfs',dfs)]:
        traces[k]=[]
        try:orders[k]=fn(tasks,traces[k])
        except CycleError as e:cycle=e.cycle
    out=dict(tasks=[dict(id=i,name=n,duration=d,deps=p) for i,n,d,p in tasks],edges=[(i,j) for i in g for j in g[i]],traces=traces,orders=orders,cycle=cycle)
    if not cycle:
        s,f,p,total=schedule(tasks,orders['kahn']);out.update(start=s,finish=f,path=p,total=total,valid={k:valid_order(tasks,v) for k,v in orders.items()},timing={k:round(timeit.timeit(lambda:fn(tasks),number=300)*1e6/300,2) for k,fn in [('kahn',kahn),('dfs',dfs)]})
    return out
class Handler(BaseHTTPRequestHandler):
    def send(self,data,code=200,kind='application/json; charset=utf-8'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False,default=lambda x:sorted(x)).encode()
        self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/':self.send((ROOT/'templates/index.html').read_bytes(),kind='text/html; charset=utf-8')
        elif self.path=='/api/data':
            with connect() as db:self.send(evaluate(read(db)))
        else:self.send({'error':'Не найдено'},404)
    def do_POST(self):
        try:
            if self.path!='/api/data':self.send({'error':'Не найдено'},404);return
            size=int(self.headers.get('Content-Length',0))
            if size>2000000:raise ValueError('Слишком большой файл')
            d=json.loads(self.rfile.read(size))
            if 'example' in d:tasks=EXAMPLES[d['example']]
            elif 'import' in d:
                raw=d['import'].lstrip('\ufeff');tasks=parse(json.loads(raw) if d['format']=='json' else list(csv.DictReader(io.StringIO(raw))))
            else:tasks=parse(d['tasks'])
            with connect() as db:save(db,tasks);self.send(evaluate(read(db)))
        except (ValueError,KeyError,TypeError,AttributeError,sqlite3.Error) as e:self.send({'error':str(e)},400)
if __name__=='__main__':
    with connect() as db:
        if not db.execute('SELECT * FROM settings').fetchone():save(db,SAMPLE);db.execute('INSERT INTO settings VALUES(1)')
    hosted='PORT' in os.environ
    port=int(os.environ.get('PORT','8765'))
    server=ThreadingHTTPServer(('0.0.0.0' if hosted else '127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{port}';print(f'Server listening on port {port}',flush=True)
    if not hosted and '--no-browser' not in sys.argv:threading.Timer(.4,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
