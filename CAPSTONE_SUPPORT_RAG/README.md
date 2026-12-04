# Docker Support RAG — Capstone

## الفكرة
مساعد دعم فني مبني على توثيق Docker الرسمي. بيجاوب فقط لما يكون عنده دليل مسترجع، ويرجع المصادر. لو الدليل ناقص أو السؤال خارج قاعدة المعرفة، بيرجع not_found ويتحوّل السؤال إلى سجل متابعة بشرية عن طريق n8n. قاعدة المعرفة مكوّنة من 10 ملفات Markdown مبنية على صفحات عامة من Docker Docs، ومفيهاش مستندات داخلية.

## المعمارية
Webhook (n8n) → FastAPI /ask → ChromaDB retrieval → Ollama generation → قرار answered / not_found. مسار not_found يسجل تذكرة JSONL، وأخطاء الاتصال ترجع مسار خدمة غير متاحة.

## التشغيل في 4 خطوات
1. أنشئ البيئة: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` ثم انسخ `.env.example` إلى `.env`.
2. شغّل Ollama وتأكد إن النموذج المحدد في `.env` متاح، ثم نفّذ `python indexing.py`.
3. شغّل الـAPI: `uvicorn app:app --host 127.0.0.1 --port 8000`.
4. استورد `n8n/docker-support-workflow.json` في n8n، واضبط مجلد الملفات المسموح به ليشمل `/home/node/.n8n-files`، ثم فعّل الـWorkflow واختبر Webhook.

## API
POST /ask body: `{"question":"How do I persist data after replacing a container?"}`.
الرد إما `answered` مع answer وsources، أو `not_found` مع escalation=human. فشل الاسترجاع أو Ollama يرجع HTTP 503.

## Knowledge Base
10 ملفات في kb/. كل ملف يحمل رابط الصفحة الرسمية التي بُني عليها. المحتوى ملخص تعليمي محدود وليس نسخة كاملة من صفحات Docker.

## Evaluation
Golden Dataset: 20 سؤالًا موزعة 8 direct و4 multi_chunk و4 ambiguous و4 unanswerable. شغّل `python evaluate.py` بعد تشغيل Ollama والفهرسة. السكريبت يكتب checkpoint بعد كل سؤال في results/evaluation.csv، ثم summary.json. مقياس answer_correctness هنا فحص آلي محافظ لعبارات متوقعة من الـGolden Dataset، وليس حكمًا بشريًا أو LLM judge؛ لازم يتراجع يدويًا.

للمقارنة بنفس الأسئلة شغّل `bash run_experiments.sh`. السكريبت يبني baseline عند 1000/100 ثم candidate عند 700/100، ويحتفظ بملفات CSV وملخص مستقل لكل تجربة. لا تعتبر التغيير تحسينًا إلا بعد مقارنة الأرقام الناتجة ومراجعة الحالات التي تغيّرت.

| Configuration | Retrieval Hit Rate | Answer Correctness | Correct IDK Rate | Status |
|---|---:|---:|---:|---|
| Baseline 1000/100 | pending execution | pending execution | pending execution | Not run in this session |
| Candidate 700/100 | pending execution | pending execution | pending execution | Not run in this session |

## أسوأ 3 حالات
تُحدد بعد تشغيل التجربتين من ملفات CSV: أقل الحالات في retrieval_hit أو answer_correct، مع مراجعة السؤال والسياق والمصدر يدويًا. لا يصح اختلاق أمثلة فشل قبل التنفيذ.

## n8n workflow
الملف: `n8n/docker-support-workflow.json`. المسارات: answered → رد بالمصدر؛ not_found → تسجيل تذكرة بشرية؛ HTTP error → رد خدمة غير متاحة؛ وفشل التسجيل → رسالة توضح أن التسجيل الآلي تعذر. خريطة التدفق:

~~~mermaid
flowchart TD
 A[Ticket Webhook] --> B[FastAPI RAG]
 B -->|answered| C[Reply with answer + sources]
 B -->|not_found| D[Prepare ticket]
 D --> E[Append JSONL]
 E --> F[Confirm escalation]
 B -->|error| G[Service unavailable]
 E -->|write error| H[Escalation log failed]
~~~

## ملفات التسليم الإضافية
- [SUBMISSION.md](SUBMISSION.md): تقرير التسليم الفني.
- [DEMO_SCRIPT.md](DEMO_SCRIPT.md): سيناريو تسجيل الفيديو من 3 إلى 5 دقائق.
- [tests/](tests/): اختبارات الـDataset وقرارات الـAPI.

## حدود النظام
- قاعدة المعرفة تغطي أساسيات Docker المحددة في الملفات العشرة فقط.
- الاسترجاع الهجين الحالي بسيط ويحتاج تقييمًا على أسئلة واقعية أكثر.
- النموذج المحلي قد يتأخر أو يفشل؛ أخطاء الاتصال لا تتحول إلى إجابة افتراضية.
- قرار answered لا يعني صحة مضمونة؛ يلزم قياس الدقة ومراجعة المصادر.
- التسجيل الحالي ملف محلي وليس نظام تذاكر إنتاجيًا متعدد المستخدمين.
- لا يوجد تكامل فعلي مع CRM أو بريد العملاء.

## Demo video (3–5 minutes)
الفيديو لم يُسجّل بعد. استخدم [DEMO_SCRIPT.md](DEMO_SCRIPT.md)، ثم أضف رابط الفيديو بعد رفعه.

## Security
لا تضع مفاتيح API أو أسرارًا في المستودع. ملف .env مستبعد من Git، واستخدم .env.example للإعدادات غير السرية.
