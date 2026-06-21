# نشر meaamly AI على PythonAnywhere

## 1. أنشئ حساب على PythonAnywhere
سجل حساب مجاني على https://www.pythonanywhere.com/

## 2. ارفع الملفات
في PythonAnywhere:
- **Files** tab → `ai-website/` مجلد جديد
- ارفع كل الملفات باستخدام **Upload files**
- تأكد من رفع: `server/`, `templates/`, `static/`, `wsgi.py`, `requirements.txt`

أو استخدم Git من Bash Console:
```bash
git clone <رابط المستودع>
```

## 3. جدول المحتويات النهائي للمشروع
```
/home/yourusername/ai-website/
├── .env              ← إنشئ هذا الملف (للإعدادات السرية)
├── wsgi.py           ← Point PythonAnywhere لهذا الملف
├── requirements.txt
├── server/
│   ├── app.py        ← التطبيق الرئيسي
│   └── database.py   ← قاعدة البيانات
├── templates/
│   ├── index.html
│   └── sw.js
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── uploads/
```

## 4. أنشئ ملف `.env`
من **Files** tab، أنشئ ملف `ai-website/.env` بالمحتوى:

```
ADMIN_EMAIL=mohamed@ai.com
ADMIN_PASSWORD=admin123
ADMIN_NAME=المدير
FLASK_SECRET_KEY=my-secret-key-123456789
OPENROUTER_API_KEY=
```

## 5. افتح Bash Console وشغل
```bash
cd ai-website
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 6. ضبط Web App
من **Web** tab:
- **Add a new web app** → **Manual configuration** → **Python 3.12**
- في **Code**:
  - Source code: `/home/yourusername/ai-website`
  - WSGI config file: `/var/www/yourusername_pythonanywhere_com_wsgi.py`
- عدل ملف WSGI (افتحه من Files tab) واستبدل محتواه بـ:

```python
import sys, os
path = '/home/yourusername/ai-website'
if path not in sys.path:
    sys.path.append(path)
from wsgi import application
```

- **Virtualenv**: `/home/yourusername/ai-website/venv`
- **Static files**: `/static/` → `/home/yourusername/ai-website/static/`

## 7. شغّل الموقع
اضغط **Reload** ⏫

موقعك هيكون على:
```
https://yourusername.pythonanywhere.com
```

## 8. تسجيل الدخول
- إيميل: `mohamed@ai.com`
- باسوورد: `admin123`
- غير كلمة السر فوراً من **الإعدادات** ⚙️

## ملاحظات الأمان
- الباقة المجانية تدعم `.env` الملفات (خلافاً للمتغيرات البيئية GUI)
- غير كلمة سر `admin123` فور أول تسجيل دخول
- الـ `SECRET_KEY` يحمي session كوكيز المستخدمين

## مشاكل وحلول
- **500 Internal Server Error**: شوف error log من **Web** tab
- **Database locked**: احذف `server/meaamly_ai.db` وخليها تنشأ من جديد
- **CSS/JS مش شغالة**: تأكد من مسار Static files في Web tab
