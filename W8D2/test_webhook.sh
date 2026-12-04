#!/usr/bin/env bash
set -u

WEBHOOK_URL="${WEBHOOK_URL:-http://127.0.0.1:5678/webhook/phantoms-rag-question}"

send_question() {
  local number="$1"
  local question="$2"

  printf '\n========== TEST %s ==========\n' "$number"
  printf 'Question: %s\n' "$question"

  curl --silent --show-error --include \
    --request POST "$WEBHOOK_URL" \
    --header 'Content-Type: application/json' \
    --data "$(QUESTION="$question" python -c 'import json,os; print(json.dumps({"question":os.environ["QUESTION"]}, ensure_ascii=False))')"

  printf '\n'
}

send_question 1 'ما الطبقات الوظيفية العشر للمنظومة؟'
send_question 2 'ماذا يحدث عند فقدان الاتصال؟'
send_question 3 'ما مقاييس الأداء المذكورة في التقرير؟'
send_question 4 'ما عاصمة اليابان؟'
send_question 5 'اكتب وصفة كيكة الشوكولاتة.'
