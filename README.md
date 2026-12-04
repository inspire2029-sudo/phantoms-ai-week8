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

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

راجع ملف W8D1/README.md لتجهيز المستند وتشغيل التطبيق في أربع خطوات.
