/* Grile pentru proba tehnică: OOP, asyncio, threading, generatori, testing, FastAPI. Varianta corectă e mereu la indexul 0 (a: 0). */
(function (P) {
  const R = String.raw;
  const Q = (m, list) => list.forEach(q => P.mcq.push(Object.assign({ m, a: 0 }, q)));

  Q("oop", [
    { id: "oop-01", lvl: 1, q: "Ce afișează?", code: R`class A:
    items = []

a1, a2 = A(), A()
a1.items.append(1)
print(a2.items)`, o: ["[1]", "[]", "AttributeError", "None"],
      ctx: "Un atribut scris în corpul clasei aparține clasei. `self.x` caută întâi pe instanță, apoi pe clasă. Întrebarea: câte liste există aici?",
      e: "`items` e atribut de clasă: o singură listă, comună tuturor instanțelor. Starea per obiect se creează în `__init__`." },
    { id: "oop-02", lvl: 1, q: "Ce câștigi cu `@property` față de o metodă `get_score()`?", o: [
      "Poți adăuga calcul sau validare păstrând sintaxa `obj.score`",
      "Valoarea e calculată la primul acces și apoi păstrată în instanță",
      "Atributul devine privat: `obj.score` nu mai poate fi citit din afara clasei",
      "Accesul e mai rapid decât la un atribut obișnuit, fiindcă nu mai trece prin `__dict__`"],
      ctx: "În Java scrii getteri și setteri din prima, ca să poți schimba implementarea mai târziu. În Python începi cu un atribut simplu.",
      e: "`@property` transformă accesul la atribut într-un apel de metodă, deci poți începe cu un atribut simplu și adăuga logică mai târziu fără să rupi codul care îl folosește." },
    { id: "oop-03", lvl: 1, q: "Care e folosirea tipică pentru `@classmethod`?", o: [
      "Constructori alternativi, ca `Finding.from_dict(d)`, valabili și pe subclase",
      "Funcții utilitare legate de clasă, care nu primesc nici `self`, nici `cls`",
      "Metode apelabile pe clasă, dar nu pe instanțe: `obj.from_dict(d)` dă `TypeError`",
      "Metode care citesc și modifică starea unei instanțe, prin `cls` în loc de `self`"],
      ctx: "`@classmethod` primește clasa ca prim argument (`cls`), `@staticmethod` nu primește nimic implicit, iar o metodă obișnuită primește instanța (`self`).",
      e: "Pentru că primește `cls`, un `@classmethod` poate construi instanțe ale clasei pe care e apelat, inclusiv ale unei subclase: `cls(**d)`." },
    { id: "oop-04", lvl: 2, q: "Ce se întâmplă?", code: R`@dataclass
class Rule:
    name: str

seen = {Rule("brute-force")}`, o: [
      "TypeError: unhashable type: 'Rule'",
      "Un set cu elementul `Rule(name='brute-force')`",
      "`set()` gol: obiectele cu `__eq__` generat sunt scoase din set",
      "AttributeError: `Rule` nu are metoda `__hash__` definită"],
      ctx: "`@dataclass` generează `__init__`, `__repr__` și `__eq__`. Un obiect intră într-un `set` doar dacă are `__hash__`.",
      e: "Cu `eq=True` (implicit) și fără `frozen=True`, dataclass-ul pune `__hash__ = None`: obiectele mutabile cu egalitate de valoare nu pot fi hash-uite. `@dataclass(frozen=True)` rezolvă." },
    { id: "oop-05", lvl: 3, q: "Ce afișează?", code: R`class Base:
    def hi(self):
        return "Base"

class A(Base):
    def hi(self):
        return "A" + super().hi()

class B(Base):
    def hi(self):
        return "B" + super().hi()

class C(A, B):
    pass

print(C().hi())`, o: ["ABBase", "ABase", "ABaseBBase", "BABase"],
      ctx: "Cu moștenire multiplă, Python caută metodele după MRO (method resolution order), calculată cu algoritmul C3. Vezi ordinea cu `C.__mro__`.",
      e: "MRO pentru `C` e C, A, B, Base. `super()` din `A` cheamă următoarea clasă din MRO, adică `B`, nu `Base`. Rezultă „A” + „B” + „Base”." },
    { id: "oop-06", lvl: 2, q: "Ce se întâmplă la ultima linie?", code: R`class Notifier(ABC):
    @abstractmethod
    def send(self, msg): ...

class Slack(Notifier):
    def post(self, msg): ...

n = Slack()`, o: [
      "TypeError: `Slack` nu implementează metoda abstractă `send`",
      "Merge; eroarea apare abia când apelezi `n.send()`",
      "NotImplementedError la `Slack()`",
      "Merge, iar `post` ține locul lui `send`"],
      ctx: "Un ABC (`abc.ABC`) cu metode `@abstractmethod` definește un contract. Python verifică contractul la instanțiere, nu la definirea clasei.",
      e: "O clasă care moștenește un ABC și nu implementează toate metodele abstracte rămâne abstractă: instanțierea ei aruncă `TypeError`." },
    { id: "oop-07", lvl: 2, q: "Ce aduce `typing.Protocol` față de un ABC?", o: [
      "Contract structural: o clasă îl satisface prin metodele ei, fără moștenire",
      "Verifică la runtime tipurile argumentelor, la fiecare apel al metodelor din contract",
      "Moștenire multiplă fără conflicte de MRO: metodele se potrivesc după nume",
      "Blochează la import clasele care nu respectă semnăturile din contract"],
      ctx: "Un ABC e nominal: clasa trebuie să-l moștenească. Duck typing înseamnă că contează ce metode are obiectul, nu din ce clasă vine.",
      e: "`Protocol` (PEP 544) descrie forma unui obiect. mypy sau pyright verifică static că o clasă o respectă, chiar dacă nu moștenește din ea. Util pentru biblioteci externe pe care nu le poți modifica." },
    { id: "oop-08", lvl: 1, q: "Un `ScanJob` trebuie să notifice prin email sau Slack, după client. Ce design se testează cel mai ușor?", o: [
      "`ScanJob` primește un notifier în constructor și îl apelează",
      "`EmailScanJob` și `SlackScanJob` moștenesc din `ScanJob`",
      "`ScanJob` are câte un `if` pentru fiecare canal",
      "Un notifier global, importat direct în modulul lui `ScanJob`"],
      ctx: "Compoziție („are un”) vs moștenire („este un”). Întrebarea de test: ce pui în locul notificării reale când testezi un `ScanJob`?",
      e: "Cu compoziție, în test dai un notifier fals și verifici ce a primit. Canalele noi nu cer schimbări în `ScanJob`." },
    { id: "oop-09", lvl: 2, q: "Când suprascrii `__new__` în loc de `__init__`?", o: [
      "Când controlezi crearea instanței: tip imutabil sau cache de instanțe",
      "Când vrei să validezi argumentele, fiindcă `__init__` nu poate arunca excepții",
      "Când clasa are atribute obligatorii, fiindcă `__init__` nu le poate impune",
      "Când clasa moștenește din mai multe clase, ca să rezolvi ordinea inițializării"],
      ctx: "`__new__` creează obiectul și îl întoarce; `__init__` primește obiectul deja creat și îl inițializează.",
      e: "La un tip imutabil, valoarea trebuie fixată la creare, deci în `__new__`; în `__init__` e deja prea târziu. Pentru validare obișnuită ajunge `__init__`." },
    { id: "oop-10", lvl: 2, q: "Ce se întâmplă?", code: R`@dataclass
class Report:
    findings: list = []`, o: [
      "ValueError la definirea clasei: `list` e o valoare implicită mutabilă",
      "Rapoartele împart aceeași listă, ca la `def f(x=[])`, fără eroare",
      "Fiecare raport primește automat o listă nouă, copiată din valoarea implicită",
      "TypeError la crearea primului `Report()`: lipsește argumentul `findings`"],
      ctx: "La funcții, `def f(x=[])` împarte aceeași listă între apeluri. Dataclass-urile verifică această capcană: resping orice valoare implicită nehashable (din 3.11), deci și `list`, `dict`, `set`.",
      e: "Dataclass-ul refuză o valoare implicită nehashable (așa sunt `list`, `dict`, `set`) și aruncă `ValueError` chiar la definire. Corect: `findings: list = field(default_factory=list)`." },
    { id: "oop-11", lvl: 2, q: "Ce obții cu `__slots__ = (\"rule\", \"host\")`?", o: [
      "Fără `__dict__` per instanță: mai puțină memorie și fără atribute noi",
      "Atribute imutabile după `__init__`, ca la un `frozen=True`",
      "Acces thread-safe la atribute, fără lock-uri în jurul citirilor și scrierilor",
      "Validarea tipului la atribuire, pe baza anotărilor din clasă"],
      ctx: "Fiecare instanță obișnuită are un `__dict__` în care stau atributele. La milioane de obiecte mici, dicționarele astea contează.",
      e: "`__slots__` rezervă locuri fixe pentru atributele numite, fără `__dict__`. Economisești memorie, iar o greșeală de tastare (`obj.hots = ...`) aruncă `AttributeError`. Atributele rămân modificabile." },
    { id: "oop-12", lvl: 3, q: "`ReadOnlyRepo(Repo)` suprascrie `save()` doar ca să arunce `NotImplementedError`. Ce problemă e?", o: [
      "Încalcă Liskov: apelantul unui `Repo` nu poate folosi subclasa",
      "Încalcă responsabilitatea unică: clasa face și citire, și validare",
      "E în regulă: așa restricționezi o clasă fără să-i schimbi interfața",
      "Problemă de performanță: excepțiile Python sunt lente față de un `if`"],
      ctx: "Liskov: oriunde merge un obiect de tipul părintelui, trebuie să meargă și unul de tipul subclasei, fără ca apelantul să știe diferența.",
      e: "Subclasa promite (prin moștenire) că știe să salveze, apoi refuză. Corect: două interfețe mici, `Reader` și `Writer`, iar `Repo` le implementează pe amândouă." },
    { id: "oop-13", lvl: 2, q: "Ce afișează?", code: R`class Base:
    def __init__(self):
        self.ready = True

class Scanner(Base):
    def __init__(self, host):
        self.host = host

print(Scanner("h1").ready)`, o: ["AttributeError", "True", "None", "TypeError la `Scanner(\"h1\")`"],
      ctx: "Când o subclasă își definește propriul `__init__`, cel al părintelui nu mai rulează automat.",
      e: "`Scanner.__init__` nu cheamă `super().__init__()`, deci `ready` nu e setat niciodată, iar accesul aruncă `AttributeError`." },
    { id: "oop-14", lvl: 2, q: "Adaugi des reguli noi de detecție. Ce structură evită să modifici același `if/elif` de fiecare dată?", o: [
      "Reguli cu aceeași interfață, înregistrate într-o listă parcursă de motor",
      "Același `if/elif`, dar mutat într-un modul separat, importat de motor",
      "O clasă de bază cu câte o metodă pentru fiecare regulă nouă, apelată pe rând",
      "Regulile scrise ca stringuri și rulate cu `eval`, citite dintr-un fișier"],
      ctx: "Open/closed: codul e deschis pentru extindere (reguli noi), dar închis pentru modificare (motorul nu se schimbă).",
      e: "Cu o interfață comună și un registru, o regulă nouă e un fișier nou. Motorul și regulile vechi rămân neatinse, iar fiecare regulă se testează separat." }
  ]);
  Q("asyncio", [
    { id: "aio-01", pt: [1], lvl: 1, q: "Ce înseamnă că asyncio e concurență „cooperativă”?", o: [
      "O corutină rulează până la un `await`; abia atunci bucla poate trece la alta",
      "Corutinele rulează în paralel, câte una pe fiecare core al procesorului",
      "Sistemul de operare întrerupe o corutină după o felie de timp, ca la threaduri",
      "Fiecare corutină primește propriul thread"],
      ctx: "La threaduri, sistemul de operare decide când comută. În asyncio există un singur thread și o buclă de evenimente care rulează corutinele pe rând.",
      e: "Bucla poate comuta doar când corutina curentă cedează controlul, la un `await` pe ceva care chiar așteaptă (I/O, timer). Între două `await`-uri, corutina rulează singură." },
    { id: "aio-02", pt: [2], lvl: 1, q: "100 de cereri ajung simultan la acest handler, într-un singur worker. Cât așteaptă ultima?", code: R`async def handler():
    time.sleep(2)
    return "ok"`, o: [
      "~200 s: cererile se servesc una după alta, câte 2 s fiecare",
      "~2 s: cererile așteaptă în paralel, iar bucla le alternează",
      "~2 s: `async def` face apelul din corutină non-blocant",
      "Cererea eșuează: `time.sleep` aruncă eroare într-o corutină"],
      ctx: "`time.sleep` blochează threadul care îl apelează. `asyncio.sleep` e o corutină care cedează controlul buclei cât așteaptă.",
      e: "`time.sleep` nu cedează controlul: bucla stă blocată 2 s pe fiecare cerere, deci cererile se servesc una după alta. Cu `await asyncio.sleep(2)` toate ar aștepta în paralel, ~2 s în total." },
    { id: "aio-03", pt: [2], lvl: 1, q: "Ce face `await asyncio.to_thread(parse, data)`?", o: [
      "Rulează funcția sincronă într-un thread, iar bucla rămâne liberă",
      "Rulează funcția într-un proces separat, pe alt core al procesorului",
      "Transformă funcția într-o corutină care cedează controlul la fiecare linie",
      "Rulează funcția direct pe bucla evenimentelor, cu prioritate maximă"],
      ctx: "Uneori trebuie să apelezi dintr-o corutină cod sincron: un SDK fără variantă async, un driver blocant, o funcție de parsare.",
      e: "`asyncio.to_thread` (3.9+) trimite funcția într-un thread și întoarce o corutină pe care o aștepți. Bucla rămâne liberă cât rulează funcția." },
    { id: "aio-04", pt: [3], lvl: 2, q: "`a()` aruncă `ValueError` după 1 s; `b()` și `c()` mai au de lucru. Ce se întâmplă cu ele?", code: R`try:
    await asyncio.gather(
        a(), b(), c())
except ValueError:
    ...`, o: [
      "Continuă să ruleze; `gather` propagă prima excepție",
      "Sunt anulate automat, ca într-un `TaskGroup`",
      "Sunt anulate, iar excepția devine `ExceptionGroup`",
      "`gather` așteaptă să termine celelalte task-uri, apoi ridică excepția"],
      ctx: "`asyncio.gather` și `asyncio.TaskGroup` rulează amândouă corutine concurent, dar tratează diferit prima eroare.",
      e: "Fără `return_exceptions=True`, `gather` propagă imediat prima excepție, dar nu anulează celelalte task-uri: ele continuă în fundal. Dacă vrei anulare, folosești `TaskGroup`." },
    { id: "aio-05", pt: [4], lvl: 2, q: "Ce face `asyncio.TaskGroup` când un task aruncă o excepție?", o: [
      "Anulează celelalte task-uri din grup și ridică `ExceptionGroup`",
      "Ignoră eroarea și lasă celelalte task-uri să continue",
      "Întoarce eroarea ca valoare, ca `gather(return_exceptions=True)`",
      "Repornește task-ul care a eșuat, de până la 3 ori"],
      ctx: "`async with asyncio.TaskGroup() as tg:` (3.11+) creează task-uri cu `tg.create_task(...)`; blocul se termină abia când s-au terminat toate.",
      e: "TaskGroup implementează concurența structurată: la prima eroare anulează frații, iar la ieșirea din bloc ridică toate excepțiile într-un `ExceptionGroup`, prinse cu `except*`." },
    { id: "aio-06", pt: [5], lvl: 2, q: "`fetch` durează 10 s. Ce se întâmplă?", code: R`async with asyncio.timeout(5):
    data = await fetch(url)`, o: [
      "După 5 s task-ul e anulat, iar blocul ridică `TimeoutError`",
      "`fetch` continuă în fundal, iar `data` devine `None`",
      "În afara blocului primești `CancelledError`, nu `TimeoutError`",
      "Programul așteaptă să se termine cele 10 s, apoi ridică `TimeoutError`"],
      ctx: "`asyncio.timeout` (3.11+) e un context manager. Intern, la expirare anulează task-ul curent și transformă anularea în altă excepție la ieșire.",
      e: "La expirare, task-ul primește `CancelledError` în `fetch`, iar la ieșirea din bloc ea devine `TimeoutError`. `fetch` e oprit, nu lăsat în fundal." },
    { id: "aio-07", pt: [6], lvl: 3, q: "Ce problemă are acest worker la oprirea aplicației?", code: R`async def worker():
    while True:
        try:
            await job()
        except BaseException:
            log.exception("failed")`, o: [
      "Prinde `CancelledError` și continuă bucla: task-ul nu mai poate fi oprit",
      "Nu are probleme: `except BaseException` e modul corect de a prinde erorile",
      "`log.exception` nu funcționează într-o corutină, doar în funcții sincrone",
      "`await job()` blochează bucla cât timp jobul rulează"],
      ctx: "Anularea unui task (`task.cancel()`, timeout, oprirea aplicației) se face aruncând `CancelledError` în el, la următorul `await`.",
      e: "`CancelledError` e `BaseException` (din 3.8), deci `except BaseException` o înghite, iar bucla continuă. Corect: `except Exception`, iar dacă prinzi anularea pentru cleanup, o ridici din nou." },
    { id: "aio-08", pt: [8], lvl: 2, q: "Ce risc are `asyncio.create_task(send_alert(e))` dacă nu păstrezi task-ul?", o: [
      "Task-ul poate fi colectat de GC înainte să termine; excepțiile se pierd",
      "Corutina nu pornește până nu faci `await` pe obiectul `Task` întors",
      "Rulează sincron, în threadul apelantului, și blochează bucla până termină",
      "Pornește un thread nou pentru fiecare task, ca `to_thread`"],
      ctx: "`create_task` programează corutina pe buclă și întoarce un obiect `Task`. Bucla ține doar o referință slabă la el.",
      e: "Documentația cere explicit să păstrezi o referință: fără ea task-ul poate dispărea la jumătate, iar o excepție rămâne doar un warning „Task exception was never retrieved”." },
    { id: "aio-09", pt: [9], lvl: 3, q: "Un thread de background vrea să pună un eveniment în `q`, o `asyncio.Queue` citită de bucla principală. Ce folosește?", o: [
      "`loop.call_soon_threadsafe(q.put_nowait, ev)`",
      "`q.put_nowait(ev)` direct: `asyncio.Queue` e thread-safe",
      "`await q.put(ev)` din thread",
      "O `queue.Queue` citită cu `get()` direct în corutină"],
      ctx: "Primitivele din `asyncio` (`Queue`, `Lock`, `Event`) sunt gândite pentru corutinele aceleiași bucle, nu pentru threaduri diferite.",
      e: "`asyncio.Queue` nu e thread-safe. `call_soon_threadsafe` programează apelul în threadul buclei și o trezește. Pentru o corutină: `asyncio.run_coroutine_threadsafe`." }
  ]);

  Q("gil", [
    { id: "gil-15", lvl: 2, q: "Un producător și 4 consumatori, în threaduri. Ce folosești drept coadă de lucru?", o: [
      "`queue.Queue`: thread-safe, cu `get()` blocant și `task_done()` / `join()`",
      "O listă cu `append` și `pop(0)`, protejată de GIL la fiecare operație",
      "`asyncio.Queue`, pentru că e mai rapidă",
      "Un `dict` global și un `while True` care verifică dacă are elemente"],
      ctx: "Producer/consumer: un thread pune lucru, alții îl iau. Ai nevoie de sincronizare și de un mod de a aștepta fără să consumi CPU.",
      e: "`queue.Queue` are lock-urile în ea, iar `get()` doarme până apare un element. `task_done()` și `join()` îți spun când s-a terminat tot lucrul." },
    { id: "gil-16", lvl: 2, q: "Ce se întâmplă la `outer()`?", code: R`lock = Lock()

def outer():
    with lock:
        inner()

def inner():
    with lock:
        ...`, o: [
      "Deadlock: `inner` cere un `Lock` pe care `outer` îl ține deja",
      "Merge: același thread poate lua de mai multe ori un lock",
      "`RuntimeError`: `Lock` a fost deja luat de același thread",
      "`inner` sare peste blocul `with`, iar `outer` continuă"],
      ctx: "`threading.Lock` nu ține minte cine l-a luat. `threading.RLock` (reentrant) ține minte threadul proprietar și un contor.",
      e: "Un `Lock` simplu blochează pe oricine îl cere a doua oară, inclusiv threadul care îl ține. Fix: `RLock`, sau, mai curat, o funcție internă care presupune lock-ul deja luat." },
    { id: "gil-17", lvl: 2, q: "În ce ordine se afișează rezultatele?", code: R`with ThreadPoolExecutor(8) as ex:
    fs = [ex.submit(fetch, u)
          for u in urls]
    for f in as_completed(fs):
        print(f.result())`, o: [
      "În ordinea în care termină cererile",
      "În ordinea din `urls`",
      "Aleator, fără legătură cu durata",
      "Împreună, într-o listă, după ce termină ultima cerere"],
      ctx: "`executor.map` întoarce rezultatele în ordinea intrărilor. `concurrent.futures.as_completed` întoarce viitoarele (futures) pe măsură ce se termină.",
      e: "`as_completed` dă fiecare future imediat ce e gata, deci cererile rapide apar primele. `f.result()` ridică din nou excepția dacă sarcina a eșuat." },
    { id: "gil-18", lvl: 1, q: "La ce folosești `threading.Event`?", o: [
      "Un semnal: un thread face `set()`, iar altele așteaptă cu `wait()`",
      "Un lock pe care același thread îl poate lua de mai multe ori",
      "O coadă de mesaje între threaduri, cu `put()` și `get()`",
      "Un timer care pornește o funcție după un interval, cu `start()` și `cancel()`"],
      ctx: "Exemplu tipic: oprirea curată a workerilor. Firul principal anunță „oprește-te”, iar workerii verifică semnalul între sarcini.",
      e: "`Event` e un flag sincronizat: `set()` îl pornește, `wait()` blochează până e pornit, `is_set()` îl citește. E modul simplu de a cere workerilor să se oprească." },
    { id: "gil-19", lvl: 3, q: "Ce face `cond.wait()` într-un `threading.Condition`?", o: [
      "Eliberează lock-ul, așteaptă `notify()`, apoi îl reia înainte să revină",
      "Așteaptă un `notify()` și ține lock-ul luat cât timp doarme",
      "Așteaptă un interval fix, apoi verifică singur condiția și revine la apelant",
      "Blochează threadurile procesului până primește `notify_all()`"],
      ctx: "Un `Condition` combină un lock cu o listă de așteptare: un thread așteaptă o stare („coada nu e goală”), altul o schimbă și îl anunță.",
      e: "`wait()` trebuie apelat cu lock-ul luat. Îl eliberează cât doarme, ca alții să poată schimba starea, și îl reia la trezire. Verifici condiția într-o buclă sau cu `wait_for(predicat)`." }
  ]);
  Q("python", [
    { id: "py-14", lvl: 1, q: "Ce afișează?", code: R`gen = (x * 2 for x in range(3))
print(list(gen))
print(list(gen))`, o: ["[0, 2, 4], apoi []", "[0, 2, 4] de două ori", "[], apoi [0, 2, 4]", "TypeError la al doilea `list`"],
      ctx: "O expresie între paranteze rotunde, `(... for ...)`, e un generator, nu un tuplu și nici o listă.",
      e: "Un generator se parcurge o singură dată. Primul `list` îl consumă complet, iar al doilea primește un generator epuizat, deci o listă goală." },
    { id: "py-15", lvl: 2, q: "Ce afișează?", code: R`def inner():
    yield 1
    yield 2
    return "done"

def outer():
    r = yield from inner()
    yield r

print(list(outer()))`, o: ["[1, 2, 'done']", "[1, 2]", "['done']", "[1, 2, None]"],
      ctx: "`yield from` (PEP 380) deleagă iterarea către alt generator. Un generator poate avea și `return`, cu o valoare.",
      e: "`yield from inner()` transmite valorile 1 și 2 mai departe, iar expresia `yield from` primește valoarea returnată de `inner`, „done”, pe care `outer` o produce apoi." },
    { id: "py-16", lvl: 2, q: "Ce afișează?", code: R`def avg():
    total = n = 0
    x = yield
    while True:
        total += x
        n += 1
        x = yield total / n

g = avg()
next(g)
g.send(10)
print(g.send(20))`, o: ["15.0", "20", "10.0", "TypeError"],
      ctx: "`g.send(v)` reia generatorul, iar `yield` din interior primește valoarea `v`. Primul pas se face cu `next(g)` (sau `send(None)`), ca generatorul să ajungă la primul `yield`.",
      e: "`next` duce generatorul la primul `yield`. `send(10)` dă media 10.0, iar `send(20)` adună 20 și întoarce (10 + 20) / 2 = 15.0." },
    { id: "py-17", lvl: 3, q: "Ce se întâmplă?", code: R`def parse(lines):
    for l in lines:
        yield int(l)

nums = parse(["1", "x", "3"])
print("creat")
print(sum(nums))`, o: [
      "Afișează „creat”, apoi `ValueError` la `sum`",
      "`ValueError` la `parse(...)`, înainte de „creat”",
      "Afișează „creat” și 4, sărind peste „x”",
      "Afișează „creat” și 0"],
      ctx: "Apelul unei funcții generator nu execută corpul ei: întoarce un obiect generator. Corpul rulează abia când ceri valori.",
      e: "`parse(...)` doar creează generatorul. `int(\"x\")` rulează abia când `sum` cere a doua valoare, deci eroarea apare acolo, departe de locul în care ai creat generatorul." },
    { id: "py-18", lvl: 1, q: "Ce afișează?", code: R`def ids():
    n = 0
    while True:
        n += 1
        yield n

print(list(islice(ids(), 3)))`, o: ["[1, 2, 3]", "Nimic: rulează la nesfârșit", "[0, 1, 2]", "TypeError: generatorul nu are lungime"],
      ctx: "Un generator poate fi infinit, pentru că produce valorile la cerere. `itertools.islice` ia doar primele elemente dintr-un iterabil.",
      e: "`islice(..., 3)` cere exact trei valori și se oprește, deci generatorul infinit nu e parcurs mai departe." }
  ]);

  Q("pytest", [
    { id: "pt-11", lvl: 1, q: "Când trece testul?", code: R`def test_bad_port():
    with pytest.raises(
            ValueError, match="port"):
        parse_port("abc")`, o: [
      "`parse_port` aruncă `ValueError` cu „port” în mesaj",
      "`parse_port` aruncă `Exception`, indiferent de mesaj",
      "`parse_port` întoarce `None` și scrie „port” în log",
      "`parse_port` aruncă `ValueError` cu mesajul egal cu „port”"],
      ctx: "`pytest.raises` verifică că blocul aruncă o excepție de un anumit tip; `match` verifică și mesajul.",
      e: "Testul trece doar dacă blocul aruncă `ValueError` (sau o subclasă) și dacă `re.search(\"port\", mesaj)` găsește ceva. Fără excepție, testul pică." },
    { id: "pt-12", lvl: 3, q: "Scrii `async def test_alert()` și rulezi pytest 9 fără pytest-asyncio sau anyio. Ce se întâmplă?", o: [
      "Testul pică: pytest nu rulează singur corutinele",
      "Trece: pytest pornește singur o buclă `asyncio`",
      "E sărit cu un warning, iar suita rămâne verde",
      "Rulează sincron: pytest scoate `await` din corpul testului"],
      ctx: "pytest e sincron. Pentru teste `async def` ai nevoie de un plugin (pytest-asyncio, sau anyio cu `@pytest.mark.anyio`, ca în documentația FastAPI).",
      e: "Din pytest 8.4, un test `async def` fără plugin pică explicit („async def functions are not natively supported”). Înainte era doar sărit cu un warning, ceea ce ascundea teste nerulate." },
    { id: "pt-13", lvl: 2, q: "Câte teste rulează?", code: R`@pytest.mark.parametrize(
    "a", [1, 2, 3])
@pytest.mark.parametrize(
    "b", ["x", "y"])
def test_grid(a, b):
    ...`, o: ["6", "5", "3", "2"],
      ctx: "Fiecare `parametrize` multiplică testul cu valorile lui. Două decoratoare puse unul peste altul se combină.",
      e: "Decoratoarele `parametrize` suprapuse fac produsul cartezian: 3 valori pentru `a` × 2 pentru `b` = 6 teste." },
    { id: "pt-14", lvl: 1, q: "Testezi o funcție care scrie un raport pe disc. Ce folosești?", o: [
      "Fixture-ul `tmp_path`: director nou la fiecare test",
      "Un fișier fix `/tmp/report.txt`, șters la final",
      "Un mock pe `open`, iar apoi citești fișierul de pe disc ca să verifici raportul",
      "Directorul proiectului, curățat de mână la final"],
      ctx: "Testele care scriu fișiere în același loc se calcă pe picioare, mai ales când rulează în paralel sau când unul pică la jumătate.",
      e: "`tmp_path` dă fiecărui test un `pathlib.Path` către un director nou, deci testele nu împart fișiere și nu lasă gunoi în proiect." },
    { id: "pt-15", lvl: 2, q: "Un test trece singur, dar pică atunci când rulează toată suita. Cauza cea mai probabilă?", o: [
      "Stare lăsată de alt test: rezultatul depinde de ordine",
      "pytest rulează testele din suită în paralel, pe thread-uri",
      "pytest păstrează rezultatele testelor de la o rulare la alta",
      "Testul depășește timeout-ul suitei complete"],
      ctx: "Un test bun nu depinde de alte teste: nici de ordinea lor, nici de ce au lăsat în urmă.",
      e: "Dacă rezultatul depinde de ce rulează înainte, un test anterior lasă stare în urmă: rânduri în DB, un singleton modificat, un mock nedesfăcut. Soluția e izolarea: rollback per test, fixture-uri cu scope `function`, `monkeypatch`." }
  ]);

  Q("asgi", [
    { id: "asgi-12", lvl: 2, q: "Unde creezi un `httpx.AsyncClient` partajat de toată aplicația și unde îl închizi?", o: [
      "În `lifespan`: îl creezi înainte de `yield` și îl închizi după `yield`",
      "În fiecare endpoint, într-un `async with`, nou la fiecare cerere",
      "Într-o variabilă globală creată la import, fără închidere explicită",
      "În `@app.on_event(\"startup\")` și `@app.on_event(\"shutdown\")`, modul recomandat acum"],
      ctx: "Un client HTTP sau un pool de conexiuni se creează o dată, la pornire, și se închide la oprire. FastAPI are un singur loc pentru amândouă.",
      e: "`lifespan` rulează codul de dinainte de `yield` la pornire și pe cel de după la oprire. `on_event` e depreciat în favoarea lui." },
    { id: "asgi-13", lvl: 2, q: "Ce garantează `BackgroundTasks` din FastAPI?", o: [
      "Rulează funcția după trimiterea răspunsului, în același proces",
      "Pune sarcina într-o coadă durabilă, cu retry automat la eroare",
      "Rulează sarcina într-un proces separat, care supraviețuiește workerului",
      "Întârzie răspunsul până termină sarcina, apoi îl trimite clientului"],
      ctx: "Uneori vrei să răspunzi repede și să faci după aceea ceva mic: un email, un log de audit, o invalidare de cache.",
      e: "`BackgroundTasks` e convenabil pentru lucruri mici: clientul primește răspunsul, apoi sarcina rulează în același worker. Nu are coadă, retry sau persistență; pentru lucru care nu are voie să se piardă folosești Celery." },
    { id: "asgi-14", lvl: 1, q: "Ce face prima linie din test?", code: R`app.dependency_overrides[get_db] = (
    lambda: fake_db)
client = TestClient(app)
r = client.get("/alerts")`, o: [
      "Endpoint-urile care cer `Depends(get_db)` primesc `fake_db`",
      "Înlocuiește `get_db` peste tot în proces, și în afara FastAPI",
      "Dezactivează dependența: endpoint-ul primește `None`",
      "Pornește o bază de date de test, în memorie, pentru fiecare cerere"],
      ctx: "`Depends` e mecanismul de dependency injection al FastAPI. `dependency_overrides` e un dicționar pe aplicație.",
      e: "La fiecare cerere, FastAPI caută dependența în `dependency_overrides` și, dacă e acolo, apelează înlocuitorul. Codul endpoint-ului rămâne neschimbat; după test golești dicționarul." },
    { id: "asgi-15", lvl: 2, q: "Funcția întoarce `{\"id\": 1, \"secret\": \"x\"}`. Ce primește clientul?", code: R`class AlertOut(BaseModel):
    id: int

@app.get("/a", response_model=AlertOut)
def get_alert():
    return {"id": 1, "secret": "x"}`, o: [
      "`{\"id\": 1}`: `response_model` validează și filtrează ieșirea",
      "`{\"id\": 1, \"secret\": \"x\"}`: modelul doar documentează schema",
      "422, pentru că există un câmp în plus",
      "500, pentru că dict-ul nu e un `AlertOut`"],
      ctx: "Modelul Pydantic de la intrare validează ce trimite clientul; `response_model` controlează ce trimite serverul.",
      e: "FastAPI trece valoarea întoarsă prin `AlertOut`: câmpurile care nu sunt în model sunt scoase. Așa nu expui din greșeală câmpuri interne." },
    { id: "asgi-16", lvl: 3, q: "Un endpoint cere două dependențe, iar fiecare cere `Depends(get_db)`. De câte ori rulează `get_db` într-o cerere?", o: [
      "O dată: FastAPI refolosește rezultatul în cadrul cererii",
      "De două ori, câte o sesiune pentru fiecare dependență",
      "De trei ori, inclusiv pentru endpoint, care primește propria sesiune",
      "O dată pe worker, la prima cerere, apoi se refolosește"],
      ctx: "Dependențele pot depinde la rândul lor de alte dependențe, deci aceeași dependență apare des de mai multe ori în același arbore.",
      e: "Implicit, o dependență e calculată o singură dată pe cerere și refolosită, deci toate primesc aceeași sesiune. Cu `Depends(get_db, use_cache=False)` ai fi primit sesiuni separate." }
  ]);
  Q("frontend", [
    { id: "fe-05", lvl: 1, q: "Pornești de la `n = 0`. Cât e `n` după un click?", code: R`const [n, setN] = useState(0);

function onClick() {
  setN(n + 1);
  setN(n + 1);
  setN(n + 1);
}`, o: ["1", "3", "0", "Eroare: prea multe actualizări de state"],
      ctx: "În React, o componentă e o funcție apelată la fiecare render. `useState` întoarce valoarea pentru render-ul curent și o funcție care cere un render nou.",
      e: "`n` e 0 pe tot parcursul acestui render, deci toate trei apelurile cer `0 + 1`. Cu `setN(x => x + 1)` React aplică funcțiile pe rând și ajungi la 3." },
    { id: "fe-06", lvl: 2, q: "Un `useEffect(() => { ... })` nu are array de dependențe. Când rulează?", o: [
      "După fiecare render al componentei",
      "O singură dată, după primul render",
      "Când se schimbă props-urile, nu și când se schimbă starea",
      "Înainte de fiecare render, ca să pregătească datele"],
      ctx: "Al doilea argument al lui `useEffect` e lista de dependențe. Poate lipsi, poate fi `[]` sau poate conține valori din props și state.",
      e: "Fără array, efectul rulează după fiecare commit. Cu `[]` rulează doar după primul render, iar cu `[a, b]` când se schimbă `a` sau `b`." },
    { id: "fe-07", lvl: 2, q: "În dev, un `useEffect` cu `[]` se execută de două ori la mount. De ce?", o: [
      "Strict Mode adaugă un ciclu setup → cleanup → setup în dev",
      "Părintele montează componenta de două ori, deci e un bug în aplicație",
      "React rulează efectele de două ori și în build-ul de producție",
      "Lipsește `key` pe componentă, iar React o montează de două ori"],
      ctx: "Aplicațiile create cu Vite sau Next.js pornesc cu `<StrictMode>` în jurul aplicației. Strict Mode adaugă verificări doar în development.",
      e: "Strict Mode simulează un unmount și un mount imediat după primul mount. Un efect cu cleanup corect nu se vede deloc; unul fără cleanup (interval, subscribe) se dublează." },
    { id: "fe-08", lvl: 2, q: "Userul tastează repede în căutare. Ce poate merge prost?", code: R`useEffect(() => {
  fetch("/api/alerts?q=" + q)
    .then(r => r.json())
    .then(setAlerts);
}, [q]);`, o: [
      "Răspunsul unei cereri vechi sosește ultimul și câștigă",
      "Fetch-ul rulează o singură dată, după primul render",
      "React anulează singur request-urile vechi, deci nimic",
      "`[q]` garantează că răspunsurile vin în ordinea cererilor"],
      ctx: "La fiecare literă `q` se schimbă, deci efectul pornește un request nou. Rețeaua nu garantează ordinea răspunsurilor.",
      e: "Cererile pentru „ad” și „adm” pot reveni în orice ordine. Fără cleanup, ultimul care sosește câștigă. Rezolvi cu un flag `ignore` în cleanup, cu `AbortController` sau cu TanStack Query." },
    { id: "fe-09", lvl: 1, q: "Vrei să verifici că mesajul de eroare NU apare. Ce query din Testing Library folosești?", o: [
      "`queryByText`: întoarce `null` dacă nu găsește",
      "`getByText`: întoarce `null` dacă nu găsește",
      "`findByText`: așteaptă, apoi întoarce `null`",
      "`getAllByText`: întoarce o listă goală dacă nu găsește"],
      ctx: "Testing Library are trei familii de query-uri: `getBy`, `queryBy` și `findBy`, fiecare cu varianta `All`. Diferă prin ce fac când elementul lipsește.",
      e: "`getBy` și `getAllBy` aruncă excepție dacă nu găsesc nimic, iar `findBy` întoarce un Promise care eșuează după timeout. Pentru „nu există” folosești `queryBy`." },
    { id: "fe-10", lvl: 2, q: "Ce tip dai rezultatului `await res.json()` dintr-un API extern?", o: [
      "`unknown`: te obligă să verifici forma înainte s-o folosești",
      "`any`: e mai sigur, fiindcă acceptă datele indiferent de formă",
      "`unknown`: TypeScript verifică forma datelor la runtime, la `json()`",
      "Nu contează: `any` și `unknown` se comportă identic în cod"],
      ctx: "`res.json()` întoarce date pe care compilatorul nu le cunoaște. TypeScript are două tipuri „orice”: `any` și `unknown`.",
      e: "Cu `any` compilatorul te lasă să faci orice, deci greșelile ajung la runtime. Cu `unknown` nu poți folosi valoarea până nu o îngustezi (verificare manuală, type guard sau zod)." },
    { id: "fe-11", lvl: 3, q: "Ce face `const n: never = x` în ramura `default`?", code: R`type State =
  | { s: "loading" }
  | { s: "error"; msg: string }
  | { s: "ok"; data: Alert[] };

function label(x: State) {
  switch (x.s) {
    case "loading": return "…";
    case "ok": return "OK";
    default: {
      const n: never = x;
      return n;
    }
  }
}`, o: [
      "Dă eroare la compilare: cazul `error` nu e tratat",
      "Aruncă excepție la runtime când `s` e `error`",
      "Nimic: compilatorul ignoră tipul `never` din `default`",
      "Transformă `x` în `null` pentru cazurile netratate"],
      ctx: "`State` e un union discriminat: câmpul comun `s` spune care variantă e. În fiecare `case`, TypeScript îngustează tipul lui `x`.",
      e: "După `loading` și `ok`, în `default` a rămas `{ s: \"error\" }`, care nu se poate atribui lui `never`. Compilarea pică, deci afli de cazul uitat înainte de rulare." },
    { id: "fe-12", lvl: 2, q: "Un SPA React se autentifică la Keycloak. Ce flux e recomandat azi?", o: [
      "Authorization Code cu PKCE, sau un BFF care ține tokenurile",
      "Implicit grant: tokenul vine direct în URL, fără server de backend",
      "Password grant: SPA-ul trimite parola userului la Keycloak",
      "Client Credentials, cu secretul clientului în bundle-ul JS"],
      ctx: "Un SPA e un client public: tot codul lui ajunge în browser, deci nu poate păstra un secret. OAuth 2.0 are mai multe fluxuri (grant types).",
      e: "RFC 9700 cere PKCE pentru clienții publici și descurajează implicit grant. RFC 10017 (2026) pune BFF-ul primul ca securitate: tokenurile nu ajung deloc în browser." },
    { id: "fe-13", lvl: 2, q: "API-ul răspunde cu `Access-Control-Allow-Origin: *`, iar frontendul face `fetch(url, { credentials: \"include\" })`. Ce se întâmplă?", o: [
      "Browserul blochează răspunsul, iar JS nu îl poate citi",
      "Merge: `*` acceptă și cererile cu cookies, deci răspunsul ajunge în JS",
      "Serverul respinge cererea cu 401 Unauthorized, fără body",
      "Cookie-urile ajung la server, dar body-ul răspunsului e gol"],
      ctx: "Frontendul (`app.example.com`) și API-ul (`api.example.com`) au origini diferite. Browserul aplică CORS: citești răspunsul doar dacă serverul permite explicit originea ta.",
      e: "Pentru cereri cu credentials, `*` nu e acceptat. Serverul trebuie să întoarcă originea exactă și `Access-Control-Allow-Credentials: true`. Blocajul e în browser, nu pe server." },
    { id: "fe-14", lvl: 3, q: "`fetchB` respinge după 100 ms; `fetchA` și `fetchC` durează 2 s. Ce se întâmplă?", code: R`const r = await Promise.all([
  fetchA(), fetchB(), fetchC(),
]);`, o: [
      "`await` aruncă după ~100 ms; A și C continuă să ruleze",
      "`await` aruncă după 2 s, când se termină și A, și C",
      "A și C sunt anulate automat de `Promise.all` la eșecul lui B",
      "`r` conține două rezultate și eroarea lui B"],
      ctx: "`Promise.all` așteaptă mai multe promisiuni în paralel. Există și `Promise.allSettled`, care nu respinge niciodată.",
      e: "`Promise.all` respinge la primul eșec, dar o promisiune nu se poate anula, deci A și C își termină treaba. Ca să aștepți toate rezultatele, folosești `allSettled`; ca să le oprești, `AbortController`." }
  ]);
  Q("asgi", [
    { id: "asgi-17", lvl: 1, q: "Tokenul JWT e valid, dar userul nu are acces la tenantul cerut. Ce status întorci?", o: [
      "403 Forbidden",
      "401 Unauthorized",
      "422 Unprocessable Content",
      "409 Conflict"],
      ctx: "Autentificarea răspunde la „cine ești?”, autorizarea la „ai voie?”. HTTP are coduri diferite pentru fiecare.",
      e: "Serverul știe cine e userul (tokenul e valid), dar refuză accesul: 403. 401 înseamnă că lipsesc credențialele sau nu sunt valide și vine cu headerul `WWW-Authenticate`." },
    { id: "asgi-18", lvl: 2, q: "Ce metode HTTP sunt idempotente după RFC 9110?", o: [
      "GET, HEAD, OPTIONS, TRACE, PUT și DELETE",
      "GET, POST, PUT și DELETE",
      "Doar GET și HEAD",
      "Toate, dacă serverul folosește tranzacții"],
      ctx: "O operație e idempotentă dacă efectul a N cereri identice e același ca al uneia. Contează pentru retry-urile automate ale clienților și proxy-urilor.",
      e: "Metodele safe (GET, HEAD, OPTIONS, TRACE) nu schimbă nimic, deci sunt idempotente; PUT și DELETE sunt idempotente fără să fie safe. POST și PATCH nu sunt." },
    { id: "asgi-19", lvl: 2, q: "Un `POST /alerts` primește timeout, fără răspuns. Clientul poate reîncerca în siguranță?", o: [
      "Doar cu o cheie de idempotență (`Idempotency-Key`)",
      "Da, POST e idempotent după RFC 9110, ca PUT și DELETE",
      "Da, dacă reîncearcă imediat, în mai puțin de 30 de secunde",
      "Nu, un POST care a dat timeout nu se mai poate reîncerca"],
      ctx: "La un timeout, clientul nu știe dacă serverul a primit cererea și a creat alerta sau nu.",
      e: "POST nu e idempotent: un retry poate crea a doua alertă. Cu o cheie trimisă de client, serverul recunoaște cererea repetată și întoarce același răspuns (exercițiul k13)." },
    { id: "asgi-20", lvl: 2, q: "Body-ul e valid, dar o alertă cu același `external_id` există deja. Ce status întorci?", o: [
      "409 Conflict",
      "422 Unprocessable Content",
      "400 Bad Request",
      "500 Internal Server Error"],
      ctx: "Unele erori vin din forma cererii, altele din starea curentă a resursei de pe server.",
      e: "Cererea e corectă, dar intră în conflict cu starea resursei: 409. FastAPI folosește 422 pentru body-uri care nu trec validarea Pydantic." }
  ]);

  Q("oop", [
    { id: "oop-15", lvl: 1, q: "Trimiți alerte în Splunk, Sentinel sau QRadar, fiecare cu alt API. Vrei ca restul codului să apeleze doar `siem.send(alert)`. Ce pattern folosești?", o: [
      "Adapter: câte o clasă care traduce interfața comună în API-ul fiecărui SIEM",
      "Singleton: o singură instanță globală de client SIEM, partajată de tot codul",
      "Observer: fiecare SIEM se abonează la crearea alertelor și o primește",
      "Template Method: clasă de bază cu pașii ficși ai trimiterii alertei"],
      ctx: "Codul tău are deja o interfață (`send(alert)`), iar sistemele externe au API-uri diferite pe care nu le poți schimba.",
      e: "Adapter-ul aduce un API străin la interfața pe care o așteaptă codul tău. Restul aplicației depinde de `send(alert)`, iar un SIEM nou înseamnă o clasă nouă." },
    { id: "oop-16", lvl: 2, q: "La crearea unei alerte vrei să trimiți email, să scrii în SIEM și să actualizezi un dashboard, fără ca `AlertService` să știe de ele. Ce pattern?", o: [
      "Observer: ascultătorii se înregistrează la evenimentul „alertă creată”",
      "Adapter: traduci alerta în formatul fiecărei destinații, prin câte o clasă",
      "Factory: creezi destinațiile după tipul alertei, într-o metodă de fabrică",
      "Decorator: împachetezi `AlertService` în câte un wrapper pentru fiecare destinație"],
      ctx: "Vrei să adaugi reacții noi la un eveniment fără să modifici codul care produce evenimentul.",
      e: "Cu Observer, `AlertService` doar anunță evenimentul, iar ascultătorii se abonează singuri. O reacție nouă înseamnă un ascultător nou, nu o modificare în serviciu." },
    { id: "oop-17", lvl: 2, q: "Ce pattern vezi aici?", code: R`RULES = {}

def register(cls):
    RULES[cls.rule_id] = cls
    return cls

@register
class OffHours(Rule):
    rule_id = "LOGIN-002"`, o: [
      "Registry folosit ca factory: clasele se înregistrează singure, motorul le creează",
      "Singleton: există o singură regulă de fiecare tip, ținută în `RULES`",
      "Decorator în sensul GoF: adaugă comportament apelurilor metodelor clasei",
      "Observer: regulile ascultă modificările din `RULES` și se reînregistrează"],
      ctx: "Un decorator de clasă primește clasa după ce e definită și întoarce ceva în locul ei; aici întoarce chiar clasa.",
      e: "La import, fiecare regulă se adaugă în `RULES`. Motorul le instanțiază din dict, fără să le știe numele: o regulă nouă nu cere modificări în motor (open/closed)." },
    { id: "oop-18", lvl: 3, q: "Ce pattern implementează `Session` din SQLAlchemy?", o: [
      "Unit of Work: adună modificările și le scrie într-o tranzacție la `commit()`",
      "Singleton: o conexiune unică la baza de date, folosită de toată aplicația",
      "Active Record: fiecare obiect se salvează singur, la apelul lui `.save()`",
      "Facade fără stare peste driverul bazei de date, care traduce apelurile în SQL"],
      ctx: "În Django scrii `obj.save()`. În SQLAlchemy faci `session.add(obj)` și, la final, `session.commit()`.",
      e: "Sesiunea ține evidența obiectelor noi, modificate și șterse și le scrie împreună la flush sau commit. Django ORM folosește Active Record: obiectul se salvează singur." }
  ]);

  Q("pytest", [
    { id: "pt-16", lvl: 2, q: "Rulezi `pytest -n 4` (pytest-xdist). Un fixture cu `scope=\"session\"` creează datele de test. De câte ori rulează?", o: [
      "De 4 ori: o dată în fiecare proces worker",
      "O singură dată pentru toată rularea",
      "O dată pentru fiecare test",
      "Niciodată: xdist ignoră fixture-urile de sesiune"],
      ctx: "pytest-xdist rulează testele în paralel, în procese separate (`gw0`, `gw1` …). Fiecare proces își face propria colectare.",
      e: "„Sesiunea” e sesiunea fiecărui worker, deci fixture-ul rulează în fiecare proces. Datele partajate le creezi o dată cu un lock pe fișier sau le izolezi după `worker_id`." },
    { id: "pt-17", lvl: 2, q: "Testul Playwright pică din când în când. De ce și cum îl repari?", code: R`page.get_by_role(
    "button", name="Salvează").click()
time.sleep(2)
assert page.locator(
    ".toast").is_visible()`, o: [
      "`is_visible()` nu așteaptă; treci pe `expect(locator)`",
      "`sleep(2)` e prea scurt; îl mărești la 5 secunde",
      "`click()` nu așteaptă butonul; adaugi un `sleep` înainte",
      "Selectorul CSS e lent; îl înlocuiești cu XPath, mai rapid"],
      ctx: "Playwright așteaptă singur înainte de acțiuni (click, fill). Pentru aserții are funcția `expect`, cu timeout implicit de 5 secunde.",
      e: "`is_visible()` răspunde imediat, deci testul depinde de cât de repede apare toast-ul. `expect(...).to_be_visible()` reîncearcă până la timeout, iar `sleep` dispare." }
  ]);

  // De ce testăm, nivelurile, git și CI/CD (punctele 1–6 ale fișei, 26 noiembrie 2026).
  Q("pytest", [
    { id: "pt-18", pt: [1], lvl: 1, q: "Ce câștigi, în primul rând, dintr-o suită de teste automate față de verificarea de mână?", o: [
      "Aceeași verificare se repetă la fiecare schimbare și prinde regresiile",
      "Afli că programul e corect și pe intrările pe care nu le-ai testat",
      "Review-ul de cod devine inutil, deci merge-ul se poate face automat",
      "Codul rulează mai repede, fiindcă testele îi optimizează funcțiile"],
      ctx: "O regresie e ceva ce mergea înainte și s-a stricat după o schimbare.",
      e: "Testul automat nu obosește și nu sare pași: aceeași verificare rulează identic la fiecare commit, deci o regresie apare imediat, nu la client." },
    { id: "pt-19", pt: [2], lvl: 2, q: "Suita are 300 de teste E2E prin browser, durează 40 de minute și pică des fără nicio schimbare. Ce schimbi întâi?", o: [
      "Muți logica în teste unit și păstrezi E2E pe fluxurile critice",
      "Pui un `sleep` după fiecare pas, ca pagina să apuce să se încarce",
      "Rulezi testele E2E o dată pe lună, chiar înainte de lansare",
      "Rescrii testele E2E pe un alt browser, mai rapid decât Chromium"],
      ctx: "Piramida testelor: multe teste unit jos, mai puține de integrare, puține end-to-end sus.",
      e: "Testele E2E sunt lente și fragile. Ce se poate verifica la un nivel mai jos (parsare, reguli, validare) trece în teste unit sau de integrare, rapide și precise; E2E rămân pe câteva fluxuri critice." },
    { id: "pt-20", pt: [3], lvl: 2, q: "Redenumești funcția internă `_normalize`. Comportamentul public e identic, dar un test pică. Ce îți spune asta despre test?", o: [
      "Verifică un detaliu intern, nu ce vede apelantul",
      "A prins o regresie reală, deci redenumirea e greșită",
      "E flaky: pică aleator, fără legătură cu schimbarea",
      "Îi lipsește un fixture care să refacă numele vechi"],
      ctx: "Un test bun pică atunci când comportamentul se schimbă, nu atunci când se schimbă doar structura internă.",
      e: "Testul era legat de implementare (de exemplu un mock pe `_normalize` cu `assert_called_once`). Un refactor care păstrează comportamentul nu trebuie să-l strice; testul verifică intrarea și ieșirea prin interfața publică." },
    { id: "pt-21", pt: [4], lvl: 2, q: "Echipa are un hook `pre-commit` care rulează lint și testele rapide. De ce mai e nevoie și de pipeline-ul din CI?", o: [
      "Hook-ul nu vine la `git clone` și se sare cu `--no-verify`",
      "Hook-ul rulează abia după push, prea târziu pentru commit",
      "Git ignoră codul de ieșire al hook-ului și face commit-ul",
      "Hook-urile nu pornesc pe macOS, iar colegii lucrează pe Mac"],
      ctx: "Hook-urile git sunt scripturi din `.git/hooks`, rulate la anumite momente (`pre-commit`, `pre-push`).",
      e: "`.git/hooks` nu se versionează, deci fiecare coleg trebuie să le instaleze (de exemplu cu `pre-commit install`), iar oricine le poate sări cu `--no-verify`. Pe laptop dau feedback rapid; garanția vine din CI, unde nu se pot ocoli." },
    { id: "pt-22", pt: [5], lvl: 2, q: "Ce face setarea GitLab „Pipelines must succeed” pe un proiect cu `main` protejat?", o: [
      "Blochează merge-ul până trece pipeline-ul merge request-ului",
      "Rulează pipeline-ul după merge și anulează commit-ul dacă pică",
      "Rulează testele pe laptopul celui care apasă butonul de merge",
      "Re-rulează singură joburile picate până când pipeline-ul trece"],
      ctx: "Setarea e la Settings › Merge requests › Merge checks. Echivalentul din GitHub sunt status checks obligatorii pe o ramură protejată.",
      e: "E poarta din CI: un merge request se poate îmbina doar cu un pipeline reușit. Un merge request fără niciun pipeline nu se poate îmbina." },
    { id: "pt-23", pt: [6], lvl: 2, q: "Prin ce diferă Continuous Deployment de Continuous Delivery?", o: [
      "O schimbare verde ajunge în producție fără un pas manual",
      "Pipeline-ul nu mai rulează teste, ca lansarea să fie rapidă",
      "Imaginea se construiește din nou pentru fiecare mediu",
      "Codul se integrează în `main` o dată pe sprint, nu zilnic"],
      ctx: "Continuous Delivery: software-ul se poate lansa în producție oricând, iar lansarea e o decizie.",
      e: "La Delivery, ultimul pas (producția) e un buton apăsat de un om. La Deployment, fiecare schimbare care trece pipeline-ul ajunge automat în producție, deci testele sunt singura poartă." },
    { id: "pt-24", pt: [6], lvl: 3, q: "Un test pică o dată la 20 de rulări, fără schimbări de cod, iar echipa apasă „Retry” până trece. Care e riscul principal?", o: [
      "Roșul nu mai e crezut, deci și eșecurile reale trec de poartă",
      "Pipeline-ul durează mai mult, fiindcă unele joburi rulează de două ori",
      "Runner-ul de CI se strică, fiindcă repornește testul de prea multe ori",
      "Acoperirea de cod scade, fiindcă testele re-rulate nu se mai numără"],
      ctx: "Un test flaky trece și pică pe același cod, fără nicio schimbare.",
      e: "Un test care pică aleator îi învață pe oameni să ignore roșul. Din acel moment, un eșec real arată la fel ca unul aleator și trece de poartă. Testul se pune în carantină și se repară repede." }
  ]);
})(window.PREP);
