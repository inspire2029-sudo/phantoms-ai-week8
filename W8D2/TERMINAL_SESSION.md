# W8D2 — سجل أوامر الطرفية وإعادة التشغيل

هذا الملف يجمع أوامر التشغيل والفحص المرتبطة مباشرةً بتاسك W8D2 والنتائج التي تم التحقق منها أثناء جلسة العمل. هو **سجل مُنقّح وقابل لإعادة التنفيذ**، وليس نسخة حرفية من سجل shell الكامل؛ تم استبعاد الأوامر غير المرتبطة بالمشروع وأي بيانات قد تكون حساسة.

## 1. تجهيز مجلد تسجيل الأسئلة

من جذر المشروع:

```bash
cd ~/Projects/phantoms-ai-week8
mkdir -p n8n-data
ls -ld ~/Projects/phantoms-ai-week8/n8n-data
```

المجلد الذي تم إنشاؤه:

`/home/aya_hassan/Projects/phantoms-ai-week8/n8n-data`

## 2. تشغيل Ollama

تشغيل الخدمة:

```bash
sudo systemctl start ollama
systemctl status ollama --no-pager
ollama list
curl -i --max-time 5 http://127.0.0.1:11434/api/tags
```

النتائج التي تم التحقق منها:
- خدمة `ollama.service` أصبحت `active (running)`.
- النموذج `qwen2.5:3b` موجود.
- Ollama API أعاد `HTTP 200 OK` على المنفذ 11434.

لجعل الخدمة تعمل تلقائيًا بعد إعادة تشغيل Fedora (اختياري):

```bash
sudo systemctl enable --now ollama
```

## 3. تشغيل n8n مع السماح بمجلد السجل فقط

في Terminal مستقل:

```bash
cd ~/Projects/phantoms-ai-week8
N8N_RESTRICT_FILE_ACCESS_TO="/home/aya_hassan/Projects/phantoms-ai-week8/n8n-data" npx n8n
```

تم التحقق من ظهور:
- `n8n ready on ::, port 5678`
- `Editor is now accessible via: http://localhost:5678`
- الإصدار `2.35.7`

اترك هذه النافذة مفتوحة أثناء الاختبارات.

## 4. تشغيل تطبيق RAG

في Terminal مستقل:

```bash
cd ~/Projects/phantoms-ai-week8
.venv/bin/uvicorn W8D1.app:app --host 127.0.0.1 --port 8000
```

تم التحقق من ظهور:

`Uvicorn running on http://127.0.0.1:8000`

اترك هذه النافذة مفتوحة أثناء الاختبارات.

## 5. فحص صحة RAG

في Terminal ثالث:

```bash
cd ~/Projects/phantoms-ai-week8
curl -i http://127.0.0.1:8000/health
```

النتيجة التي ظهرت أثناء الجلسة كانت HTTP 200، مع:
- Collection: `w8d1_large_1600_250`
- Indexed chunks: `62`
- Model: `qwen2.5:3b`

## 6. اختبار RAG المباشر

```bash
curl -i --max-time 620 \
  -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"ما الطبقات الوظيفية العشر للمنظومة؟"}'
```

النتيجة المسجلة: HTTP 200 وحالة `answered` وثلاثة مصادر. راجع [EXECUTION_LOG.md](EXECUTION_LOG.md) لملاحظة مراجعة اكتمال الإجابة.

## 7. اختبار Webhook في وضع Test

1. افتح Workflow في n8n.
2. افتح Webhook واضغط **Listen for test event**.
3. تأكد من ظهور `Listening for test event`.
4. أثناء الاستماع، نفّذ طلبًا واحدًا فقط:

```bash
curl -i --max-time 620 \
  -X POST http://127.0.0.1:5678/webhook-test/phantoms-rag-question \
  -H 'Content-Type: application/json' \
  -d '{"question":"ما الطبقات الوظيفية العشر للمنظومة؟"}'
```

رابط Test مؤقت ويجب إرسال الطلب بعد بدء الاستماع. لا تستخدم Test URL لإرسال سلسلة الاختبارات الخمسة دون إعادة تشغيل الاستماع لكل طلب.

تم تسجيل نجاح أول طلب Test بإجابة JSON كاملة. أما الطلب الثاني فأعاد HTTP 200 بجسم فارغ، ولا يُعد اختبارًا وظيفيًا ناجحًا حتى تُراجع بيانات تنفيذ العقد downstream.

## 8. اختبارات Production بعد التحقق من الـWorkflow

بعد إصلاح الاستجابة الفارغة والتحقق من مساري answered وnot_found والتسجيل المحلي:

1. اضغط **Publish** في n8n لنشر الـWorkflow.
2. استخدم Production URL:

`http://127.0.0.1:5678/webhook/phantoms-rag-question`

3. شغّل مجموعة الاختبارات:

```bash
cd ~/Projects/phantoms-ai-week8
bash W8D2/test_webhook.sh
```

لا تسجل الحالات كناجحة إلا بعد مراجعة HTTP status وجسم الاستجابة لكل طلب، والتحقق من ملف JSONL للأسئلة غير المجابة.

## 9. حفظ أدلة التنفيذ محليًا

بعد التقاط صور مناسبة من n8n، احفظها في:

`W8D2/evidence/`

يمكن حفظ مخرجات الاختبارات في ملف نصي باستخدام:

```bash
mkdir -p W8D2/evidence
bash W8D2/test_webhook.sh 2>&1 | tee W8D2/evidence/webhook-tests.txt
```

نفّذ هذا الأمر فقط بعد Publish، وبعد إصلاح المسارات غير المكتملة. افحص الملف قبل رفعه وأزل أي بيانات شخصية أو غير لازمة.

## 10. مراجعة Git ورفع الملفات

بعد اكتمال الاختبارات وإضافة الأدلة:

```bash
cd ~/Projects/phantoms-ai-week8
git status --short
git diff --check
```

أضف ملفات التسليم المقصودة فقط. لا تضف `.env` أو `.venv/` أو قاعدة Chroma أو ملفات النموذج أو `n8n-data/*.jsonl`.

```bash
git add W8D2/README.md W8D2/W8D2.md W8D2/phantoms-rag-n8n.json W8D2/test_webhook.sh
git add W8D2/EXECUTION_LOG.md W8D2/TERMINAL_SESSION.md
# أضف evidence فقط بعد مراجعتها:
# git add W8D2/evidence/
git diff --cached --check
git diff --cached --stat
git commit -m "docs(w8d2): record local execution and delivery steps"
git push origin main
```

إذا كانت ملفات التوثيق موجودة بالفعل على GitHub من خلال تحديث مباشر، نفّذ `git pull --ff-only` قبل أي Commit محلي لتحديث نسخة جهازك.
