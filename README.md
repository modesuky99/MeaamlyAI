# AI Agent - OpenCode Big Pickle 🥒

موقع ذكاء اصطناعي متكامل مع **OpenCode** وموديل **Big Pickle** المجاني عبر Zen API.

## الميزات
- 🤖 محادثة مع AI (موديل Big Pickle)
- 🥒 تكامل مع OpenCode Zen API
- ✨ أنيميشن وخلفيات متحركة
- 🔐 نظام تسجيل دخول
- 💻 تنفيذ كود Python مباشر
- 📚 حفظ تاريخ المحادثات

## التشغيل

```bash
cd ai-website
python server/app.py
```

افتح `http://localhost:5000`

## بيانات الدخول
| البريد | كلمة المرور |
|--------|------------|
| admin@ai.com | admin123 |
| user@ai.com | user123 |

## API Endpoints
- `POST /api/login` - تسجيل الدخول
- `POST /api/chat` - المحادثة مع AI
- `POST /api/chat/reset` - إعادة تعيين المحادثة
- `POST /api/execute` - تنفيذ كود
- `GET /api/status` - حالة السيرفر
- `GET /api/history` - تاريخ المحادثات
