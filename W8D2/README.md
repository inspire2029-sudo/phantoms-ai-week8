# W8D2 — ربط تطبيق RAG بـ n8n

## فكرة التاسك

في W8D1 حولت الـRAG إلى API باستخدام FastAPI. في W8D2 استخدمت n8n كطبقة Workflow تستقبل سؤال من Webhook، تبعته إلى `POST /ask`، وبعدها تتصرف حسب قيمة `status` اللي راجعة من التطبيق.

## مكونات الـWorkflow

| Node | وظيفته |
|---|---|
| Webhook | يستقبل طلب POST فيه `question` |
| HTTP Request | يبعت السؤال إلى `http://127.0.0.1:8000/ask` |
| IF | يختبر هل `status` تساوي `answered` |
| Respond - Answered | يرجع الإجابة والمصادر للسائل |
| Prepare not_found log | يجهز السؤال والوقت والنتيجة كسطر JSONL |
| Append question to local log | يضيف السؤال إلى ملف متابعة محلي |
| Respond - Review queued | يرجع رسالة `هنراجع سؤالك` |
| Respond - Logging unavailable | يوضح إن الرد اتجهز لكن التسجيل المحلي فشل |
| Respond - RAG unavailable | يرجع HTTP 502 برسالة واضحة لو API مش متاح |

## رسم الـWorkflow

```mermaid
flowchart TD
    A[Webhook POST question] --> B[HTTP Request: W8D1 /ask]
    B -->|HTTP error| E[Respond 502: RAG unavailable]
    B --> C{status == answered?}
    C -->|Yes| D[Respond with answer + sources]
    C -->|No: not_found| F[Prepare JSONL record]
    F --> G[Append to not_found_questions.jsonl]
    G -->|Saved| H[Respond: هنراجع سؤالك]
    F -->|Log error| I[Respond: logging unavailable]
    G -->|Write error| I
```

## تشغيل n8n محليًا على Fedora

التطبيق وn8n لازم يشتغلوا على نفس الجهاز لأن الـWorkflow بيستخدم `127.0.0.1`.

### 1. التأكد من Node.js

الإصدار المدعوم لتثبيت n8n عن طريق npm هو Node.js من `20.19` لحد `24.x`.

```bash
node --version
npm --version
```

### 2. تشغيل n8n

للتجربة المحلية من غير تثبيت دائم:

```bash
cd ~/Projects/phantoms-ai-week8
N8N_RESTRICT_FILE_ACCESS_TO="/home/aya_hassan/Projects/phantoms-ai-week8/n8n-data" npx n8n
```

افتح:

`http://localhost:5678`

من المهم تشغيل n8n بنفس متغير السماح لمجلد `n8n-data` لأن n8n 2.x بيقيّد افتراضيًا وصول عقد الملفات للمسارات المحلية. راجع [التوثيق الرسمي لعقدة الملفات](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.readwritefile/).

### 3. تجهيز ملف تسجيل الأسئلة

من جذر المستودع:

```bash
mkdir -p n8n-data
```

ملف الأسئلة اللي التطبيق مش بيعرف يجاوبها هيتعمل تلقائيًا هنا:

`n8n-data/not_found_questions.jsonl`

الـWorkflow الحالي بيستخدم المسار المحلي التالي:

`/home/aya_hassan/Projects/phantoms-ai-week8/n8n-data/not_found_questions.jsonl`

لو مكان المستودع مختلف، عدّل `File Path and Name` في Node باسم `Append question to local log` قبل التفعيل.

### 4. تشغيل Ollama

```bash
sudo systemctl start ollama
ollama list
curl -i --max-time 5 http://127.0.0.1:11434/api/tags
```

تأكد إن النموذج `qwen2.5:3b` ظاهر. التطبيق مضبوط افتراضيًا على `http://127.0.0.1:11434/api/chat`.

### 5. تشغيل تطبيق W8D1

في Terminal منفصل، من جذر المستودع:

```bash
cd ~/Projects/phantoms-ai-week8
.venv/bin/uvicorn W8D1.app:app --host 127.0.0.1 --port 8000
```

اختبر جاهزية التطبيق:

```bash
curl -i http://127.0.0.1:8000/health
```

### 6. استيراد الـWorkflow

1. من n8n افتح قائمة Workflows.
2. اختار Import from File.
3. استورد `W8D2/phantoms-rag-n8n.json`.
4. راجع مسار ملف التسجيل في Node الخاصة بالـlogging.
5. احفظ الـWorkflow.

رابط الـWebhook بعد النشر:

`http://127.0.0.1:5678/webhook/phantoms-rag-question`

## شكل الطلب والرد

الطلب اللي n8n بيستقبله:

```json
{
  "question": "ما الطبقات الوظيفية العشر للمنظومة؟"
}
```

### مسار answered

n8n بيرجع نفس بيانات الـAPI الأساسية:

```json
{
  "status": "answered",
  "answer": "نص الإجابة المسترجعة من التقرير",
  "sources": [
    {
      "file": "اسم الملف",
      "page": 8
    }
  ]
}
```

### مسار not_found

n8n بيسجل السؤال في ملف JSONL ويرجع:

```json
{
  "status": "not_found",
  "message": "هنراجع سؤالك",
  "logged": true
}
```

كل سطر في ملف التسجيل بيمثل سؤال مستقل ومعاه الوقت والحالة والإجابة والمصادر.

### لو تطبيق RAG مش متاح

لو HTTP Request فشل، الـWorkflow بيرجع HTTP 502 برسالة واضحة:

```json
{
  "status": "error",
  "message": "تطبيق RAG غير متاح حاليًا. تأكدي إنه شغال على localhost:8000 ثم حاولي تاني."
}
```

## الاختبارات الخمسة

بعد إصلاح مسارات التنفيذ والتأكد من أن كل مسار بيرجع جسم استجابة صحيح، انشر الـWorkflow ثم نفّذ:

```bash
bash W8D2/test_webhook.sh
```

| # | السؤال | الحالة المتوقعة | الرد المتوقع |
|---:|---|---|---|
| 1 | ما الطبقات الوظيفية العشر للمنظومة؟ | answered | الإجابة والمصادر |
| 2 | ماذا يحدث عند فقدان الاتصال؟ | answered | الإجابة والمصادر |
| 3 | ما مقاييس الأداء المذكورة في التقرير؟ | answered | الإجابة والمصادر |
| 4 | ما عاصمة اليابان؟ | not_found | هنراجع سؤالك، ويتسجل السؤال |
| 5 | اكتب وصفة كيكة الشوكولاتة. | not_found | هنراجع سؤالك، ويتسجل السؤال |

**ملاحظة:** الجدول يحدد الحالات المتوقعة، وليس نتائج تشغيل. سجل النتائج الفعلية في [EXECUTION_LOG.md](EXECUTION_LOG.md).

## نتائج التنفيذ الفعلية

- [سجل التنفيذ والاختبارات التي تم التحقق منها](EXECUTION_LOG.md)
- [سجل أوامر الطرفية وخطوات إعادة التشغيل والتسليم](TERMINAL_SESSION.md)

السجل يوضح بصدق الاختبارات الناجحة، والطلب الذي وصل إلى Webhook لكن لم يرجع جسم استجابة، والاختبارات التي لم تُعتمد بعد.

## اختبار تعطل التطبيق

بعد التأكد من أن الـWorkflow شغال، أوقف تطبيق FastAPI مؤقتًا وابعث طلبًا جديدًا إلى Production Webhook. المتوقع إن n8n يرجع HTTP 502 برسالة إن تطبيق RAG غير متاح. بعد الاختبار شغّل التطبيق تاني.

## المخرجات والملفات

- `phantoms-rag-n8n.json`: ملف تصدير الـWorkflow، من غير Credentials أو API Keys.
- `README.md`: شرح التشغيل والرسم وجدول الاختبارات.
- `W8D2.md`: ملخص تصميم الـWorkflow.
- `test_webhook.sh`: إرسال حالات الاختبار الخمسة باستخدام curl.
- `EXECUTION_LOG.md`: النتائج الفعلية وحالة التحقق.
- `TERMINAL_SESSION.md`: أوامر التشغيل والفحص وخطوات التسليم.
- `n8n-data/not_found_questions.jsonl`: سجل محلي للأسئلة غير المجابة، ولا يتم رفعه للمستودع.

## المراجع الرسمية

- [n8n — Try it out](https://docs.n8n.io/try-it-out/)
- [n8n — Webhook node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)
- [n8n — HTTP Request node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)
- [n8n — Respond to Webhook](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook/)
- [n8n — Read/Write Files from Disk](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.readwritefile/)
