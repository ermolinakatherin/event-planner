"""Алгоритмы и пошаговые состояния. Дуга u → v: u должна предшествовать v."""
from collections import deque

SAMPLE = [(1,'Согласовать бюджет',2,[]),(2,'Забронировать площадку',3,[1]),(3,'Согласовать меню',2,[1]),(4,'Заказать кейтеринг',2,[1,3]),(5,'Разослать приглашения',1,[2]),(6,'Нанять фотографа',2,[1]),(7,'Подготовить программу',4,[1]),(8,'Подготовить оборудование',2,[2,7]),(9,'Подтвердить участников',3,[5]),(10,'Проверить готовность',1,[4,6,8,9])]
SMALL = [(1,'Бюджет',2,[]),(2,'Площадка',3,[1]),(3,'Меню',2,[1]),(4,'Подтверждение',1,[2,3])]
CYCLE = [(1,'Бюджет',2,[3]),(2,'Площадка',3,[1]),(3,'Меню',2,[2])]
BIG = [(i,f'Работа {i}',1,[] if i==1 else [i-1] if i<4 else [i-1,i-3]) for i in range(1,41)]

class CycleError(ValueError):
    def __init__(self,cycle):
        self.cycle=cycle
        super().__init__('Цикл: '+' → '.join(map(str,cycle)))

def graph(tasks):
    g={i:[] for i,_,_,_ in tasks}
    degree={i:0 for i in g}
    if len(g)!=len(tasks): raise ValueError('Повтор ID')
    for i,name,d,p in tasks:
        if type(i)!=int or i<=0 or not isinstance(name,str) or not name.strip() or type(d)!=int or d<=0:
            raise ValueError('ID и длительность — положительные целые числа; название не пустое')
        if len(set(p))!=len(p): raise ValueError('Повтор зависимости')
        for j in p:
            if j not in g: raise ValueError(f'Неизвестная зависимость {j}')
            g[j].append(i); degree[i]+=1
    return g,degree

def build_trace(tasks):
    g,_=graph(tasks); visible=[]; edges=[]; steps=[]
    def add(msg): steps.append(dict(msg=msg,visible=visible.copy(),edges=edges.copy()))
    add('Начинаем с пустого графа.')
    for i,n,d,p in tasks:
        visible.append(i); add(f'Добавлена вершина {i}: {n}.')
    for i,n,d,p in tasks:
        for j in p:
            edges.append((j,i)); add(f'Добавлена дуга {j} → {i}: сначала работа {j}, затем {i}.')
    add('Граф построен. Проверьте направление всех стрелок.')
    return steps

def dfs(tasks, trace=None):
    g,_=graph(tasks); state={i:0 for i in g}; stack=[]; result=[]; traversed=set()
    def snap(msg,active=None,cycle=()):
        if trace is not None: trace.append(dict(msg=msg, state=state.copy(),stack=stack.copy(),result=result.copy(),active=active,traversed=set(traversed),cycle=list(cycle)))
    snap('Все вершины белые. Начинаем обход.')
    def visit(i):
        state[i]=1; stack.append(i); snap(f'Входим в {i}: вершина серая, добавляем в стек.',i)
        for j in g[i]:
            traversed.add((i,j)); snap(f'Проверяем дугу {i} → {j}.',i)
            if state[j]==1:
                cycle=stack[stack.index(j):]+[j]; snap('Найден цикл: '+' → '.join(map(str,cycle)),j,cycle); raise CycleError(cycle)
            if state[j]==0: visit(j)
        stack.pop(); state[i]=2; result.append(i); snap(f'Выходим из {i}: записываем в список завершения.',i)
    for i in g:
        if state[i]==0: visit(i)
    order=result[::-1]
    snap('Разворачиваем список завершения: '+' → '.join(map(str,order)))
    if trace is not None: trace[-1]['order']=order
    return order

def kahn(tasks,trace=None):
    g,degree=graph(tasks); q=deque(i for i in g if degree[i]==0); result=[]; removed=set()
    def snap(msg,active=None,cycle=()):
        if trace is not None: trace.append(dict(msg=msg,degree=degree.copy(),queue=list(q),result=result.copy(),removed=set(removed),active=active,cycle=list(cycle)))
    snap('В очередь помещаем все вершины с входящей степенью 0.')
    while q:
        i=q.popleft(); result.append(i); snap(f'Извлекаем {i} из очереди и добавляем в ответ.',i)
        for j in g[i]:
            degree[j]-=1; removed.add((i,j))
            if degree[j]==0: q.append(j)
            snap(f'Удаляем дугу {i} → {j}. Степень {j} = {degree[j]}.'+(' Вершина добавлена в очередь.' if degree[j]==0 else ''),i)
    if len(result)!=len(g):
        try: dfs(tasks)
        except CycleError as e:
            snap('Очередь пуста, но остались вершины. '+str(e),cycle=e.cycle); raise
    snap('Готово: все вершины добавлены в топологический порядок.')
    return result

def valid_order(tasks,order):
    pos={i:k for k,i in enumerate(order)}
    return len(order)==len(tasks) and set(pos)=={t[0] for t in tasks} and all(pos[j]<pos[i] for i,_,_,p in tasks for j in p)

def schedule(tasks,order):
    if not valid_order(tasks,order): raise ValueError('Некорректный порядок')
    by={t[0]:t for t in tasks}; start={}; finish={}; parent={}
    for i in order:
        p=by[i][3]; j=max(p,key=finish.get) if p else None
        parent[i]=j; start[i]=finish[j] if j is not None else 0; finish[i]=start[i]+by[i][2]
    end=max(finish,key=finish.get) if finish else None; total=max(finish.values(),default=0); path=[]
    while end is not None: path.append(end); end=parent[end]
    return start,finish,path[::-1],total
