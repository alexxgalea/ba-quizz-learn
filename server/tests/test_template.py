"""Șablonul SAM: ce nu se poate verifica fără cont AWS se verifică în text."""
import re
from pathlib import Path

import pytest
import yaml

from conftest import PWA_ORIGIN

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "template.yaml").read_text(encoding="utf-8")


class _Loader(yaml.SafeLoader):
    pass


def _tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return {suffix: loader.construct_scalar(node)}
    if isinstance(node, yaml.SequenceNode):
        return {suffix: loader.construct_sequence(node, deep=True)}
    return {suffix: loader.construct_mapping(node, deep=True)}


_Loader.add_multi_constructor("!", _tag)
T = yaml.load(TEXT, Loader=_Loader)
RES = T["Resources"]
FN = RES["ServerFunction"]["Properties"]
TABLE = RES["EventsTable"]["Properties"]


def test_cors_is_on_the_function_url_for_the_pwa_origin_only():
    url = FN["FunctionUrlConfig"]
    assert url["AuthType"] == "NONE"  # secretul se verifică în aplicație
    cors = url["Cors"]
    assert cors["AllowOrigins"] == [{"Ref": "PwaOrigin"}]
    assert T["Parameters"]["PwaOrigin"]["Default"] == PWA_ORIGIN
    assert "*" not in str(cors["AllowOrigins"])
    assert set(cors["AllowMethods"]) == {"GET", "POST"}
    assert set(cors["AllowHeaders"]) == {"authorization", "content-type"}


def test_pwa_origin_pattern_rejects_wildcards_paths_and_http():
    pattern = re.compile(T["Parameters"]["PwaOrigin"]["AllowedPattern"])
    assert pattern.match(PWA_ORIGIN)
    for bad in ("*", "https://*.github.io", PWA_ORIGIN + "/ba-quizz-learn/app", "http://alexxgalea.github.io", ""):
        assert not pattern.match(bad), bad


def test_secret_is_a_noecho_parameter_not_a_literal():
    p = T["Parameters"]["AppSecret"]
    assert p["NoEcho"] is True and p["MinLength"] >= 32 and "Default" not in p
    assert FN["Environment"]["Variables"]["APP_SECRET"] == {"Ref": "AppSecret"}
    assert "SecretsManager" not in TEXT  # costă bani; secretul stă în variabila de mediu


def test_table_is_provisioned_standard_within_free_limits():
    assert TABLE["BillingMode"] == "PROVISIONED"
    assert TABLE["TableClass"] == "STANDARD"
    params = T["Parameters"]
    assert params["ReadCapacity"]["Default"] <= 25 and params["WriteCapacity"]["Default"] <= 25
    assert params["ReadCapacity"]["MaxValue"] <= 25 and params["WriteCapacity"]["MaxValue"] <= 25
    keys = {k["AttributeName"]: k["KeyType"] for k in TABLE["KeySchema"]}
    assert keys == {"pk": "HASH", "sk": "RANGE"}
    assert RES["EventsTable"]["DeletionPolicy"] == "Retain"  # datele lui Alex


def test_function_runs_fastapi_through_lambda_web_adapter():
    assert FN["Runtime"] == "python3.14" and FN["Handler"] == "run.sh"
    env = FN["Environment"]["Variables"]
    assert env["AWS_LAMBDA_EXEC_WRAPPER"] == "/opt/bootstrap"
    assert "LambdaAdapterLayer" in TEXT
    run_sh = (ROOT / "run.sh").read_text()
    assert "--factory" in run_sh and "ba_server.main:create_app" in run_sh


def test_iam_is_limited_to_the_table():
    stmt = FN["Policies"][0]["Statement"][0]
    assert stmt["Resource"] == {"GetAtt": "EventsTable.Arn"}
    assert not any(a.endswith(("*", "DeleteItem", "Scan")) for a in stmt["Action"])


def test_no_secrets_committed():
    for path in list(ROOT.rglob("*.py")) + [ROOT / "template.yaml", ROOT / "deploy.sh", ROOT / "README.md"]:
        if {".build", ".venv", "venv", "site-packages", "node_modules"} & set(path.parts) or path.name == "conftest.py":
            continue
        body = path.read_text(encoding="utf-8")
        assert not re.search(r"AKIA[0-9A-Z]{16}", body), path
        assert not re.search(r"AIza[0-9A-Za-z_-]{35}", body), path
        assert not re.search(r"sk-[0-9a-f]{32}", body), path


def test_ai_keys_are_noecho_parameters_and_the_function_waits_for_two_models():
    params = T["Parameters"]
    env = FN["Environment"]["Variables"]
    for param, var in (("GeminiApiKey", "GEMINI_API_KEY"), ("DeepseekApiKey", "DEEPSEEK_API_KEY")):
        assert params[param]["NoEcho"] is True and params[param]["Default"] == ""
        assert env[var] == {"Ref": param}
    assert env["AI_DAILY_CAP"] == {"Ref": "AiDailyCap"}
    assert FN["Timeout"] >= 2 * 20 + 10  # două modele a câte AI_TIMEOUT_S (20 s) și puțină rezervă
    # Contorul zilnic folosește UpdateItem pe tabel: permisiunea există deja.
    assert "dynamodb:UpdateItem" in FN["Policies"][0]["Statement"][0]["Action"]


def test_purge_has_the_dynamodb_actions_it_needs():
    actions = FN["Policies"][0]["Statement"][0]["Action"]
    assert "dynamodb:BatchWriteItem" in actions and "dynamodb:DeleteItem" not in actions  # batch delete se autorizează prin BatchWriteItem
    assert set(FN["FunctionUrlConfig"]["Cors"]["AllowMethods"]) == {"GET", "POST"}  # purge e POST: CORS nu se lărgește


def test_iam_covers_every_operation_the_store_uses():
    """Moto nu verifică IAM, așa că un tip de operație adăugat în cod fără permisiune ar pica doar pe AWS real
    (500 AccessDenied la POST /events). Fiecare tip de acțiune dintr-o tranzacție cere permisiunea lui."""
    code = (ROOT / "ba_server" / "dynamo.py").read_text(encoding="utf-8")
    actions = set(FN["Policies"][0]["Statement"][0]["Action"])
    needs = {
        '"ConditionCheck"': "dynamodb:ConditionCheckItem",
        '"Put"': "dynamodb:PutItem",
        '"Update"': "dynamodb:UpdateItem",
        ".get_item(": "dynamodb:GetItem",
        ".put_item(": "dynamodb:PutItem",
        ".update_item(": "dynamodb:UpdateItem",
        ".delete_item(": "dynamodb:DeleteItem",
        ".query(": "dynamodb:Query",
        ".batch_writer(": "dynamodb:BatchWriteItem",
        ".batch_write_item(": "dynamodb:BatchWriteItem",
        ".batch_get_item(": "dynamodb:BatchGetItem",
    }
    for marker, action in needs.items():
        if marker in code:
            assert action in actions, f"{marker} din dynamo.py cere {action} în politica funcției"


def test_accounts_are_a_noecho_parameter_with_an_empty_default():
    # ADR 0006: conturile celorlalți (cu secretele lor) vin la lansare din server/.accounts.json.
    p = T["Parameters"]["Accounts"]
    assert p["NoEcho"] is True and p["Default"] == "[]"
    assert FN["Environment"]["Variables"]["ACCOUNTS"] == {"Ref": "Accounts"}


def test_deploy_reads_and_validates_the_accounts_file():
    deploy = (ROOT / "deploy.sh").read_text(encoding="utf-8")
    assert ".accounts.json" in deploy and "python3 -m ba_server.accounts" in deploy
    assert "Accounts=" in deploy
    gitignore = (ROOT.parent / ".gitignore").read_text(encoding="utf-8")
    assert "server/.accounts.json" in gitignore.splitlines()


DELIVERY_PARAMS = {
    "TelegramBotToken": "TELEGRAM_BOT_TOKEN",
    "TelegramWebhookSecret": "TELEGRAM_WEBHOOK_SECRET",
    "TelegramChatId": "TELEGRAM_CHAT_ID",
    "DeliverySecret": "DELIVERY_SECRET",
    "DeliveryGithubToken": "DELIVERY_GITHUB_TOKEN",  # tichetul 08
}


def test_delivery_secrets_are_noecho_parameters_with_empty_defaults_and_bounded_length():
    # Livrarea zilnică de grile (tichetul 07): tokenul botului, secretul webhook-ului, id-ul chat-ului, secretul livrării.
    env = FN["Environment"]["Variables"]
    for param, var in DELIVERY_PARAMS.items():
        p = T["Parameters"][param]
        assert p["NoEcho"] is True and p["Default"] == "" and p["MaxLength"] <= 100
        assert env[var] == {"Ref": param}
        assert re.compile(p["AllowedPattern"]).match("")  # golul e permis (livrare oprită)


def test_delivery_parameters_fit_the_4kb_environment_limit_next_to_the_accounts():
    # Limita Lambda: toate variabilele de mediu la un loc, 4 KB. Conturile pot lua 3000; cele cinci noi au MaxLength,
    # iar restul (secretul lui Alex, cheile AI, numele variabilelor) sunt de câteva sute de caractere.
    new = sum(T["Parameters"][p]["MaxLength"] for p in DELIVERY_PARAMS)
    assert new <= 300
    names = sum(len(k) for k in FN["Environment"]["Variables"])
    typical_others = 64 + 64 + 64 + 40  # APP_SECRET, cele două chei AI, valorile scurte (tabel, cifre, căi)
    assert T["Parameters"]["Accounts"]["MaxLength"] + new + names + typical_others <= 4096


def test_cors_stays_get_and_post_because_the_switch_is_a_post():
    assert set(FN["FunctionUrlConfig"]["Cors"]["AllowMethods"]) == {"GET", "POST"}


def test_deploy_asks_for_the_delivery_variables_all_or_none_and_registers_the_webhook():
    deploy = (ROOT / "deploy.sh").read_text(encoding="utf-8")
    for param, var in DELIVERY_PARAMS.items():
        assert f'"{param}=${var}"' in deploy, param
    assert "python3 -m ba_server.telegram check" in deploy
    assert "python3 -m ba_server.telegram register" in deploy
    # webhook-ul se înregistrează după lansare, cu adresa funcției, nu înainte
    assert deploy.index("sam deploy") < deploy.index("ba_server.telegram register")


# -- Ceasul livrării (ADR 0008)

TICK = RES["TickFunction"]


def test_the_clock_is_a_separate_function_without_a_public_address():
    p = TICK["Properties"]
    assert TICK["Condition"] == "HasRoutine" and RES["TickLogGroup"]["Condition"] == "HasRoutine"
    assert p["Handler"] == "ba_server.tick.handler" and p["CodeUri"] == FN["CodeUri"] and p["Runtime"] == FN["Runtime"]
    assert "FunctionUrlConfig" not in p and "Layers" not in p  # fără adresă publică și fără Lambda Web Adapter
    assert "AWS_LAMBDA_EXEC_WRAPPER" not in p["Environment"]["Variables"]
    import importlib

    assert callable(importlib.import_module("ba_server.tick").handler)


def test_the_clock_runs_daily_at_11_40_bucharest_time_with_few_retries():
    ev = TICK["Properties"]["Events"]["Daily"]
    assert ev["Type"] == "ScheduleV2"
    props = ev["Properties"]
    assert props["ScheduleExpression"] == "cron(40 11 * * ? *)"
    assert props["ScheduleExpressionTimezone"] == "Europe/Bucharest"
    assert props["RetryPolicy"]["MaximumRetryAttempts"] <= 3


def test_the_clock_gets_only_the_variables_it_needs():
    env = TICK["Properties"]["Environment"]["Variables"]
    assert set(env) == {"TABLE_NAME", "USER_PK", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ROUTINE_FIRE_URL", "ROUTINE_TOKEN"}
    assert env["ROUTINE_FIRE_URL"] == {"Ref": "RoutineFireUrl"} and env["ROUTINE_TOKEN"] == {"Ref": "RoutineToken"}
    assert env["USER_PK"] == FN["Environment"]["Variables"]["USER_PK"]


def test_the_clock_iam_is_the_table_only_without_deletes_or_scans():
    stmt = TICK["Properties"]["Policies"][0]["Statement"][0]
    assert stmt["Resource"] == {"GetAtt": "EventsTable.Arn"}
    assert set(stmt["Action"]) == {"dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"}


def test_routine_parameters_are_noecho_empty_by_default_and_match_the_server_checks():
    from ba_server.config import ROUTINE_FIRE_URL_RE, ROUTINE_TOKEN_RE

    url = "https://api.anthropic.com/v1/claude_code/routines/trig_01FAKEforTESTSonly0123/fire"
    tok = "sk-ant-oat01-FAKE_routine_token_for_tests_only_0123456789"
    for param, good, server_re in (("RoutineFireUrl", url, ROUTINE_FIRE_URL_RE), ("RoutineToken", tok, ROUTINE_TOKEN_RE)):
        p = T["Parameters"][param]
        assert p["NoEcho"] is True and p["Default"] == ""
        pattern = re.compile(p["AllowedPattern"])
        assert pattern.match("") and pattern.match(good) and server_re.match(good)
        assert len(good) <= p["MaxLength"]
    assert not re.compile(T["Parameters"]["RoutineFireUrl"]["AllowedPattern"]).match(url.replace("api.anthropic.com", "evil.example"))


def test_deploy_asks_for_the_clock_variables_both_or_none_after_the_delivery_ones():
    deploy = (ROOT / "deploy.sh").read_text(encoding="utf-8")
    assert '"RoutineFireUrl=$ROUTINE_FIRE_URL" "RoutineToken=$ROUTINE_TOKEN"' in deploy
    assert "python3 -m ba_server.tick check" in deploy
    assert deploy.index("ROUTINE_SET") > deploy.index("DLV_SET=0")
    assert deploy.index("ba_server.tick check") < deploy.index("\nsam deploy")
