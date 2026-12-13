# PROTOTIP (de aruncat): trei forme ale explicației unei grile, pe ecranul real de după răspuns.
# Întrebarea: ce formă a explicației îl învață pe un începător (6c din grilling-ul pentru livrarea zilnică)?
# python3 prototype/explicatie-grile/capture.py && python3 prototype/explicatie-grile/build.py
#   → prototype/explicatie-grile/index.html (static, fără JS obligatoriu; #oop-04-A … #aio-08-C)
import html, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
CAP = json.loads((HERE / "captura.json").read_text())

def md(s):
    """Text cu `cod` → HTML."""
    s = html.escape(s, quote=False)
    return re.sub(r"`([^`]+)`", lambda m: "<code>" + m.group(1) + "</code>", s)

KW = r"\b(class|def|return|True|False|None|async|await|import|from|in)\b"
def code(src):
    out = []
    for ln in src.strip("\n").split("\n"):
        n = len(ln) - len(ln.lstrip(" "))
        body, com = (ln.split("#", 1) + [None])[:2] if "#" in ln else (ln, None)
        def tok(m):
            t = html.escape(m.group(0), quote=False)
            return '<span class="tk-s">' + t + "</span>" if m.group(0)[0] in "\"'" else '<span class="tk-k">' + t + "</span>"
        parts, last = [], 0
        for m in re.finditer(r'"[^"]*"|\'[^\']*\'|' + KW, body):
            parts.append(html.escape(body[last:m.start()], quote=False)); parts.append(tok(m)); last = m.end()
        b = "".join(parts) + html.escape(body[last:], quote=False)
        if com is not None: b += '<span class="tk-c">#' + html.escape(com, quote=False) + "</span>"
        out.append('<span class="ln"' + (' style="--n:%d"' % n if n else "") + ">" + b + "</span>")
    return '<pre class="code wrap"><code>' + "".join(out) + "</code></pre>"

def sec(h, body, cls=""):
    return '<div class="xp-sec' + (" " + cls if cls else "") + '"><div class="xp-h">' + h + "</div>" + body + "</div>"
p = lambda s: '<p class="rt">' + md(s) + "</p>"
band = lambda n, t: '<div class="gs-band"><span class="gs-n">' + str(n) + "</span>" + t + "</div>"
voc = lambda items: '<dl class="gs-voc">' + "".join("<div><dt>" + md(t) + "</dt><dd>" + md(d) + "</dd></div>" for t, d in items) + "</dl>"
steps = lambda items: '<ol class="gs-steps">' + "".join("<li>" + md(x) + "</li>" for x in items) + "</ol>"
ul = lambda items, cls: '<ul class="' + cls + '">' + "".join("<li>" + md(x) + "</li>" for x in items) + "</ul>"
ver = lambda q, a: sec("Verifică-te", p(q) + '<details class="gs-ans"><summary>Arată răspunsul</summary><div>' + p(a) + "</div></details>", "ver")
def alts(opts, gr, chosen):
    return sec("Celelalte variante", "".join('<div class="xp-alt"><div class="xp-opt">„' + md(opts[i]) + "”</div>" + p(gr[i]) + "</div>" for i in sorted(gr) if i != chosen))
why = lambda opts, gr, i: sec("De ce nu „" + md(opts[i]) + "”", p(gr[i]), "warn")
fold = lambda title, inner: '<details class="gs-ans"><summary>' + title + "</summary><div>" + inner + "</div></details>"

G = {}

# ---------------------------------------------------------------- oop-04
O = {1: "Un set cu elementul `Rule(name='brute-force')`", 2: "`set()` gol: obiectele cu `__eq__` generat sunt scoase din set", 3: "AttributeError: `Rule` nu are metoda `__hash__` definită"}
GR = {1: "Setul nu se poate crea: hash-ul elementului e cerut la construcție și aruncă. Implicit, `__hash__` e `None`.",
      2: "Setul nu apucă să existe, deci nu poate fi gol. `__eq__` generat nu scoate nimic din set; contează `__hash__`, care lipsește.",
      3: "Atributul `__hash__` există, dar e `None`, iar apelul lui dă `TypeError`, nu `AttributeError`. `name` e setat de `__init__` generat."}
INTV = "„Un dataclass compară după valoare, dar fără `frozen=True` nu e hashable, pentru că un obiect mutabil și-ar putea schimba hash-ul în set. Pentru set sau chei de dict îl fac `frozen`.”"
VQ, VA = "Faci `Rule` `frozen=True` și încerci `r.name = \"x\"`. Ce se întâmplă?", "`dataclasses.FrozenInstanceError`. Imutabilitatea e chiar ce face hash-ul sigur."
LEAD = "Corect: `TypeError: unhashable type: 'Rule'`. Setul nici nu apucă să se creeze."
FIX = '''@dataclass(frozen=True)
class Rule:
    name: str

r = Rule("brute-force")
seen = {r}
r in seen  # → True'''
G["oop-04"] = {
 "B": '<p class="xp-lead">' + md(LEAD) + "</p>"
  + band(1, "Ideea")
  + sec("Ce problemă apare", p("Ai reguli de detecție, fiecare cu un nume. Vrei să afli repede dacă ai mai văzut o regulă, așa că le ții într-un `set`. Ai scris doar `@dataclass` și un câmp, dar programul se oprește chiar pe rândul care construiește setul."))
  + sec("Analogie", p("O garderobă cu numere. Numărul cuierului (hash-ul) se calculează din ce scrie pe ecusonul tău (câmpurile). Dacă ți-ai putea rescrie ecusonul după ce ai lăsat haina (obiect mutabil), numărul n-ar mai corespunde și haina nu s-ar mai găsi pe cuierul ei (setul nu mai găsește obiectul). De aceea garderobiera refuză ecusoanele care se pot rescrie. Un ecuson laminat (`frozen=True`) e primit."), "gs-an")
  + band(2, "Cum funcționează")
  + sec("Cuvintele de care ai nevoie", voc([
      ("set", "colecție fără dubluri, care găsește un element repede după hash-ul lui"),
      ("hash", "un număr calculat din obiect, cu `hash(obj)`; setul îl folosește ca să știe unde să caute"),
      ("`__eq__`", "metoda care spune când două obiecte sunt egale, la `a == b`"),
      ("dataclass", "o clasă la care Python scrie singur `__init__`, `__repr__` și `__eq__`, din câmpurile declarate"),
      ("frozen", "un dataclass ale cărui câmpuri nu se mai pot schimba după creare")]))
  + sec("Pas cu pas", steps([
      "`@dataclass` scrie `__eq__`: două `Rule` cu același `name` sunt egale.",
      "Regula din Python: două obiecte egale trebuie să aibă același hash.",
      "Câmpurile unui dataclass obișnuit se pot schimba, deci și un hash calculat din ele s-ar schimba.",
      "Un obiect al cărui hash se schimbă s-ar „pierde” în set. Așa că Python pune `__hash__ = None`: obiectul nu are hash.",
      "`{Rule(...)}` cere hash-ul elementului și primește `TypeError`.",
      "Cu `@dataclass(frozen=True)` câmpurile nu se mai schimbă, iar Python scrie și `__hash__`, din câmpuri."]))
  + sec("Exemplu", p("Varianta reparată:") + code(FIX))
  + band(3, "Ca să nu greșești")
  + why(O, GR, 1) + alts(O, GR, 1)
  + sec("Nu confunda", ul([
      "`__hash__ = None` nu înseamnă că atributul lipsește: există și e `None`. De aceea eroarea e `TypeError`, nu `AttributeError`.",
      "`eq=True` e implicit: nu l-ai scris, dar e acolo.",
      "`unsafe_hash=True` forțează un hash pe un obiect care se poate schimba. Merge doar dacă nu-l modifici cât stă în set."], "gs-conf"))
  + sec("Unde l-ai văzut deja", p("La `__eq__` scris de mână (cardul cu `Finding`): obiectele egale trebuie să aibă același hash. În Django, două instanțe de model sunt egale dacă au aceeași cheie primară, iar hash-ul vine tot din ea."))
  + sec("La interviu", p(INTV), "intv") + ver(VQ, VA)
  + sec("Citește mai departe", '<ul class="gs-read"><li><a href="https://docs.python.org/3/library/dataclasses.html">Python docs: dataclasses</a></li></ul>'),
 "C": '<p class="xp-lead">' + md(LEAD) + "</p>" + why(O, GR, 1)
  + sec("Problema", p("Pui reguli într-un `set`, ca să vezi repede dacă ai mai întâlnit una. Python refuză pe rândul care construiește setul."))
  + sec("Trei cuvinte", voc([
      ("hash", "un număr calculat din obiect; setul îl folosește ca să știe unde să caute"),
      ("`__eq__`", "metoda care spune când două obiecte sunt egale"),
      ("frozen", "dataclass ale cărui câmpuri nu se mai pot schimba")]))
  + sec("Cum merge", steps([
      "`@dataclass` scrie `__eq__`, deci compară după câmpuri.",
      "Câmpurile se pot schimba, deci un hash calculat din ele s-ar schimba și el, iar setul n-ar mai găsi obiectul.",
      "Așa că Python pune `__hash__ = None`, iar `{Rule(...)}` dă `TypeError`.",
      "`@dataclass(frozen=True)` blochează câmpurile și aduce `__hash__` înapoi."]))
  + alts(O, GR, 1)
  + sec("La interviu", fold("Cum o spui", p(INTV)), "intv") + ver(VQ, VA),
}

# ---------------------------------------------------------------- aio-08
O = {1: "Corutina nu pornește până nu faci `await` pe obiectul `Task` întors", 2: "Rulează sincron, în threadul apelantului, și blochează bucla până termină", 3: "Pornește un thread nou pentru fiecare task, ca `to_thread`"}
GR = {1: "`create_task` programează imediat corutina pe buclă; nu așteaptă un `await`.",
      2: "`create_task` întoarce imediat; corutina rulează pe buclă, nu blochează apelantul.",
      3: "Task-urile rulează toate pe threadul buclei; nu se creează threaduri."}
INTV = "„Păstrez referința la task-urile create cu `create_task` și le tratez excepțiile; altfel pot dispărea sau eșua tăcut. Lucrul care trebuie să ajungă la destinație îl pun într-o coadă durabilă.”"
VQ, VA = "Unde ai anula și aștepta task-urile din `background` într-o aplicație FastAPI?", "În partea de oprire a funcției `lifespan`: le anulezi, apoi `await asyncio.gather(*background, return_exceptions=True)`."
LEAD = "Corect: task-ul poate dispărea înainte să termine, iar o excepție a lui nu ajunge la nimeni."
FIX = '''background = set()

t = asyncio.create_task(
    send_alert(e))
background.add(t)
t.add_done_callback(
    background.discard)'''
G["aio-08"] = {
 "B": '<p class="xp-lead">' + md(LEAD) + "</p>"
  + band(1, "Ideea")
  + sec("Ce problemă apare", p("La fiecare login suspect, handler-ul trimite o alertă „în fundal”, cu `asyncio.create_task(send_alert(e))`, ca utilizatorul să nu aștepte. Ce întoarce `create_task` nu e păstrat nicăieri. În teste merge. În producție, din când în când, o alertă nu pleacă, iar la locul apelului nu apare nicio eroare."))
  + sec("Analogie", p("Un dispecer trimite un curier cu un plic, dar îl notează doar cu creionul, pe un bilețel (referința slabă a buclei). La curățenia de seară (GC) se aruncă bilețelele care nu sunt trecute și în registru (o referință a ta, de pildă un `set`), iar curierul e scos din tură la jumătatea drumului. Dacă se rătăcește (o excepție), n-are cui să raporteze."), "gs-an")
  + band(2, "Cum funcționează")
  + sec("Cuvintele de care ai nevoie", voc([
      ("buclă (event loop)", "codul care rulează task-urile pe rând, într-un singur thread"),
      ("task", "o corutină pusă de buclă pe lista ei de lucru; `create_task` îl creează și îl întoarce"),
      ("referință", "o variabilă sau o colecție care „ține” un obiect; cât există una, obiectul nu e șters"),
      ("referință slabă", "o referință care nu ține obiectul în viață"),
      ("GC (garbage collector)", "partea din Python care șterge obiectele la care nu mai ține nimic")]))
  + sec("Pas cu pas", steps([
      "`create_task` pune corutina pe buclă și întoarce imediat un `Task`.",
      "Bucla ține task-ul doar printr-o referință slabă.",
      "Dacă nu păstrezi ce întoarce `create_task`, nimic nu mai ține task-ul în viață.",
      "GC îl poate șterge oricând, chiar înainte să termine.",
      "Dacă task-ul aruncă și nimeni nu face `await` pe el, excepția nu ajunge la nimeni. Apare doar un warning, „Task exception was never retrieved”, când task-ul e șters.",
      "Reparația: îl ții într-un `set` și îl scoți de acolo când termină, sau folosești `TaskGroup`, care ține referințe care țin în viață."]))
  + sec("Exemplu", p("Modelul din documentație:") + code(FIX))
  + band(3, "Ca să nu greșești")
  + why(O, GR, 1) + alts(O, GR, 1)
  + sec("Nu confunda", ul([
      "`create_task` nu așteaptă un `await` ca să pornească: corutina e deja programată. `await t` doar așteaptă rezultatul.",
      "„În fundal” nu înseamnă alt thread: task-ul rulează pe același thread, al buclei.",
      "Referința păstrată nu te salvează la oprirea procesului: task-urile din fundal se opresc odată cu el."], "gs-conf"))
  + sec("Unde l-ai văzut deja", p("Pentru lucru care nu are voie să se piardă, ca o alertă de securitate, locul potrivit e o coadă durabilă: RabbitMQ sau Celery, pe care le-ai folosit deja. Nici `BackgroundTasks` din FastAPI nu supraviețuiește unei reporniri."))
  + sec("La interviu", p(INTV), "intv") + ver(VQ, VA)
  + sec("Citește mai departe", '<ul class="gs-read"><li><a href="https://docs.python.org/3/library/asyncio-task.html#creating-tasks">Python docs: Creating Tasks</a></li></ul>'),
 "C": '<p class="xp-lead">' + md(LEAD) + "</p>" + why(O, GR, 1)
  + sec("Problema", p("Trimiți o alertă „în fundal” cu `create_task` și nu păstrezi ce întoarce. Din când în când alerta nu pleacă, iar la locul apelului nu apare nicio eroare."))
  + sec("Trei cuvinte", voc([
      ("task", "corutina pusă de buclă pe lista ei de lucru"),
      ("referință slabă", "o referință care nu ține obiectul în viață"),
      ("GC", "partea din Python care șterge obiectele la care nu mai ține nimic")]))
  + sec("Cum merge", steps([
      "Bucla ține task-ul doar printr-o referință slabă.",
      "Dacă tu nu-l păstrezi, GC îl poate șterge înainte să termine.",
      "O excepție pe care n-o așteaptă nimeni apare doar ca warning, când task-ul e șters.",
      "Reparația: un `set` plus `add_done_callback(set.discard)`, sau `TaskGroup`."]))
  + alts(O, GR, 1)
  + sec("La interviu", fold("Cum o spui", p(INTV)), "intv") + ver(VQ, VA),
}

FORMS = [("A", "Actuala", "răspunsul întâi, câmpurile de azi"),
         ("B", "Pionier complet", "trei benzi; varianta ta abia în banda 3"),
         ("C", "Pionier compact", "varianta ta imediat; 3 cuvinte, 4 pași")]
QS = ["oop-04", "aio-08"]
ids = [q + "-" + f for q in QS for f, _, _ in FORMS]

sections = []
for qi, q in enumerate(QS):
    cap = CAP[q]
    for fi, (f, name, note) in enumerate(FORMS):
        sid = q + "-" + f
        main = cap["main"] if f == "A" else cap["main"].replace(cap["xp"], '<div class="xp">' + G[q][f] + "</div>")
        assert f == "A" or main != cap["main"], "nu am găsit .xp în " + q
        prev_f, next_f = FORMS[(fi - 1) % 3][0], FORMS[(fi + 1) % 3][0]
        other = QS[(qi + 1) % 2] + "-" + f
        bar = ('<div class="pbar"><a class="pa" href="#' + q + "-" + prev_f + '" data-k="prev">◀</a>'
               '<div class="pl"><b>' + f + " · " + name + '</b><span>' + note + "</span></div>"
               '<a class="pa" href="#' + q + "-" + next_f + '" data-k="next">▶</a>'
               '<a class="pq" href="#' + other + '">' + QS[(qi + 1) % 2].upper() + " ⇄</a></div>")
        sections.append('<section class="v" id="' + sid + '">' + cap["header"] + main + bar + "</section>")

page = """<!doctype html>
<!-- PROTOTIP, de aruncat: trei forme ale explicației (A actuala, B pionier complet, C pionier compact) pentru oop-04 și aio-08,
     pe ecranul real de după un răspuns greșit (varianta B), capturat din dist/pregatire-onapsis.html. Comutare: #<grilă>-<formă>. -->
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prototip explicații</title><style>""" + CAP["_css"] + """
.v{display:none} .v:target{display:block} body:not(:has(.v:target)) .v:first-of-type{display:block}
.v main{padding-bottom:120px}
.pbar{position:fixed;left:50%;transform:translateX(-50%);bottom:14px;z-index:99;display:flex;align-items:center;gap:6px;
  background:#111;color:#fff;border-radius:999px;padding:6px 8px;box-shadow:0 6px 20px rgba(0,0,0,.35);font:13px/1.2 system-ui,sans-serif;width:max-content;max-width:calc(100vw - 16px)}
.pbar a{color:#fff;text-decoration:none}
.pa{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:#333;font-size:14px}
.pl{display:flex;flex-direction:column;align-items:center;min-width:150px;text-align:center}
.pl span{font-size:11px;opacity:.75}
.pq{margin-left:2px;padding:8px 10px;border-radius:999px;background:#ffd84d;color:#111 !important;font-weight:600;font-size:12px}
@media (prefers-color-scheme: dark){.pbar{background:#f4f4f4;color:#111}.pbar a{color:#111}.pa{background:#ddd}}
</style></head><body>""" + "".join(sections) + """
<script>
document.addEventListener("keydown", e => {
  const s = document.querySelector(".v:target") || document.querySelector(".v");
  const a = s && s.querySelector('[data-k="' + (e.key === "ArrowLeft" ? "prev" : e.key === "ArrowRight" ? "next" : "") + '"]');
  if (a) { location.hash = a.getAttribute("href"); window.scrollTo(0, 0); }
});
window.addEventListener("hashchange", () => window.scrollTo(0, 0));
</script></body></html>"""
(HERE / "index.html").write_text(page)
print("index.html", len(page) // 1024, "KB;", ", ".join(ids))
