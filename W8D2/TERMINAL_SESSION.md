# W8D2 — سجل جلسة التشغيل

الملف ده بيوثق أوامر التشغيل والفحص اللي استخدمتها أثناء تنفيذ W8D2 على Fedora، مع النتائج اللي ظهرت في الجلسة. هو سجل منظم للأوامر المهمة، مش نسخة حرفية من سجل الطرفية بالكامل.

## 1. مجلد تسجيل الأسئلة

أنشأت مجلد التسجيل المحلي بالأوامر دي:

~~~bash
cd ~/Projects/phantoms-ai-week8
mkdir -p n8n-data
ls -ld ~/Projects/phantoms-ai-week8/n8n-data
~~~

المسار الفعلي للمجلد:
 /home/aya_hassan/Projects/phantoms-ai-week8/n8n-data

## 2. تشغيل Ollama والتحقق منه

الأوامر المستخدمة:

~~~bash
sudo systemctl start ollama
systemctl status ollama --no-pager
ollama list
curl -i --max-time 5 http://127.0.0.1:11434/api/tags
~~~

النتائج اللي ظهرت:
- خدمة ollama.service أصبحت active (running).
- نموذج qwen2.5:3b ظهر في قائمة النماذج.
- Ollama API رجع HTTP 200 على المنفذ 11434.

أثناء جلسة الاختبار كانت الخدمة بتبدأ يدويًا. تفعيل التشغيل التلقائي بعد إعادة تشغيل الجهاز مرتبط بأمر systemctl enable --now ollama، وده إعداد منفصل عن نجاح التشغيل في الجلسة الحالية.

## 3. تشغيل n8n

شغلت n8n من داخل مجلد المشروع مع تقييد الوصول للملفات على مجلد التسجيل:

~~~bash
cd ~/Projects/phantoms-ai-week8
N8N_RESTRICT_FILE_ACCESS_TO="/home/aya_hassan/Projects/phantoms-ai-week8/n8n-data" npx n8n
~~~

النتائج المسجلة:
- n8n ready on ::, port 5678
- واجهة المحرر على http://localhost:5678
- الإصدار 2.35.7

## 4. تشغيل FastAPI

شغلت تطبيق RAG في نافذة طرفية مستقلة:

~~~bash
cd ~/Projects/phantoms-ai-week8
.venv/bin/uvicorn W8D1.app:app --host 127.0.0.1 --port 8000
~~~

Uvicorn أعلن تشغيل التطبيق على http://127.0.0.1:8000.

## 5. فحص صحة التطبيق

استخدمت:

~~~bash
curl -i http://127.0.0.1:8000/health
~~~

الرد المسجل كان HTTP 200، واحتوى على:
- Collection: w8d1_large_1600_250
- Indexed chunks: 62
- Model: qwen2.5:3b

## 6. اختبار API مباشر

استخدمت الطلب ده لاختبار سؤال الطبقات:

~~~bash
curl -i --max-time 620 \
  -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"ما الطبقات الوظيفية العشر للمنظومة؟"}'
~~~

الاستجابة المسجلة كانت HTTP 200 وحالة answered وثلاثة مصادر. مراجعة المحتوى أظهرت إن الإجابة تضمنت تسعة أسماء فقط بدل عشرة.

## 7. اختبار Webhook

عنوان Production Webhook بعد نشر الـWorkflow:
http://127.0.0.1:5678/webhook/phantoms-rag-question

استخدمت ملف الاختبار الموجود في المستودع لإرسال الأسئلة الخمسة. النتائج التفصيلية موجودة في [EXECUTION_LOG.md](EXECUTION_LOG.md)، وملف المخرجات النصية موجود في [evidence/webhook-tests-2026-12-04.txt](evidence/webhook-tests-2026-12-04.txt).

## 8. نتيجة جلسة التشغيل

خلال الجلسة، الخدمات المحلية اشتغلت، وفحص الصحة رجع HTTP 200، والـWorkflow المنشور استقبل طلبات الاختبار ورجع استجابات. الاختبارات وضحت كمان إن بعض الإجابات محتاجة تحسين من ناحية اكتمال المعلومات والالتزام بمحتوى التقرير.

الأوامر دي بتوثق البيئة اللي اشتغلت بالفعل؛ أما نتائج كل سؤال وتقييمها فموجودة في سجل التنفيذ بدل تكرارها هنا.

## 9. حدود الملفات المحلية

ملف .env، والبيئة الافتراضية .venv، وقاعدة Chroma، وسجل JSONL المحلي مش ضمن ملفات التسليم المرفوعة. اللي اتضاف للمستودع هو الكود والتوثيق وملفات Workflow وأدلة الاختبار النصية.