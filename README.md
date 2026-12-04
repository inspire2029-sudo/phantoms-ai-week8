# PHANTOMS AI — Week 8

تسليمات الأسبوع التامن

## Week 8 deliverables

### Day 1 — تحويل الـ RAG لتطبيق قابل للاستخدام

- [W8D1 — ملف التسليم الكامل](W8D1/W8D1_Submission.md)
- [W8D1 — خطوات التشغيل والتوثيق](W8D1/README.md)
- [FastAPI Backend](W8D1/app.py)
- [واجهة المستخدم](W8D1/static/index.html)
- [فصل الـ Indexing](W8D1/indexing.py)
- [اختبارات الـ API](W8D1/tests/test_app.py)

التطبيق بيستقبل السؤال من واجهة بسيطة ويرجع الإجابة والمصادر وحالة النتيجة من خلال `POST /ask`. تجهيز المستند وتخزينه منفصل عن تشغيل الأسئلة.

### Day 2 — ربط تطبيق RAG بـ n8n

- [W8D2 — ملف التسليم](W8D2/W8D2.md)
- [W8D2 — التشغيل والاختبارات](W8D2/README.md)
- [n8n Workflow JSON](W8D2/phantoms-rag-n8n.json)
- [اختبار Webhook باستخدام curl](W8D2/test_webhook.sh)
- [سجل التنفيذ الفعلي ونتائج التحقق](W8D2/EXECUTION_LOG.md)
- [سجل أوامر الطرفية ودليل إعادة التشغيل والتسليم](W8D2/TERMINAL_SESSION.md)

الـWorkflow بيستقبل السؤال من Webhook، يرسله إلى API بتاع W8D1، ويرجع الإجابة والمصادر أو يسجل الأسئلة غير المجابة في ملف JSONL محلي. فشل الاتصال بالـAPI بيرجع HTTP 502. سجل التنفيذ بيفصل بين النتائج اللي اتأكدنا منها والحالات اللي لسه محتاجة اختبار.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

راجع ملف W8D1/README.md لتجهيز المستند وتشغيل التطبيق في أربع خطوات.
