"""Setările serverului, citite din variabilele de mediu ale funcției.

Nimic secret nu stă în repo: secretul vine din `APP_SECRET`, pus la lansare
(vezi `deploy.sh`). Ruterele noi (AI, jeton Jarvis) își adaugă aici câmpurile
lor, de exemplu cheile Gemini și DeepSeek.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field

from .accounts import SECRET_RE, Account, AccountsError, parse_accounts

log = logging.getLogger("ba_server.config")

# Contul principal (Alex): numele, adresarea și profilul din prompturile AI (ADR 0006).
# Profilul e cel care stătea înainte în client (`IV_PROFILE`, src/app.js).
MAIN_NAME = "Alex"
MAIN_PROFILE = "dezvoltator cu experiență în Django/DRF, React, Elasticsearch, Docker Swarm, Keycloak, Celery și computer vision"


# Telegram acceptă ca secret de webhook doar A-Z a-z 0-9 _ - (1–256, vezi core.telegram.org/bots/api › setWebhook);
# cerem 16+ ca să nu se ghicească. Id-ul chat-ului e un număr întreg, negativ la grupuri. Tokenul botului arată ca `<cifre>:<35 de caractere>`.
WEBHOOK_SECRET_RE = re.compile(r"^[A-Za-z0-9_-]{16,256}$")
CHAT_ID_RE = re.compile(r"^-?[0-9]{1,19}$")
BOT_TOKEN_RE = re.compile(r"^[0-9]{3,20}:[A-Za-z0-9_-]{20,100}$")
# Tokenul GitHub al livrării (fine-grained `github_pat_…` ~93 de caractere, clasic `ghp_…` 40): litere, cifre și `_`.
GITHUB_TOKEN_RE = re.compile(r"^[A-Za-z0-9_]{20,100}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,39}/[A-Za-z0-9_.-]{1,100}$")
DEFAULT_REPO = "alexxgalea/ba-quizz-learn"  # repo public: nu e secret
# Ceasul livrării (ADR 0008): adresa „Fire URL” a taskului de pe claude.ai (API trigger) și tokenul lui per task
# (`sk-ant-oat01-…`, generat în claude.ai/code/routines; code.claude.com/docs/en/routines și
# platform.claude.com/docs/en/api/claude-code/routines-fire, citite pe 2026-12-21). Doar gazda Anthropic, doar https.
ROUTINE_FIRE_URL_RE = re.compile(r"^https://api\.anthropic\.com/v1/claude_code/routines/trig_[A-Za-z0-9]{10,40}/fire$")
ROUTINE_TOKEN_RE = re.compile(r"^sk-ant-[a-z0-9]{2,10}-[A-Za-z0-9_-]{30,250}$")


def _valid(name: str, raw: str, pattern: re.Pattern[str]) -> str:
    """Valoarea fără spații la capete, dacă are forma cerută; altfel "" și o eroare în jurnal (fără valoare)."""
    value = raw.strip()
    if value and not pattern.match(value):
        log.error("%s ignorat: nu are forma cerută", name)
        return ""
    return value


def _int(raw: str | None, default: int) -> int:
    try:
        return int(raw) if raw not in (None, "") else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # Secretul lung al lui Alex (contul principal). Gol = doar conturile din `ACCOUNTS` intră.
    app_secret: str = field(default="", repr=False)
    # Tabelul DynamoDB și partiția (un utilizator; ușa spre mai mulți rămâne deschisă).
    table_name: str = "ba-events"
    user_pk: str = "u#alex"
    # Doar pentru dezvoltare locală: originea permisă de aplicația însăși.
    # În AWS, CORS e configurat o singură dată, pe adresa funcției (template.yaml).
    local_cors_origin: str = ""
    # Chei pentru /ai (tichetul 06) și /live-token (tichetul 08). Sunt variabile de mediu ale funcției; fără
    # cheie, rutele care o cer răspund 503 (/live-token) sau sar sursa (/ai). `repr=False`: o cheie nu ajunge într-un jurnal.
    gemini_api_key: str = field(default="", repr=False)
    deepseek_api_key: str = field(default="", repr=False)
    # Numele modelelor: verificate pe 2026-11-11 (research/platforma-facts.md, secțiunea 5).
    gemini_model: str = "gemini-3.5-flash-lite"
    deepseek_model: str = "deepseek-flash"
    # Plafonul zilnic de cereri la /ai (ziua UTC) și mărimea maximă a promptului
    # (system + user, în caractere): un secret scăpat nu trebuie să coste.
    ai_daily_cap: int = 300
    ai_max_prompt_chars: int = 60_000
    # Pe fiecare model; două modele la rând încap în timpul funcției (template.yaml).
    ai_timeout_s: float = 20.0
    # Livrarea zilnică de grile (grile-zilnice, tichetul 07; ADR 0007). Toate sunt secrete sau identificatoare personale:
    # `repr=False`, nu intră în jurnale. Lipsa oricăreia închide partea ei: fără `telegram_webhook_secret` sau `telegram_chat_id`
    # webhook-ul refuză tot; fără `telegram_bot_token` comenzile merg, dar serverul nu trimite nimic în Telegram;
    # fără `delivery_secret` jobul nu are acces (comutatorul rămâne citibil și scriibil de contul lui Alex).
    telegram_bot_token: str = field(default="", repr=False)
    telegram_webhook_secret: str = field(default="", repr=False)
    telegram_chat_id: str = field(default="", repr=False)
    delivery_secret: str = field(default="", repr=False)
    # Lotul în Telegram (tichetul 08): tokenul GitHub (`DELIVERY_GITHUB_TOKEN`, drept doar pe acest repo: conținut și PR-uri)
    # șterge fișierele unui item respins și face merge sau închide PR-ul. Fără el, serverul refuză lotul (503).
    github_token: str = field(default="", repr=False)
    github_repo: str = DEFAULT_REPO
    # Ceasul livrării (ADR 0008): le citește doar funcția ceasului (`tick.py`); fără amândouă, ceasul nu pornește nimic.
    routine_fire_url: str = field(default="", repr=False)
    routine_token: str = field(default="", repr=False)
    # Celelalte conturi (ADR 0006), din `ACCOUNTS`; `repr=False`: au secrete.
    extra_accounts: tuple[Account, ...] = field(default=(), repr=False)

    @property
    def accounts(self) -> tuple[Account, ...]:
        """Toate conturile: întâi cel principal (din `APP_SECRET`, dacă e setat), apoi celelalte."""
        main = ()
        if self.app_secret:
            aid = self.user_pk.removeprefix("u#")
            main = (Account(aid, self.app_secret, MAIN_NAME, "m", MAIN_PROFILE, self.user_pk),)
        return main + self.extra_accounts

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        e = os.environ if env is None else env
        user_pk = e.get("USER_PK", cls.user_pk)
        app_secret = e.get("APP_SECRET", "")
        try:
            extra = parse_accounts(
                e.get("ACCOUNTS"),
                reserved_ids={user_pk.removeprefix("u#")},
                reserved_secrets={app_secret} if app_secret else set(),
            )
        except AccountsError as err:
            # Un fișier de conturi stricat nu are voie să-l blocheze pe Alex: doar celelalte conturi lipsesc.
            log.error("ACCOUNTS ignorat: %s", err)
            extra = ()
        delivery_secret = _valid("DELIVERY_SECRET", e.get("DELIVERY_SECRET", ""), SECRET_RE)
        # Secretul jobului nu poate fi și secretul unui cont: ar face din job un cont (și din cont un job).
        if delivery_secret and delivery_secret in {app_secret, *(a.secret for a in extra)}:
            log.error("DELIVERY_SECRET ignorat: seamănă cu secretul unui cont")
            delivery_secret = ""
        return cls(
            telegram_bot_token=_valid("TELEGRAM_BOT_TOKEN", e.get("TELEGRAM_BOT_TOKEN", ""), BOT_TOKEN_RE),
            telegram_webhook_secret=_valid("TELEGRAM_WEBHOOK_SECRET", e.get("TELEGRAM_WEBHOOK_SECRET", ""), WEBHOOK_SECRET_RE),
            telegram_chat_id=_valid("TELEGRAM_CHAT_ID", e.get("TELEGRAM_CHAT_ID", ""), CHAT_ID_RE),
            delivery_secret=delivery_secret,
            github_token=_valid("DELIVERY_GITHUB_TOKEN", e.get("DELIVERY_GITHUB_TOKEN", ""), GITHUB_TOKEN_RE),
            github_repo=_valid("GITHUB_REPO", e.get("GITHUB_REPO", ""), REPO_RE) or DEFAULT_REPO,
            routine_fire_url=_valid("ROUTINE_FIRE_URL", e.get("ROUTINE_FIRE_URL", ""), ROUTINE_FIRE_URL_RE),
            routine_token=_valid("ROUTINE_TOKEN", e.get("ROUTINE_TOKEN", ""), ROUTINE_TOKEN_RE),
            extra_accounts=extra,
            app_secret=app_secret,
            table_name=e.get("TABLE_NAME", cls.table_name),
            user_pk=user_pk,
            local_cors_origin=e.get("LOCAL_CORS_ORIGIN", ""),
            gemini_api_key=e.get("GEMINI_API_KEY", ""),
            deepseek_api_key=e.get("DEEPSEEK_API_KEY", ""),
            gemini_model=e.get("GEMINI_MODEL") or cls.gemini_model,
            deepseek_model=e.get("DEEPSEEK_MODEL") or cls.deepseek_model,
            ai_daily_cap=_int(e.get("AI_DAILY_CAP"), cls.ai_daily_cap),
            ai_max_prompt_chars=_int(e.get("AI_MAX_PROMPT_CHARS"), cls.ai_max_prompt_chars),
            ai_timeout_s=float(e.get("AI_TIMEOUT_S") or cls.ai_timeout_s),
        )
