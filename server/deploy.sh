#!/bin/bash
# Lansează serverul cu o singură comandă:  BA_SECRET=... ./deploy.sh   (sau: make deploy)
# Conturile celorlalți vin din server/.accounts.json (ADR 0006).
# Livrarea zilnică de grile (tichetele 07 și 08, ADR 0007): TELEGRAM_BOT_TOKEN (BotFather), TELEGRAM_WEBHOOK_SECRET și DELIVERY_SECRET
# (două secrete noi, `make secret`), TELEGRAM_CHAT_ID (id-ul chat-ului tău cu botul) și DELIVERY_GITHUB_TOKEN (token GitHub
# fine-grained, doar pe acest repo: Contents și Pull requests, citire și scriere), toate cinci la FIECARE lansare, ca
# secretele conturilor: un parametru lipsă golește variabila veche. Fără niciunul, serverul se lansează fără livrare (cu avertisment);
# cu doar unele, scriptul se oprește. La final înregistrează webhook-ul la Telegram.
# Ceasul livrării (ADR 0008): ROUTINE_FIRE_URL („Fire URL” al taskului de pe claude.ai) și ROUTINE_TOKEN (tokenul lui), amândouă
# la FIECARE lansare, ca restul: fără ele funcția ceasului se șterge și livrarea nu mai pornește singură. Cer livrarea configurată.
# Pentru /ai (tichetul 06) dai și GEMINI_API_KEY și/sau DEEPSEEK_API_KEY, la fiecare lansare:
# o cheie lipsă înlocuiește pe cea veche cu gol (sursa respectivă se sare).
# Cere AWS CLI configurat (aws configure) și SAM CLI. Nu scrie secretul nicăieri.
set -euo pipefail
cd "$(dirname "$0")"

if [ -z "${BA_SECRET:-}" ] || [ "${#BA_SECRET}" -lt 32 ]; then
  echo "Lipsește BA_SECRET (cel puțin 32 de caractere). Generează unul cu: make secret" >&2
  exit 1
fi
# Celelalte conturi (ADR 0006): server/.accounts.json, în afara repo-ului (vezi .accounts.example.json).
# Trebuie dat la FIECARE lansare: un parametru lipsă ar șterge conturile (datele rămân, dar secretele n-ar mai intra).
ACCOUNTS_FILE="${ACCOUNTS_FILE:-.accounts.json}"
if [ ! -f "$ACCOUNTS_FILE" ]; then
  echo "Lipsește $ACCOUNTS_FILE (conturile celorlalți). Dacă ești doar tu: echo '[]' > server/.accounts.json" >&2
  exit 1
fi
python3 -m ba_server.accounts "$ACCOUNTS_FILE" || exit 1
# În base64: `sam deploy --parameter-overrides` strică ghilimelele și spațiile din JSON.
ACCOUNTS_B64="$(python3 -c 'import base64,json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); print(base64.b64encode(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()).decode())' "$ACCOUNTS_FILE")"

# Livrarea zilnică: toate cinci sau niciuna.
DLV_SET=0
for v in TELEGRAM_BOT_TOKEN TELEGRAM_WEBHOOK_SECRET TELEGRAM_CHAT_ID DELIVERY_SECRET DELIVERY_GITHUB_TOKEN; do
  if [ -n "${!v:-}" ]; then DLV_SET=$((DLV_SET + 1)); fi
done
if [ "$DLV_SET" -eq 5 ]; then
  BA_SECRET="$BA_SECRET" ACCOUNTS_FILE="$ACCOUNTS_FILE" python3 -m ba_server.telegram check || exit 1
elif [ "$DLV_SET" -eq 0 ]; then
  echo "Atenție: fără TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID, DELIVERY_SECRET și DELIVERY_GITHUB_TOKEN, livrarea zilnică de grile rămâne oprită (fără bot)." >&2
else
  echo "Livrarea zilnică cere toate cinci: TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID, DELIVERY_SECRET, DELIVERY_GITHUB_TOKEN (ai dat $DLV_SET)." >&2
  exit 1
fi

# Ceasul livrării: amândouă sau niciuna, și doar cu livrarea configurată.
ROUTINE_SET=0
for v in ROUTINE_FIRE_URL ROUTINE_TOKEN; do
  if [ -n "${!v:-}" ]; then ROUTINE_SET=$((ROUTINE_SET + 1)); fi
done
if [ "$ROUTINE_SET" -eq 2 ]; then
  if [ "$DLV_SET" -ne 5 ]; then
    echo "Ceasul livrării (ROUTINE_FIRE_URL, ROUTINE_TOKEN) cere livrarea configurată (cele cinci variabile de mai sus)." >&2
    exit 1
  fi
  python3 -m ba_server.tick check || exit 1
elif [ "$ROUTINE_SET" -eq 0 ]; then
  if [ "$DLV_SET" -eq 5 ]; then
    echo "Atenție: fără ROUTINE_FIRE_URL și ROUTINE_TOKEN nu există ceasul livrării: taskul de pe claude.ai nu mai e pornit de server." >&2
  fi
else
  echo "Ceasul livrării cere amândouă: ROUTINE_FIRE_URL și ROUTINE_TOKEN." >&2
  exit 1
fi

command -v sam >/dev/null || { echo "Lipsește SAM CLI (https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)" >&2; exit 1; }

STACK="${STACK_NAME:-ba-server}"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-eu-central-1}}"
PWA_ORIGIN="${PWA_ORIGIN:-https://alexxgalea.github.io}"

# Pachetul: codul + dependențele pentru Linux x86_64, Python 3.14 (boto3 vine cu runtime-ul).
rm -rf .build
mkdir -p .build/app
pip install --quiet --upgrade --target .build/app \
  --platform manylinux2014_x86_64 --platform manylinux_2_28_x86_64 \
  --implementation cp --python-version 3.14 --only-binary=:all: \
  -r requirements.txt
cp -r ba_server run.sh .build/app/
chmod +x .build/app/run.sh
find .build/app -name '__pycache__' -type d -prune -exec rm -rf {} +

# SAM CLI refuză un parametru cu valoare goală (`Cheie=`): trimitem doar ce are valoare.
# Un parametru omis rămâne la valoarea implicită din șablon (gol pentru chei).
OVERRIDES=("AppSecret=$BA_SECRET" "Accounts=$ACCOUNTS_B64" "PwaOrigin=$PWA_ORIGIN" "AiDailyCap=${AI_DAILY_CAP:-300}")
if [ -n "${GEMINI_API_KEY:-}" ]; then OVERRIDES+=("GeminiApiKey=$GEMINI_API_KEY"); fi
if [ -n "${DEEPSEEK_API_KEY:-}" ]; then OVERRIDES+=("DeepseekApiKey=$DEEPSEEK_API_KEY"); fi
if [ "$DLV_SET" -eq 5 ]; then
  OVERRIDES+=("TelegramBotToken=$TELEGRAM_BOT_TOKEN" "TelegramWebhookSecret=$TELEGRAM_WEBHOOK_SECRET" "TelegramChatId=$TELEGRAM_CHAT_ID" "DeliverySecret=$DELIVERY_SECRET" "DeliveryGithubToken=$DELIVERY_GITHUB_TOKEN")
fi
if [ "$ROUTINE_SET" -eq 2 ]; then
  OVERRIDES+=("RoutineFireUrl=$ROUTINE_FIRE_URL" "RoutineToken=$ROUTINE_TOKEN")
fi

sam deploy \
  --template-file template.yaml \
  --stack-name "$STACK" \
  --region "$REGION" \
  --capabilities CAPABILITY_IAM \
  --resolve-s3 \
  --no-confirm-changeset \
  --no-fail-on-empty-changeset \
  --parameter-overrides "${OVERRIDES[@]}"

FUNCTION_URL="$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionUrl'].OutputValue" --output text)"
echo
echo "Adresa serverului:"
echo "$FUNCTION_URL"

# Webhook-ul Telegram: se (re)înregistrează la fiecare lansare cu secretul de acum (setWebhook e idempotent).
if [ "$DLV_SET" -eq 5 ]; then
  python3 -m ba_server.telegram register "$FUNCTION_URL"
fi
