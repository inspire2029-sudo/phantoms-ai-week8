# Demo Video Script — 3 to 5 minutes

## قبل التسجيل
- شغّل Ollama وتأكد إن النموذج موجود.
- نفّذ `python indexing.py` ثم شغّل FastAPI.
- فعّل Workflow في n8n.
- جهّز نافذة n8n وسجل التذاكر `escalated_tickets.jsonl`.
- استخدم رابط Production Webhook الظاهر في n8n بعد تفعيل الـWorkflow.

## السيناريو المقترح (حوالي 4 دقائق)

### 0:00–0:35 | تعريف سريع
"ده Docker Support RAG. قاعدة المعرفة فيها 10 ملفات مبنية على توثيق Docker الرسمي. السؤال بيدخل من Webhook، والتطبيق بيسترجع الدليل من ChromaDB، وبعدها يقرر يجاوب أو يحوّل السؤال لفريق الدعم."

### 0:35–1:25 | سؤال معروف — answered
ابعت:
`How do I keep database data after removing a container?`
المتوقع: يشرح named volumes ويعرض ملف المصدر ورابط Docker Docs. وضّح إن الإجابة لازم تكون مربوطة بالمصدر، مش مجرد نص من النموذج.

### 1:25–2:15 | سؤال خارج المعرفة — escalation
ابعت:
`How much does Docker Business cost per seat in Egypt?`
المفروض النظام ما يخترعش سعرًا؛ يرجع not_found، والـWorkflow يضيف تذكرة في escalated_tickets.jsonl ويرد برسالة تحويل للبشر. اعرض السجل بعد وصوله.

### 2:15–3:10 | سؤال صعب/غامض
ابعت:
`My app is unreachable from my laptop. What should I check?`
اعرض المصادر المرتبطة بنشر المنافذ، واشرح إن السؤال محتاج تحديد هل المشكلة host port ولا container port ولا network؛ لو الدليل المسترجع مش كافي، الأولوية للتصعيد بدل التخمين.

### 3:10–4:00 | التقييم والحدود
اعرض Golden Dataset وملفات CSV الناتجة من التقييم بعد تشغيلها. اشرح نتيجة baseline مقابل candidate بالأرقام الحقيقية التي سجلها السكريبت فقط. اختم بحدود النظام: نطاق معرفة محدود، اعتماد على نموذج محلي، وتسجيل تصعيد محلي وليس نظام تذاكر إنتاجيًا.

## بعد التسجيل
ارفع الفيديو كرابط غير مدرج (Unlisted) أو حسب تعليمات التسليم، ثم أضف الرابط في README وSUBMISSION.md. لا تضع رابطًا وهميًا.
