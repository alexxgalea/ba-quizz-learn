<!-- OOP în Python: design de clase. Variantele greșite: B, C, D = ordinea din sursă (A e cea corectă). -->

### oop-01
Pe scurt: Afișează `[1]`: `items` e atribut de clasă, deci o singură listă, comună tuturor instanțelor.
Scop: Distingi starea clasei de starea fiecărui obiect. E cea mai frecventă greșeală de OOP în Python la cod scris de cineva venit din Java.
Mecanism: `a1.items` caută `items` întâi în `a1.__dict__`, nu-l găsește, apoi îl găsește pe clasă. `append` modifică pe loc lista clasei. `a2.items` ajunge la aceeași listă.
Pas cu pas:
```text
class A: items = []   (o listă)
a1.items -> nu e pe a1 -> A.items
a1.items.append(1) -> A.items = [1]
a2.items -> nu e pe a2 -> A.items
print -> [1]
```
Aplicare:
```python
class A:
    def __init__(self):
        self.items = []
```
Legătură: E aceeași capcană ca valoarea implicită mutabilă (PY-01). Modelele Django par să declare atribute de clasă, dar acolo metaclasa le transformă în câmpuri per instanță.
Limită: Atributele de clasă imutabile (constante, `MAX_RETRIES = 3`) sunt în regulă: o atribuire `self.x = ...` creează un atribut nou pe instanță și nu atinge clasa.
La interviu: „Un atribut scris în corpul clasei e unul singur, comun tuturor instanțelor. Starea per obiect o creez în `__init__`, sau cu `field(default_factory=list)` la dataclass.”
Verificare: Dacă în loc de `a1.items.append(1)` scrii `a1.items = [1]`, ce afișează `a2.items`?
Răspuns verificare: `[]`. Atribuirea creează un atribut nou pe `a1`, care ascunde atributul clasei doar pentru `a1`. Lista clasei rămâne goală.
Varianta greșită B: Ar fi corect doar dacă fiecare instanță ar avea lista ei, creată în `__init__`. Aici lista e creată o singură dată, cu clasa.
Varianta greșită C: Atributul există: căutarea merge de la instanță la clasă și îl găsește acolo.
Varianta greșită D: `append` întoarce `None`, dar `print` afișează lista `a2.items`, nu rezultatul lui `append`.

### oop-02
Pe scurt: `@property` îți permite să păstrezi interfața `obj.score` și să adaugi calcul sau validare fără să schimbi codul care o folosește.
Scop: În Python nu scrii getteri și setteri preventiv. Începi cu un atribut simplu și treci la `@property` doar când apare nevoia.
Mecanism: `property` e un descriptor pus pe clasă. Când citești `obj.score`, Python vede descriptorul și apelează funcția getter. Cu `@score.setter` interceptezi și atribuirea.
Pas cu pas:
```text
v1: self.score = 0  (atribut simplu)
apelanții: obj.score, obj.score = 5
v2: @property score + setter
    validează 0..100
apelanții: neschimbați
```
Aplicare:
```python
@property
def score(self):
    return self._score

@score.setter
def score(self, v):
    if not 0 <= v <= 100:
        raise ValueError(v)
    self._score = v
```
Legătură: Pydantic validează la construcție; `@property` e varianta manuală pentru un câmp calculat (`risk = severity × exposure`) sau validat la atribuire.
Limită: Un property care face I/O (citește din DB la fiecare acces) ascunde un cost. Dacă e scump, o metodă explicită sau `functools.cached_property` sunt mai cinstite.
La interviu: „Încep cu atribute simple. Dacă mai târziu am nevoie de calcul sau validare, le transform în `@property`, fără să schimb apelanții. De aceea în Python nu scriu getteri și setteri din prima.”
Verificare: Ai un property `total` care adună 10.000 de rânduri din memorie și e citit de 50 de ori pe cerere. Ce schimbi?
Răspuns verificare: `functools.cached_property`, care calculează o dată pe instanță și păstrează rezultatul, sau o metodă explicită, ca apelantul să vadă că e un calcul.
Varianta greșită B: Asta face `functools.cached_property`. Un `@property` simplu rulează funcția la fiecare acces și nu păstrează nimic în instanță.
Varianta greșită C: Python nu are atribute private. `_score` e doar o convenție, iar `obj.score` rămâne citibil din afară: property-ul există tocmai pentru asta.
Varianta greșită D: Un property rulează o funcție Python la fiecare acces, deci nu e mai rapid decât un atribut simplu. Nu scutește de nimic: valoarea tot trebuie citită sau calculată.

### oop-03
Pe scurt: Un `@classmethod` primește clasa (`cls`), deci e locul natural pentru constructori alternativi care funcționează și pentru subclase.
Scop: Ai mai multe moduri de a crea un obiect (din dict, din JSON, din rând DB) fără un `__init__` plin de `if`-uri.
Mecanism: Când apelezi `Finding.from_dict(d)`, Python trimite clasa ca prim argument. Dacă apelezi `CriticalFinding.from_dict(d)`, `cls` e subclasa, iar `cls(...)` construiește subclasa.
Pas cu pas:
```text
Finding.from_dict(d)
  -> cls = Finding -> Finding(**d)
CriticalFinding.from_dict(d)
  -> cls = CriticalFinding
  -> CriticalFinding(**d)
```
Aplicare:
```python
class Finding:
    @classmethod
    def from_dict(cls, d):
        return cls(**d)
```
Legătură: `datetime.fromtimestamp`, `dict.fromkeys` și `Model.model_validate` din Pydantic sunt constructori alternativi de acest tip.
Limită: Un `@staticmethod` e doar o funcție pusă în clasă. Dacă nu folosește nici clasa, nici instanța, adesea locul ei e o funcție la nivel de modul.
La interviu: „Folosesc `@classmethod` pentru constructori alternativi, ca `from_dict`: primește `cls`, deci merge corect și pentru subclase. `@staticmethod` e o funcție legată doar logic de clasă.”
Verificare: Scrii `from_dict` ca `@staticmethod` care întoarce `Finding(...)`. Ce se strică la `CriticalFinding.from_dict(d)`?
Răspuns verificare: Primești un `Finding`, nu un `CriticalFinding`, pentru că numele clasei e scris fix. Cu `@classmethod` și `cls(...)` primești subclasa.
Varianta greșită B: Asta descrie un `@staticmethod`: nu primește nici `self`, nici `cls`. Un `@classmethod` primește clasa.
Varianta greșită C: Un `@classmethod` se poate apela și pe instanță: `obj.from_dict(d)` merge și trimite clasa obiectului. Nu dă `TypeError`.
Varianta greșită D: Asta e o metodă obișnuită, care primește `self`. Un `@classmethod` primește clasa, nu o instanță anume.

### oop-04
Pe scurt: `TypeError: unhashable type: 'Rule'`. Setul nici nu apucă să se creeze.
Problema: Ai reguli de detecție, fiecare cu un nume, și le pui într-un `set`, ca să vezi repede dacă ai mai întâlnit una. Ai scris doar `@dataclass` și un câmp, iar programul se oprește chiar pe rândul care construiește setul.
Analogie: O garderobă cu numere. Ecusonul tău (câmpurile) hotărăște numărul cuierului (hash-ul): două ecusoane identice duc la același cuier. Dacă ți-ai putea rescrie ecusonul după ce ai lăsat haina (obiect care se schimbă), numărul s-ar schimba, iar haina n-ar mai fi pe cuierul unde o cauți (setul nu mai găsește obiectul). De aceea garderobiera refuză ecusoanele care se pot rescrie (`__hash__ = None`) și primește unul laminat (`frozen=True`). Analogia se oprește aici: garderobiera ar vedea că rescrii ecusonul, dar Python nu verifică ce faci cu un obiect după ce a intrat în set.
Cuvinte:
- set: colecție fără dubluri, care găsește un element repede după hash-ul lui
- hash: un număr calculat din obiect, cu `hash(obj)`; setul îl folosește ca să știe unde să caute
- `__eq__`: metoda care spune când două obiecte sunt egale, la `a == b`
- dataclass: o clasă la care Python scrie singur `__init__`, `__repr__` și `__eq__`, din câmpurile declarate
- frozen: un dataclass ale cărui câmpuri nu se mai pot schimba după creare
Cum merge:
1. `@dataclass` scrie `__eq__`, deci două `Rule` cu același `name` sunt egale.
2. Regula din Python: două obiecte egale trebuie să aibă același hash, deci hash-ul ar trebui calculat din aceleași câmpuri.
3. Câmpurile se pot schimba, iar un hash calculat din ele s-ar schimba și el: setul n-ar mai găsi obiectul.
4. Așa că Python pune `__hash__ = None`, iar `{Rule(...)}` cere hash-ul elementului și primește `TypeError`.
5. `@dataclass(frozen=True)` blochează câmpurile, iar Python scrie `__hash__` din ele.
Exemplu: Varianta reparată:
```python
@dataclass(frozen=True)
class Rule:
    name: str

r = Rule("brute-force")
seen = {r}
r in seen  # → True
```
Varianta greșită B: Setul nu se poate crea: hash-ul elementului e cerut la construcție și aruncă. Implicit, `__hash__` e `None`.
Varianta greșită C: Setul nu apucă să existe, deci nu poate fi gol. `__eq__` generat nu scoate nimic din set; contează `__hash__`, care lipsește.
Varianta greșită D: Atributul `__hash__` există, dar e `None`, iar apelul lui dă `TypeError`, nu `AttributeError`. `name` e setat de `__init__` generat.
Legătură: În Django, `Model.__eq__` compară cheia primară, iar `__hash__` e `hash(pk)`: același mecanism, hash-ul vine din câmpurile care hotărăsc egalitatea. Un model fără cheie primară dă `TypeError: Model instances without primary key value are unhashable`. Cardul oral `O-SNP-OOP3` (`Finding`) e aceeași greșeală, scrisă de mână: `__eq__` fără `__hash__`. Unde nu ține: un model Django se poate schimba, dar hash-ul lui vine doar din `pk`, pe care nu-l schimbi după salvare.
Cum o spui: „Un dataclass compară după valoare, dar fără `frozen=True` nu e hashable, pentru că un obiect mutabil și-ar putea schimba hash-ul în set. Pentru set sau chei de dict îl fac `frozen`.”
Verificare: Faci `Rule` `frozen=True` și încerci `r.name = "x"`. Ce se întâmplă?
Răspuns verificare: `dataclasses.FrozenInstanceError`. Imutabilitatea e chiar ce face hash-ul sigur.
Citește:
- [Python docs: dataclasses (regulile pentru `__hash__`)](https://docs.python.org/3/library/dataclasses.html)
- [Python docs: `object.__hash__`](https://docs.python.org/3/reference/datamodel.html#object.__hash__)

### oop-05
Pe scurt: Afișează `ABBase`: `super()` din `A` cheamă următoarea clasă din ordinea obiectului, adică `B`, nu părintele scris în cod, `Base`.
Problema: `Base` are o metodă `hi`. `A` și `B` o extind, fiecare adaugă litera lui și cheamă `super().hi()`. Apoi scrii `class C(A, B)` și te aștepți la `ABase`, fiindcă `A` moștenește din `Base`. Programul afișează `ABBase`, iar litera lui `B` apare fără să fi chemat-o nimeni pe nume.
Analogie: Un dosar trece printr-o linie de birouri, cu o fișă de predare lipită pe el. Fiecare birou își face partea și trimite dosarul „la următorul de pe fișă”; nu ține minte pe cine știa el că urmează. Maparea: biroul = clasa, dosarul = obiectul, fișa = MRO-ul obiectului (`C.__mro__`), „următorul de pe fișă” = `super()`. Fișa e lipită pe dosar, nu pe birou: același birou `A` trimite un dosar-`C` la `B`, dar un dosar-`A` direct la `Base`. Analogia se oprește aici: fișa nu o scrie nimeni de mână, ci Python o calculează din bazele clasei.
Cuvinte:
- moștenire multiplă: o clasă cu mai mulți părinți, ca în `class C(A, B)`
- MRO (method resolution order): lista claselor în ordinea în care Python caută o metodă; o vezi cu `C.__mro__`
- C3: algoritmul care construiește MRO-ul; păstrează ordinea bazelor din `class C(A, B)`
- `super()`: cere metoda din clasa care vine imediat după cea curentă în MRO-ul obiectului, nu din „părintele” scris în cod
- `object`: rădăcina oricărei clase în Python; stă ultima în orice MRO
Cum merge:
1. `class C(A, B)` are doi părinți. Python îi pune într-o listă, MRO-ul lui `C`: `C, A, B, Base, object`.
2. `C().hi()`: `C` nu definește `hi`, deci Python caută în MRO și găsește primul `A.hi`. Acesta întoarce `"A" + super().hi()`.
3. `super()` din `A` se uită în MRO-ul obiectului, care e un `C`, imediat după `A`. Acolo e `B`, nu `Base`.
4. `B.hi` întoarce `"B" + super().hi()`. După `B` în MRO vine `Base`.
5. `Base.hi` întoarce `"Base"`. Se adună `"A" + "B" + "Base"`.
6. `Base` apare o singură dată în MRO, deci rulează o singură dată, deși îl moștenesc și `A`, și `B`.
Exemplu: Același `A.hi`, două obiecte diferite. Pe un `A` simplu, următorul din MRO e `Base`.
```python
[c.__name__ for c in C.__mro__]
# → ['C', 'A', 'B',
#    'Base', 'object']
C().hi()  # → 'ABBase'
A().hi()  # → 'ABase'
class C2(B, A): pass
C2().hi()  # → 'BABase'
```
Varianta greșită B: Ai citit `super()` ca „părintele meu”. Pentru un `A` luat singur chiar așa e (`A().hi()` dă `ABase`), dar obiectul de aici e un `C`, iar în MRO-ul lui `C` după `A` vine `B`. `B` ar fi sărit doar dacă `A.hi` ar chema `Base.hi(self)` pe nume.
Varianta greșită C: Ai presupus că `A` și `B` își cheamă fiecare părintele, deci `Base` rulează de două ori. `Base` stă o singură dată în MRO, iar lanțul trece o singură dată prin fiecare clasă.
Varianta greșită D: Ai pus `B` primul. MRO-ul păstrează ordinea din `class C(A, B)`: `A` vine înaintea lui `B`, deci `A.hi` rulează primul. `BABase` ar ieși din `class C(B, A)`.
Legătură: În Django, `LoginRequiredMixin.dispatch` verifică utilizatorul și apoi cheamă `super().dispatch(...)`. De aceea documentația cere ca mixin-ul să fie „at the leftmost position” în `class MyView(LoginRequiredMixin, View)`: așa îi vine rândul primul în MRO, iar apoi lanțul merge mai departe. Același mecanism: fiecare clasă își face partea și cheamă `super()`. Unde nu ține: un mixin care uită `super()` nu dă nicio eroare, doar oprește lanțul; vezi OOP-13 pentru același `super()` uitat, în `__init__`.
Cum o spui: „`super()` urmează MRO-ul obiectului, nu clasa părinte scrisă în cod. La moștenire multiplă, MRO-ul e construit cu C3 și îl văd în `__mro__`; de aceea mixin-urile cheamă mereu `super()`.”
Verificare: Dacă `B.hi` întoarce doar `"B"`, fără `super()`, ce afișează `C().hi()`?
Răspuns verificare: `AB`. Lanțul se oprește la `B`, deci `Base.hi` nu mai e apelat.
Citește:
- [Python docs: super()](https://docs.python.org/3/library/functions.html#super)
- [Python docs: The Python 2.3 method resolution order](https://docs.python.org/3/howto/mro.html)
- [Django docs: LoginRequiredMixin](https://docs.djangoproject.com/en/5.2/topics/auth/default/)

### oop-06
Pe scurt: `TypeError` la `Slack()`: o clasă care nu implementează toate metodele abstracte ale unui ABC nu poate fi instanțiată.
Scop: Folosești un ABC ca să prinzi devreme o implementare incompletă, la creare, nu în producție, la primul apel.
Mecanism: `ABCMeta` ține lista metodelor abstracte neimplementate. `Slack` definește `post`, nu `send`, deci lista nu e goală, iar `object.__new__` refuză instanțierea.
Pas cu pas:
```text
Notifier: abstract = {send}
Slack(Notifier): definește post
  abstract rămas = {send}
Slack() -> TypeError
  (Can't instantiate abstract class)
```
Aplicare:
```python
class Slack(Notifier):
    def send(self, msg):
        slack.post(msg)
```
Legătură: DRF are clase de bază (`BasePermission`, `BaseAuthentication`) cu metode pe care le suprascrii; ABC-ul face contractul obligatoriu.
Limită: ABC-ul verifică doar numele metodelor, nu și semnătura. O metodă `send(self)` fără `msg` trece de verificare; mypy o prinde.
La interviu: „Un ABC cu `@abstractmethod` face contractul obligatoriu: o subclasă incompletă aruncă `TypeError` la instanțiere, nu la primul apel.”
Verificare: Adaugi în `Slack` `send(self)`, fără parametrul `msg`. Mai aruncă `Slack()`?
Răspuns verificare: Nu: ABC-ul verifică doar că metoda există. Greșeala de semnătură apare la apel sau în mypy.
Varianta greșită B: Asta ar fi comportamentul fără ABC, cu un `send` care aruncă `NotImplementedError`. ABC-ul verifică la instanțiere.
Varianta greșită C: `NotImplementedError` o arunci tu dintr-o metodă. ABC-ul aruncă `TypeError`, înainte să ruleze vreo metodă.
Varianta greșită D: Python nu potrivește metodele după rol. `post` e o metodă diferită, iar `send` rămâne abstractă.

### oop-07
Pe scurt: `Protocol` descrie un contract structural: orice clasă cu metodele potrivite îl satisface, fără să-l moștenească.
Scop: Tipezi dependențe (notificator, client SAP, repository) fără să legi implementările de o clasă de bază, inclusiv pentru cod din biblioteci externe.
Mecanism: mypy sau pyright compară metodele și semnăturile clasei cu cele din `Protocol`. La runtime nu se întâmplă nimic, decât dacă îl marchezi `@runtime_checkable`; atunci `isinstance` verifică doar că metodele există.
Pas cu pas:
```text
class Notifier(Protocol):
    def send(self, msg: str): ...
class FakeNotifier: send(...)
  (nu moștenește nimic)
scan(n: Notifier)
mypy: FakeNotifier are send -> ok
```
Aplicare:
```python
class Notifier(Protocol):
    def send(self, msg: str):
        ...
```
Legătură: E duck typing-ul pe care îl folosești deja, doar verificat static. Un fake pentru teste nu mai trebuie să moștenească nimic.
Limită: `Protocol` nu adaugă implementare comună și nu blochează instanțierea. Dacă vrei cod comun sau verificare la runtime, folosești un ABC.
La interviu: „ABC-ul e nominal și verificat la runtime: trebuie moștenit. `Protocol` e structural și verificat static: contează doar metodele. Îl prefer la granițe, pentru dependențe pe care le înlocuiesc în teste.”
Verificare: Cu `@runtime_checkable`, `isinstance(obj, Notifier)` întoarce `True` pentru un obiect care are `send(self)` fără parametri. De ce?
Răspuns verificare: Verificarea la runtime se uită doar dacă metoda există, nu și la semnătură. Semnătura o verifică doar mypy sau pyright.
Varianta greșită B: Python nu verifică tipurile la runtime. `Protocol` e pentru analiza statică (mypy, pyright), iar verificarea de la apel nu există.
Varianta greșită C: `Protocol` nu schimbă MRO-ul: clasele care îl satisfac nici nu-l moștenesc. Conflictele de MRO țin de bazele clasei, nu de contract.
Varianta greșită D: Nimic nu se blochează la import: o clasă cu semnături greșite se importă și rulează. Doar mypy sau pyright le semnalează, înainte de rulare.

### oop-08
Pe scurt: Compoziția: `ScanJob` primește un notifier în constructor. În test îi dai un fals și verifici ce a primit.
Scop: Alegi între compoziție și moștenire după cum vei testa și extinde codul.
Mecanism: `ScanJob` depinde de o interfață mică (`send(msg)`), nu de o implementare. Implementarea vine din afară, deci o poți schimba fără să atingi `ScanJob`.
Pas cu pas:
```text
prod: ScanJob(EmailNotifier(...))
test: ScanJob(FakeNotifier())
job.run() -> notifier.send(...)
test: fake.sent == ["scan gata"]
canal nou: o clasă nouă,
  ScanJob neschimbat
```
Aplicare:
```python
class ScanJob:
    def __init__(self, notifier):
        self.notifier = notifier
```
Legătură: E dependency injection, același mecanism ca `Depends` din FastAPI și `dependency_overrides` în teste.
Limită: Pentru o singură implementare care nu se va schimba, injecția poate fi exagerată. Dar dacă testezi codul, injecția își plătește costul.
La interviu: „Prefer compoziția: clasa primește colaboratorii în constructor. În teste pun un fake, iar un canal nou e o clasă nouă, fără să modific clasa existentă.”
Verificare: Cum verifici într-un test, fără rețea, că un `ScanJob` eșuat trimite exact o notificare de eroare?
Răspuns verificare: Îi dai un `FakeNotifier` care ține mesajele într-o listă, provoci eșecul și verifici lista: un singur mesaj, cu textul așteptat.
Varianta greșită B: Moștenirea înmulțește clasele (câte una pe canal) și leagă notificarea de logica de scanare. Un client cu două canale ar cere încă o clasă.
Varianta greșită C: Fiecare canal nou modifică `ScanJob`, iar testul trebuie să acopere toate ramurile.
Varianta greșită D: Un notifier global trebuie înlocuit cu `patch` în fiecare test și e partajat între teste.

### oop-09
Pe scurt: Suprascrii `__new__` când trebuie să controlezi crearea obiectului: tipuri imutabile sau un cache de instanțe.
Scop: Știi ce face fiecare metodă, ca să nu suprascrii `__new__` fără motiv.
Mecanism: `Cls(...)` apelează întâi `Cls.__new__(cls, ...)`, care creează și întoarce obiectul. Apoi, dacă obiectul e o instanță a clasei, apelează `__init__` pe el. La un `str` sau `tuple`, valoarea e fixată la creare, deci `__init__` nu o mai poate schimba.
Pas cu pas:
```text
Host("A.example")
-> __new__: creează obiectul
   (aici poți normaliza un str)
-> __init__: inițializează
   (str e deja imutabil)
```
Aplicare:
```python
class Host(str):
    def __new__(cls, v):
        return super().__new__(
            cls, v.lower())
```
Legătură: `__new__` stă și în spatele metaclaselor și al tipurilor imutabile din biblioteca standard.
Limită: Un singleton prin `__new__` e rar necesar în Python: un modul e deja instanțiat o singură dată.
La interviu: „`__new__` creează obiectul, `__init__` îl inițializează. Suprascriu `__new__` doar la tipuri imutabile sau când vreau să întorc o instanță existentă; în rest, `__init__`.”
Verificare: De ce `Host("A.example")` nu poate fi normalizat la litere mici în `__init__`?
Răspuns verificare: Valoarea unui `str` e fixată în `__new__`. În `__init__` obiectul există deja și e imutabil.
Varianta greșită B: `__init__` poate arunca excepții: validarea obișnuită a argumentelor stă acolo (sau în `__post_init__` la dataclass). `__new__` nu aduce nimic în plus.
Varianta greșită C: Atributele obligatorii sunt parametri ai lui `__init__`, care îi poate cere și verifica; `__new__` nu e locul lor.
Varianta greșită D: Moștenirea multiplă nu cere `__new__`; ordinea apelurilor o dă MRO-ul.

### oop-10
Pe scurt: `ValueError` chiar la definirea clasei: dataclass-ul refuză `list` ca valoare implicită. Corect: `field(default_factory=list)`.
Problema: Faci un `Report` cu `@dataclass` și scrii `findings: list = []`, ca fiecare raport să pornească cu lista goală. Câmpul arată ca oricare altul. Python refuză însă clasa înainte să existe vreun raport, cu `ValueError` pe rândul cu lista.
Analogie: Un formular tipărit are câmpul „Observații” deja completat cu un caiet, iar fotocopiezi formularul pentru fiecare angajat. Caietul n-a fost copiat: toate formularele arată spre același caiet, iar o observație scrisă de unul apare la toți. Soluția e să nu pui caietul în formular, ci instrucțiunea „ia un caiet nou”. Maparea: formularul = clasa, copia lui = instanța, caietul = lista, instrucțiunea = `default_factory`. Analogia se oprește aici: formularul nu observă singur că pui un caiet; dataclass-ul doar ghicește, după un semn (obiectul nu are hash).
Cuvinte:
- valoare implicită: ce primește un câmp când nu i-o dai la creare
- mutabil: care se schimbă pe loc; `append` modifică aceeași listă, nu face una nouă
- atribut de clasă: o variabilă din corpul clasei; e una singură, văzută prin toate instanțele
- dataclass: o clasă la care Python scrie singur `__init__`, `__repr__` și `__eq__`, din câmpurile declarate
- hash: numărul calculat din obiect, cu `hash(obj)`; listele, dict-urile și set-urile nu au hash, deci sunt „nehashable”
- `default_factory`: o funcție pe care dataclass-ul o cheamă la fiecare instanță nouă, ca să facă valoarea implicită
Cum merge:
1. Valoarea implicită a unui câmp devine un atribut al clasei. Se evaluează o singură dată, când Python definește clasa.
2. `__init__` generat pune acea valoare în `self.findings`, deci toate instanțele primesc același obiect `list`.
3. Dataclass-ul nu poate afla dacă un obiect oarecare se schimbă. Folosește o aproximare: o valoare nehashable e socotită mutabilă. Lista nu are hash, deci clasa e refuzată imediat, cu `ValueError`. (Așa e din Python 3.11; înainte dataclass-ul verifica doar tipurile `list`, `dict` și `set`.)
4. Repararea: `findings: list = field(default_factory=list)`. La fiecare `Report()` dataclass-ul cheamă `list()`, deci fiecare raport are lista lui.
5. Aproximarea are o gaură: o instanță a unei clase obișnuite (fără `__eq__` propriu) are hash, deci trece de verificare, iar toate rapoartele ar împărți acea instanță.
Exemplu: Cu `default_factory`, fiecare raport are lista lui.
```python
@dataclass
class Report:
    findings: list = field(
        default_factory=list)

a, b = Report(), Report()
a.findings.append("x")
b.findings  # → []
```
Varianta greșită B: Asta e riscul real, și chiar se întâmplă cu un atribut de clasă obișnuit (`class C: x = []`) sau cu `def f(x=[])`. Dataclass-ul tocmai îl oprește: dă `ValueError` înainte să existe vreun raport.
Varianta greșită C: Valoarea implicită nu se copiază: se evaluează o singură dată, iar toate instanțele ar primi același obiect. O listă nouă la fiecare instanță aduce doar `default_factory`.
Varianta greșită D: Un câmp cu valoare implicită nu e obligatoriu la `Report()`. Eroarea apare mai devreme, la definirea clasei, și e `ValueError`, nu `TypeError`.
Legătură: Django are aceeași grijă pentru câmpurile de model: `JSONField(default={})` primește avertismentul `fields.E010` („default should be a callable instead of an instance so that it's not shared between all field instances”), iar reparația e `default=dict`. Același mecanism: un obiect creat o dată, văzut de toate instanțele. Unde nu ține: Django doar avertizează (`manage.py check`) și verifică „nu e callable”, nu „nu are hash”. Aceeași capcană: PY-01 (`def f(x=[])`) și OOP-01 (lista din corpul clasei). În C++, un inițializator de membru (`std::vector<int> findings{…};`) se evaluează la fiecare obiect nou, deci capcana nu există. Unde nu ține: Python evaluează valoarea implicită o singură dată, la definirea clasei.
Cum o spui: „O valoare implicită se evaluează o dată, deci o listă ar fi comună tuturor instanțelor. Dataclass-ul o refuză cu `ValueError`, iar eu folosesc `field(default_factory=list)`.”
Verificare: Într-un dataclass scrii `owner: Owner = Owner()`, unde `Owner` e o clasă obișnuită, fără `__eq__`. Primești `ValueError`?
Răspuns verificare: Nu. O instanță obișnuită are hash, deci trece de verificare, dar toate rapoartele împart același `Owner`. Corect: `field(default_factory=Owner)`.
Citește:
- [Python docs: dataclasses, mutable default values](https://docs.python.org/3/library/dataclasses.html#mutable-default-values)
- [Django docs: verificările pentru câmpuri (fields.E010)](https://docs.djangoproject.com/en/5.2/ref/checks/)
- [C++ draft: Initializing bases and members](https://eel.is/c++draft/class.base.init)

### oop-11
Pe scurt: Instanțe fără `__dict__`: mai puțină memorie, iar atributele noi, nedeclarate, sunt interzise.
Scop: Știi când merită `__slots__`: milioane de obiecte mici, cum ar fi evenimentele dintr-un log.
Mecanism: Clasa rezervă locuri fixe pentru atributele numite, iar instanțele nu mai primesc dicționar. O atribuire la un nume nedeclarat aruncă `AttributeError`.
Pas cu pas:
```text
fără slots: obj.__dict__ = {...}
cu slots: rule, host (locuri fixe)
obj.rule = "x"   -> ok
obj.hots = "y"   -> AttributeError
```
Aplicare: Cu dataclass, `@dataclass(slots=True)` (3.10+) generează `__slots__` din câmpuri.
Legătură: Un pipeline care ține în memorie milioane de evenimente parsate (PF) câștigă vizibil memorie cu `slots`.
Limită: Fără `__dict__` nu merg `functools.cached_property` și atributele dinamice. La moștenire, fiecare clasă din lanț trebuie să-și declare slot-urile.
La interviu: „`__slots__` elimină `__dict__`-ul fiecărei instanțe: economisesc memorie la multe obiecte mici și prind greșelile de nume de atribut. Atributele rămân modificabile.”
Verificare: Atributele dintr-o clasă cu `__slots__` sunt imutabile?
Răspuns verificare: Nu. Le poți schimba liber; doar nu poți adăuga atribute noi. Pentru imutabilitate folosești `frozen=True`.
Varianta greșită B: Atributele din slot-uri se pot reatribui: `obj.rule = 5` merge. Imutabilitatea o dau `frozen=True` sau un tuplu.
Varianta greșită C: `__slots__` nu adaugă nicio sincronizare: accesul concurent are aceleași reguli ca înainte, deci tot ai nevoie de lock.
Varianta greșită D: Python nu validează tipuri la atribuire; anotările sunt doar indicii pentru analiza statică. Validarea o face Pydantic.

### oop-12
Pe scurt: Încalcă substituția Liskov: codul care primește un `Repo` și apelează `save()` crapă când primește subclasa.
Scop: Recunoști moștenirea folosită greșit: subclasa promite prin moștenire o capacitate pe care apoi o refuză.
Mecanism: Un apelant tipat pe `Repo` are dreptul să apeleze `save()`. Cu `ReadOnlyRepo`, apelul aruncă la runtime, deci apelantul ar trebui să știe ce subclasă are, adică exact ce moștenirea ar fi trebuit să ascundă.
Pas cu pas:
```text
def archive(repo: Repo):
    repo.save(x)
archive(SqlRepo())      -> ok
archive(ReadOnlyRepo()) -> crapă
fix: Reader + Writer separate
```
Aplicare:
```python
class Reader(Protocol):
    def get(self, id): ...

class Writer(Protocol):
    def save(self, obj): ...
```
Legătură: E principiul de segregare a interfețelor: interfețe mici, pe rol. În DRF, `ReadOnlyModelViewSet` e o clasă separată, nu o subclasă care refuză scrierea.
Limită: Uneori o bibliotecă îți impune o interfață mare. Atunci documentezi clar restricția și o verifici în teste.
La interviu: „Dacă o subclasă aruncă `NotImplementedError` pe o metodă a părintelui, încalcă Liskov. Aș sparge interfața în roluri mai mici, `Reader` și `Writer`, iar fiecare clasă implementează doar ce poate face.”
Verificare: Un `Square(Rectangle)` cu `set_width` care schimbă și înălțimea: ce test al lui `Rectangle` pică?
Răspuns verificare: Cel care setează lățimea 2 și înălțimea 3 și se așteaptă la aria 6. Un `Square` nu poate respecta contractul lui `Rectangle`.
Varianta greșită B: Problema nu e câte face clasa, ci că refuză contractul moștenit. Responsabilitatea unică nu e încălcată aici.
Varianta greșită C: Așa se ascunde o eroare de design. Contractul părintelui spune că `save()` funcționează, iar o interfață nu se restrânge prin subclasă.
Varianta greșită D: Performanța nu e problema: o excepție aruncată rar costă puțin. Defectul e că apelantul crapă la runtime.

### oop-13
Pe scurt: `AttributeError`: `Scanner.__init__` nu cheamă `super().__init__()`, deci `ready` nu e setat niciodată.
Problema: `Base` pune `self.ready = True` în `__init__`. `Scanner` extinde `Base`, dar are nevoie de un `host`, așa că își scrie propriul `__init__`. `Scanner("h1")` merge fără nicio eroare. Abia când citești `.ready` programul cade cu `AttributeError`: atributul pe care îl credeai moștenit nu există.
Analogie: Un angajat nou trece prin onboarding. Firma are un onboarding general (cardul de acces) și departamentul are unul al lui. Dacă departamentul își scrie procedura proprie și nu scrie „la început, fă și onboardingul general”, angajatul nu primește cardul, iar asta se vede abia la prima ușă. Maparea: onboardingul = `__init__`, departamentul = subclasa, „fă și onboardingul general” = `super().__init__()`, cardul = atributul `ready`. Analogia se oprește aici: în Python „fă și pe cel general” e un apel obișnuit, pe care îl poți pune oriunde în corp, de obicei primul, iar lipsa lui nu oprește nimic.
Cuvinte:
- `__init__`: metoda care pune atributele inițiale pe obiect; Python o cheamă după ce obiectul a fost creat
- subclasă: clasă care moștenește de la alta; `class Scanner(Base)`
- suprascriere: o metodă cu același nume în subclasă; Python o alege pe ea, nu pe cea din clasa de deasupra
- `super()`: obiectul prin care chemi metoda din clasa de deasupra
- atribut: o valoare ținută pe obiect, ca `self.ready`
Cum merge:
1. `Scanner("h1")` cere `__init__`. Python îl caută întâi în `Scanner` și îl găsește acolo.
2. Python se oprește la prima potrivire. `Base.__init__` rămâne în clasa `Base`, nechemat.
3. `Scanner.__init__` setează doar `self.host`. Obiectul se creează fără eroare.
4. Nimeni n-a setat `ready`. Atributul nu există (nu e `None`), deci citirea lui ridică `AttributeError`.
5. Reparația: `super().__init__()` în `Scanner.__init__`, de obicei primul rând. Documentația Python cere asta explicit: `__init__` al subclasei „must explicitly call” pe cel al bazei.
Exemplu: Cu apelul în `Scanner.__init__`, `Base` își pune atributul.
```python
class Scanner(Base):
    def __init__(self, host):
        super().__init__()
        self.host = host

Scanner("h1").ready  # → True
```
Varianta greșită B: Ai presupus că `Base.__init__` rulează singur, fiindcă `Scanner` moștenește de la `Base`. Moștenirea te ajută doar când subclasa nu are propriul `__init__`. Aici are, iar el îl înlocuiește pe cel din `Base`.
Varianta greșită C: Un atribut care n-a fost niciodată setat nu valorează `None`: nu există. `None` ar apărea doar dacă cineva ar scrie `self.ready = None`.
Varianta greșită D: Apelul `Scanner("h1")` se potrivește exact cu `Scanner.__init__(self, host)`, deci crearea merge. Eroarea vine mai târziu, la citirea lui `ready`.
Legătură: În Django, un `save()` suprascris fără `super().save()` nu mai salvează nimic. Documentația spune: „If you forget to call the superclass method, the default behavior won't happen and the database won't get touched.” Același mecanism: metoda suprascrisă o înlocuiește pe cea din bază, iar baza rulează doar dacă o chemi. Unde nu ține: la `save()` nu cade nimic cu eroare, doar datele nu ajung în baza de date. Același `super()` uitat rupe lanțul de la OOP-05. În C++, constructorul bazei rulează singur, înaintea celui din derivată: dacă nu-l numești, se cheamă cel implicit, iar fără unul implicit codul nu compilează. Unde nu ține: Python nu cheamă niciodată singur `Base.__init__`, iar uitat, nu dă nicio eroare la creare.
Cum o spui: „Un `__init__` suprascris îl înlocuiește pe al părintelui; dacă vreau și inițializarea lui, apelez explicit `super().__init__()`, de obicei primul.”
Verificare: Dacă `Scanner` nu definește deloc `__init__`, ce se întâmplă la `Scanner("h1")`?
Răspuns verificare: Se apelează `Base.__init__`, care nu primește `host`, deci aruncă `TypeError` pentru argumentul în plus.
Citește:
- [Python docs: object.__init__](https://docs.python.org/3/reference/datamodel.html#object.__init__)
- [Django docs: Overriding predefined model methods](https://docs.djangoproject.com/en/5.2/topics/db/models/#overriding-predefined-model-methods)
- [C++ draft: Initializing bases and members](https://eel.is/c++draft/class.base.init)

### oop-14
Pe scurt: Fiecare regulă e o clasă sau o funcție cu aceeași interfață, înregistrată într-o listă pe care motorul o parcurge.
Scop: Construiești cod care crește prin adăugare, nu prin modificare (open/closed), important când regulile de detecție se schimbă des.
Mecanism: Motorul știe doar interfața: `matches(event)` și `alert(event)`. Regulile se înregistrează, de exemplu cu un decorator, iar motorul le aplică pe rând. O regulă nouă înseamnă un fișier nou și un test nou.
Pas cu pas:
```text
@register class BruteForce
@register class PrivEscalation
engine: for r in RULES:
          if r.matches(ev): alert
regulă nouă = fișier nou
engine: neschimbat
```
Aplicare:
```python
RULES = []

def register(cls):
    RULES.append(cls())
    return cls
```
Legătură: Pattern-ul strategy cu registru; în Django, `INSTALLED_APPS` și semnalele funcționează pe aceeași idee de înregistrare.
Limită: Un registru global se umple la import: în teste îl golești sau construiești motorul cu o listă explicită de reguli.
La interviu: „Aș defini o interfață comună pentru reguli și un registru. Motorul le parcurge fără să le cunoască, deci o regulă nouă e cod nou, testat separat, fără să ating motorul.”
Verificare: Cum testezi motorul fără să depinzi de regulile reale din registru?
Răspuns verificare: Construiești motorul cu o listă explicită de reguli false (una care se potrivește, una care nu) și verifici alertele produse.
Varianta greșită B: Mutarea `if/elif` într-un alt modul nu schimbă nimic: fiecare regulă nouă tot modifică același cod, doar în alt fișier.
Varianta greșită C: O clasă cu câte o metodă pe regulă se modifică la fiecare regulă nouă și crește la nesfârșit; motorul nu rămâne închis.
Varianta greșită D: `eval` pe stringuri e un risc de securitate (execuție de cod) și codul nu poate fi tipat sau testat bine, chiar dacă vine dintr-un fișier.

### oop-15
Pe scurt: Adapter. Fiecare SIEM primește o clasă care traduce `send(alert)` în API-ul lui.
Scop: Codul de detecție nu trebuie să știe ce SIEM are clientul. Un SIEM nou înseamnă o clasă nouă, nu modificări în tot codul.
Mecanism: Definești interfața pe care o vrei (`send(alert)`), de exemplu ca `Protocol` sau clasă abstractă. Fiecare adapter o implementează și face traducerea: formatul alertei, autentificarea, endpoint-ul. Codul care trimite primește un obiect cu `send` și nu știe ce e în spate. Alegerea adapterului se face o singură dată, din configurare.
Pas cu pas:
```text
Engine -> siem.send(alert)
  SplunkAdapter   -> HEC, JSON
  SentinelAdapter -> Log Ingestion
  QRadarAdapter   -> syslog / LEEF
alegerea: din config, o dată
```
Aplicare:
```python
class Siem(Protocol):
    def send(self, alert: Alert): ...

class SplunkAdapter:
    def __init__(self, client):
        self.client = client
    def send(self, alert):
        self.client.post_event(
            to_splunk(alert))
```
Legătură: Ai făcut asta la integrarea Milestone: un endpoint separat ascundea API-ul Milestone de restul backendului. E și principiul din OOP-14: depinzi de o interfață, nu de implementări concrete.
Limită: Adapterul ascunde diferențele de format, nu pe cele de comportament: un SIEM poate avea rate limit sau livrare asincronă. Acolo ai nevoie de retry și coadă, nu doar de traducere.
La interviu: „Un Adapter pe SIEM: codul de detecție vede doar `send(alert)`, iar fiecare adapter traduce formatul și autentificarea. Un SIEM nou e o clasă nouă, aleasă din configurare.”
Verificare: Cum testezi codul care trimite alerte, fără un SIEM real?
Răspuns verificare: Îi dai un adapter fals care ține alertele într-o listă și verifici lista. Interfața comună face înlocuirea ușoară.
Varianta greșită B: Singleton controlează câte instanțe există. Nu rezolvă faptul că cele trei API-uri sunt diferite.
Varianta greșită C: Observer distribuie un eveniment la mai mulți ascultători. SIEM-urile nu se abonează la nimic; problema e traducerea către API-uri diferite.
Varianta greșită D: Template Method fixează pașii unui algoritm într-o clasă de bază. Nu adaptează API-uri externe pe care nu le controlezi.

### oop-16
Pe scurt: Observer. `AlertService` anunță evenimentul, iar emailul, SIEM-ul și dashboard-ul se abonează singure.
Scop: Reacțiile la un eveniment se schimbă des. Fără Observer, fiecare reacție nouă înseamnă o modificare în serviciul care creează alerta.
Mecanism: Serviciul ține o listă de ascultători (callback-uri sau obiecte cu `on_alert`). La crearea alertei îi apelează pe rând. Ascultătorii se înregistrează la pornire, deci serviciul nu-i cunoaște. Între procese, același pattern devine publish/subscribe printr-un broker (RabbitMQ, Redis).
Pas cu pas:
```text
pornire: subscribe(email)
         subscribe(siem)
         subscribe(dashboard)
create(alert)
  -> pentru fiecare ascultător:
       on_alert(alert)
```
Aplicare:
```python
class AlertService:
    def __init__(self):
        self._subs = []
    def subscribe(self, fn):
        self._subs.append(fn)
    def create(self, alert):
        save(alert)
        for fn in self._subs:
            fn(alert)
```
Legătură: Semnalele Django (`post_save`) sunt un Observer în proces. Între servicii devine un fanout exchange RabbitMQ (RMQ-08), fiecare consumator cu coada lui.
Limită: În proces, un ascultător lent sau care aruncă excepție blochează sau strică `create`. Prinzi excepțiile per ascultător sau muți reacțiile într-o coadă (Celery, broker).
La interviu: „Observer: serviciul publică „alertă creată”, iar email, SIEM și dashboard se abonează. O reacție nouă nu atinge serviciul. Între servicii fac același lucru cu un broker.”
Verificare: Trimiterea în SIEM durează 2 s. Ce se întâmplă cu `create` și cum rezolvi?
Răspuns verificare: `create` durează și el 2 s, pentru că ascultătorii rulează sincron. Muți trimiterea într-un task Celery sau o publici pe o coadă.
Varianta greșită B: Adapter traduce o interfață în alta. Nu decuplează producătorul evenimentului de lista reacțiilor.
Varianta greșită C: Factory creează obiecte. Aici problema e cine e anunțat când apare alerta, nu cum se construiesc destinațiile.
Varianta greșită D: Trei wrappere pe serviciu tot ar trebui adăugate în codul care îl construiește și nu s-ar putea activa separat. Observer e făcut pentru reacții la evenimente.

### oop-17
Pe scurt: Un registry folosit ca factory: decoratorul pune fiecare clasă în `RULES`, iar motorul le creează după id, fără să le știe numele.
Scop: Adaugi reguli de detecție des. Cu registry, o regulă nouă e un fișier nou, fără modificări în motor (open/closed).
Mecanism: Un decorator de clasă rulează când e definită clasa, adică la import. `register` adaugă clasa în dict și o întoarce neschimbată. Motorul iterează `RULES.values()` și instanțiază fiecare regulă. Codul motorului nu conține niciun nume de regulă.
Pas cu pas:
```text
import rules.login
  -> @register: RULES["LOGIN-002"]
import rules.priv
  -> @register: RULES["PRIV-001"]
Engine.default()
  -> [cls() for cls in RULES.values()]
```
Aplicare:
```python
class Engine:
    @classmethod
    def default(cls):
        return cls(r() for r in
                   RULES.values())
```
Legătură: E soluția din exercițiul k12 și continuarea lui OOP-14 (Strategy). Pluginurile pytest și rutele FastAPI (`@app.get`) se înregistrează la fel, printr-un decorator.
Limită: Regulile apar în registry doar dacă modulul lor e importat. Uiți un import și regula lipsește fără nicio eroare; de aceea importi explicit pachetul de reguli sau folosești entry points.
La interviu: „E un registry: decoratorul înregistrează clasa la import, iar motorul instanțiază tot ce e în registry. O regulă nouă e un fișier nou, iar motorul rămâne neschimbat.”
Verificare: De ce `register` întoarce `cls`?
Răspuns verificare: Decoratorul înlocuiește numele clasei cu ce întoarce. Fără `return cls`, `OffHours` ar deveni `None` în modul.
Varianta greșită B: Singleton limitează o clasă la o instanță. Aici `RULES` ține clase, iar motorul poate crea câte instanțe vrea.
Varianta greșită C: Decorator-ul GoF împachetează un obiect ca să-i extindă comportamentul. `register` nu schimbă clasa; doar o notează.
Varianta greșită D: Nimic nu ascultă modificările din `RULES`. Dict-ul e citit când motorul își creează regulile, iar regulile nu se reînregistrează.

### oop-18
Pe scurt: Unit of Work. Sesiunea ține evidența obiectelor noi, modificate și șterse și le scrie împreună, într-o tranzacție, la `commit()`.
Scop: Schimbările care țin de aceeași operație ajung în bază toate sau deloc, iar codul de domeniu nu scrie SQL pentru fiecare modificare.
Mecanism: `session.add(obj)` marchează obiectul ca nou. Modificările pe obiectele încărcate sunt observate automat. La flush, sesiunea calculează ordinea și trimite INSERT, UPDATE și DELETE; la `commit()` confirmă tranzacția, la `rollback()` renunță la tot. Identity map-ul garantează un singur obiect Python per rând, în aceeași sesiune.
Pas cu pas:
```text
s.add(alert)        -> nou
rule.enabled = False -> modificat
s.delete(old)       -> șters
s.commit():
  INSERT, UPDATE, DELETE
  într-o singură tranzacție
```
Aplicare:
```python
with Session(engine) as s, s.begin():
    s.add(Alert(rule_id="R1"))
    rule = s.get(Rule, 7)
    rule.hits += 1
# commit la ieșire, rollback la
# excepție
```
Legătură: E ce ai văzut în SQA-14 și SQA-01 (identity map). Diferența față de Django: acolo fiecare `obj.save()` scrie imediat (Active Record); aici sesiunea strânge tot și scrie la final.
Limită: O sesiune nu e thread-safe și nu trebuie ținută mult timp: una pe request sau pe task. Cu cât trăiește mai mult, cu atât ține mai multe obiecte în memorie și date mai vechi.
La interviu: „`Session` e un Unit of Work cu identity map: adună modificările și le scrie într-o tranzacție la commit. Spre deosebire de Active Record din Django, obiectele nu se salvează singure.”
Verificare: Modifici un obiect încărcat, dar nu chemi `commit()`, iar sesiunea se închide. Ce se întâmplă?
Răspuns verificare: Modificarea se pierde: tranzacția e anulată la închidere. Nimic nu ajunge în bază fără commit.
Varianta greșită B: Sesiunea nu e o conexiune globală: o creezi pe request sau pe task, iar conexiunile vin dintr-un pool separat.
Varianta greșită C: Active Record e modelul din Django ORM (`obj.save()`). În SQLAlchemy obiectele nu se salvează singure.
Varianta greșită D: Sesiunea are stare: identity map-ul și lista de modificări. Tocmai starea asta face posibil Unit of Work; ea nu doar traduce apeluri în SQL.
