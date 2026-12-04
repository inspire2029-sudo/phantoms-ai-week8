# W8D2 — ربط تطبيق RAG بـ n8n

## ملخص التنفيذ

أنا استخدمت n8n كطبقة أتمتة فوق تطبيق RAG اللي بنيته في W8D1. الـWorkflow بيستقبل سؤال عن طريق Webhook، ويبعت السؤال إلى FastAPI endpoint باسم POST /ask، وبعدها بيوجه التنفيذ حسب الحالة اللي رجعت من التطبيق.

الـWorkflow اتعمل واتنشر، واتراجعت إعدادات العقد الأساسية، واتشغلت البيئة محليًا على Fedora باستخدام n8n 2.35.7.

## مكونات الـWorkflow

| العقدة | دوري في التدفق |
|---|---|
| Webhook | استقبال POST فيه السؤال داخل question |
| HTTP Request | إرسال السؤال إلى http://127.0.0.1:8000/ask |
| IF | تحديد مسار التنفيذ حسب status |
| Respond Answered | إرجاع الإجابة والمصادر |
| Prepare not_found log | تجهيز سجل السؤال والوقت والحالة بصيغة JSONL |
| Append to local log | إضافة السجل إلى ملف الأسئلة غير المجابة |
| Respond Review queued | إرجاع رسالة متابعة عند not_found |
| Respond Logging unavailable | توضيح تعذر حفظ السجل المحلي |
| Respond RAG unavailable | إرجاع HTTP 502 عند فشل الاتصال بتطبيق RAG |

## تدفق البيانات

~~~mermaid
flowchart TD
    A[Webhook POST question] --> B[HTTP Request: W8D1 /ask]
    B -->|answered| C[Return answer and sources]
    B -->|not_found| D[Prepare JSONL record]
    D --> E[Append local log]
    E --> F[Return review response]
    B -->|request error| G[Return HTTP 502]
    D -->|logging error| H[Return logging unavailable]
~~~

## شكل الطلب والرد

الـWebhook بيستقبل:

~~~json
{
  "question": "ماذا يحدث عند فقدان الاتصال؟"
}
~~~

في حالة answered بيرجع الـWorkflow الإجابة والمصادر والحالة. في حالة not_found بيجهز سجلًا محليًا يحتوي على وقت الطلب والسؤال والحالة والإجابة والمصادر، وبعدها بيرجع رسالة هنراجع سؤالك. أما فشل الاتصال بتطبيق RAG فله استجابة HTTP 502 مستقلة.

ملف التسجيل المحلي هو n8n-data/not_found_questions.jsonl، والمجلد ده محلي ومش جزء من الملفات المرفوعة للمستودع.

## بيئة التشغيل المستخدمة

| المكوّن | القيمة |
|---|---|
| نظام التشغيل | Fedora |
| n8n | 2.35.7 |
| FastAPI | 127.0.0.1:8000 |
| n8n Editor | http://localhost:5678 |
| Ollama model | qwen2.5:3b |
| RAG collection | w8d1_large_1600_250 |

شغلت n8n مع تقييد الوصول للملفات على مجلد n8n-data، وشغلت FastAPI وOllama محليًا. الـWorkflow بيستخدم 127.0.0.1، وبالتالي التكامل الحالي مخصص لتشغيل الخدمات على نفس الجهاز.

## الاختبارات الفعلية

اختبرت خمس أسئلة بعد نشر الـWorkflow. النتائج اللي ظهرت أثناء التنفيذ كانت كالتالي:

| السؤال | استجابة Webhook | النتيجة الفعلية |
|---|---:|---|
| الطبقات الوظيفية العشر | HTTP 200 | answered، لكن الإجابة تضمنت 9 عناصر فقط |
| فقدان الاتصال | HTTP 200 | إجابة مع مصادر من الصفحات 44 و29 و15 |
| مقاييس الأداء | HTTP 202 | not_found مع logged: true رغم وجود معلومات ذات صلة في التقرير |
| عاصمة اليابان | HTTP 200 | النموذج أجاب «طوكيو» من معرفة عامة مع مصادر غير كافية |
| وصفة كيكة الشوكولاتة | HTTP 200 | النموذج أنشأ وصفة غير موجودة في التقرير |

النتائج دي بتثبت إن مسارات استقبال الطلب والاتصال والرد اشتغلت، لكنها كشفت مشكلة جودة مهمة: التطبيق ممكن يرجع إجابة غير مسندة من التقرير، وممكن يفشل في استرجاع دليل موجود. لذلك نجاح HTTP أو ظهور answered مش كفاية للحكم على صحة الإجابة.

اختبار المقاييس أظهر كمان إن مسار not_found وصل إلى التسجيل وأعاد logged: true. سجل النتائج التفصيلي موجود في [EXECUTION_LOG.md](EXECUTION_LOG.md)، وأدلة الاختبار النصية موجودة في مجلد [evidence](evidence/).

## الملفات المرتبطة

- [Workflow JSON](phantoms-rag-n8n.json)
- [ملخص التصميم](W8D2.md)
- [اختبار Webhook](test_webhook.sh)
- [سجل التنفيذ](EXECUTION_LOG.md)
- [سجل أوامر التشغيل](TERMINAL_SESSION.md)

## المراجع التقنية

- [n8n Webhook node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)
- [n8n HTTP Request node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)
- [n8n Respond to Webhook](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook/)
- [n8n Read/Write Files from Disk](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.readwritefile/)