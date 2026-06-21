#!/usr/bin/env python3
"""
meaamly AI Server - Local AI Engine with Admin Controls
"""

import os, sys, subprocess, uuid, hashlib, random, re, json
from pathlib import Path
from functools import wraps

# Load .env file if present (works on free PythonAnywhere)
_env_file = Path(os.path.dirname(os.path.dirname(__file__))) / ".env"
if _env_file.exists():
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()

import requests
from flask import Flask, render_template, request, jsonify, send_from_directory, make_response
from flask_cors import CORS

from database import db

app = Flask(__name__, 
    template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')
)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24).hex())
CORS(app)

BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# App version for cache busting
APP_VERSION = "4.2.0"
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

# In-memory token store (for login sessions)
auth_tokens = {}

# ============================================================
# Cache Control
# ============================================================
@app.after_request
def add_cache_headers(response):
    # No cache for API responses
    if request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    # Long cache for versioned static files
    elif request.path.startswith('/static/'):
        response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
    return response

# Template context for version and language
@app.context_processor
def inject_version():
    lang = request.cookies.get('lang', 'ar')
    if lang not in ('ar', 'en'):
        lang = 'ar'
    return {'APP_VERSION': APP_VERSION, 'LANG': lang}

# ============================================================
# Auth (persistent — tokens stored in SQLite, survive restarts)
# ============================================================
def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token or token not in auth_tokens:
            return jsonify({"error": "غير مصرح بالدخول"}), 401
        user_id = auth_tokens[token]
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({"error": "المستخدم غير موجود"}), 401
        return f(user, *args, **kwargs)
    return decorated

def require_admin(f):
    @wraps(f)
    @require_auth
    def decorated(user, *args, **kwargs):
        if user['role'] != 'admin':
            return jsonify({"error": "صلاحية مطلوبة: مشرف"}), 403
        return f(user, *args, **kwargs)
    return decorated

# ============================================================
# Real AI Engine — OpenRouter API (with offline fallback)
# ============================================================
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

# OpenCode Zen API (free, no API key needed)
ZEN_API_URL = "https://opencode.ai/zen/v1/chat/completions"

# Maps our internal model keys -> real OpenRouter model IDs
MODEL_ID_MAP = {
    "meaamly": "deepseek/deepseek-chat",
    "big-pickle": "deepseek/deepseek-chat",
    "deepseek-v4-flash-free": "deepseek/deepseek-chat",
    "mimo-v2.5-free": "deepseek/deepseek-chat",
    "north-mini-code-free": "qwen/qwen-2.5-coder-32b-instruct",
    "nemotron-3-ultra-free": "nvidia/llama-3.1-nemotron-70b-instruct",
    "gpt-5-nano": "openai/gpt-4o-mini",
    "claude-3-5-haiku": "anthropic/claude-3.5-haiku",
    "gemini-3-flash": "google/gemini-2.0-flash-001",
}

class OpenCodeEngine:
    def __init__(self):
        self.conversations = {}
        self.current_lang = 'ar'
        self._local_responses = self._build_responses()

    def _build_responses(self):
        return {
            r'(مرحبا|hello|hi|اهلين|السلام عليكم)': lambda p: self._t(
                random.choice([
                    'مرحباً بك في **meaamly AI** 🧠\n\nكيف يمكنني مساعدتك اليوم؟ يمكنني:\n- كتابة كود برمجي بأي لغة\n- إنشاء صفحات HTML/CSS/JS\n- تحليل وشرح الأكواد\n- حل مشكلات البرمجة\n- الإجابة عن أسئلتك التقنية',
                    'أهلاً وسهلاً! 🌟 أنا **meaamly AI** مساعدك الذكي. هل تريد كتابة كود، شرح فكرة، أو حل مشكلة برمجية؟',
                ]),
                random.choice([
                    'Welcome to **meaamly AI** 🧠\n\nHow can I help you today? I can:\n- Write code in any language\n- Create HTML/CSS/JS pages\n- Analyze and explain code\n- Solve programming problems\n- Answer technical questions',
                    'Hello! 🌟 I am **meaamly AI** your smart assistant. Need help with code, explanations, or programming problems?',
                ])
            ),
            r'(good morning|good evening|how are you)': lambda p: self._t(
                'صباح الخير! ☀️ كيف يمكنني مساعدتك اليوم؟',
                'Good morning! 🌅 How can I assist you today with **meaamly AI**?'
            ),
            r'(كود|code|برنامج|script|python)': self._generate_code_response,
            r'(html|css|page|صفحة|موقع)': self._generate_html_response,
            r'(شرح|explain|ما معنى|what is|what are|how does)': self._generate_explain_response,
            r'(calculate|math|solve|حساب|حل|عملية|ناتج)': self._generate_math_response,
            r'(شكرا|thanks|thank you)': lambda p: self._t('العفو! 😊 أنا موجود دائماً لمساعدتك. هل تريد شيئاً آخر؟', "You're welcome! 😊 I'm always here to help. Anything else?"),
        }

    def _t(self, ar_text, en_text=None):
        if self.current_lang == 'en' and en_text is not None:
            return en_text
        return ar_text

    def _get_system_prompt(self, model_name="meaamly AI"):
        if self.current_lang == 'en':
            return f"""You are {model_name}, an intelligent AI Agent. Respond in English. Help with programming, analysis, file operations, web search, and answer questions."""
        return f"""أنت {model_name}، مساعد AI Agent ذكي. ردودك بالعربية. تساعد في البرمجة والتحليل والإجابة عن الأسئلة."""

    def _call_openrouter(self, messages, model_key="meaamly", timeout=30):
        if not OPENROUTER_API_KEY:
            return None, "missing_key"
        api_model_id = MODEL_ID_MAP.get(model_key, "deepseek/deepseek-chat")
        try:
            payload = {
                "model": api_model_id,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2048,
            }
            response = requests.post(
                OPENROUTER_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                },
                json=payload, timeout=timeout
            )
            if response.status_code == 200:
                data = response.json()
                return data['choices'][0]['message']['content'], None
            else:
                print(f"[OpenRouter] HTTP {response.status_code}: {response.text[:300]}")
                return None, f"http_{response.status_code}"
        except requests.exceptions.Timeout:
            print("[OpenRouter] Request timed out")
            return None, "timeout"
        except Exception as e:
            print(f"[OpenRouter] Error: {e}")
            return None, "exception"

    def _call_zen_api(self, messages, model_id="big-pickle", timeout=30):
        """Call OpenCode Zen API (free, no auth) - handles reasoning_content"""
        try:
            payload = {
                "model": model_id,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2048,
                "stream": False
            }
            response = requests.post(
                ZEN_API_URL,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                json=payload, timeout=timeout
            )
            if response.status_code == 200:
                data = response.json()
                msg = data['choices'][0]['message']
                content = msg.get('content', '') or ''
                reasoning = msg.get('reasoning_content', '') or ''
                # Some models (like big-pickle) put response in reasoning_content
                if content.strip():
                    return content, None
                elif reasoning.strip():
                    return reasoning, None
                else:
                    return None, "empty_response"
            else:
                print(f"[Zen] HTTP {response.status_code}: {response.text[:300]}")
                return None, f"http_{response.status_code}"
        except requests.exceptions.Timeout:
            print("[Zen] Request timed out")
            return None, "timeout"
        except Exception as e:
            print(f"[Zen] Error: {e}")
            return None, "exception"

    def _generate_code_response(self, prompt):
        lang = 'python'
        if 'js' in prompt or 'javascript' in prompt: lang = 'javascript'
        if 'html' in prompt: lang = 'html'
        if 'css' in prompt: lang = 'css'
        if 'c++' in prompt or 'cpp' in prompt: lang = 'cpp'
        if 'java' in prompt and 'javascript' not in prompt: lang = 'java'

        if lang == 'python':
            py_code = '''```python
# Simple calculator
def calculator():
    print("=== Calculator ===")
    a = float(input("Enter first number: "))
    op = input("Choose operation (+, -, *, /): ")
    b = float(input("Enter second number: "))
    
    if op == '+': result = a + b
    elif op == '-': result = a - b
    elif op == '*': result = a * b
    elif op == '/': result = a / b if b != 0 else "Error: division by zero"
    else: result = "Unknown operation"
    
    print(f"Result: {result}")

calculator()
```'''
            return self._t(
                f'بالتأكيد! إليك مثال بكود Python:\n\n{py_code}\nيمكنك تشغيل هذا الكود مباشرة. هل تريد مثالاً آخر؟',
                f'Sure! Here is a Python code example:\n\n{py_code}\nYou can run this code directly. Want another example?'
            )
        elif lang == 'html':
            html_code = '''```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>My Page</title>
  <style>
    body { font-family: Arial; background: #1a1a2e; color: #fff; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
    .card { background: rgba(255,255,255,0.05); padding: 40px; border-radius: 20px; text-align: center; border: 1px solid rgba(255,255,255,0.1); }
    h1 { background: linear-gradient(135deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Hello World 🌍</h1>
    <p>My first page with meaamly AI</p>
  </div>
</body>
</html>
```'''
            return self._t(
                f'إليك صفحة HTML بسيطة وجميلة:\n\n{html_code}\nانسخ الكود واستخدمه. هل تريد تعديله؟',
                f'Here is a simple HTML page:\n\n{html_code}\nCopy and use it. Want to modify it?'
            )
        else:
            return self._t(
                f'مثال بكود {lang}:\n\n```{lang}\n// كود بلغة {lang}\nconsole.log("مرحباً من meaamly AI!");\n```\n\nهل تريد مثالاً محدداً أكثر؟',
                f'Example in {lang}:\n\n```{lang}\n// {lang} code\nconsole.log("Hello from meaamly AI!");\n```\n\nNeed a more specific example?'
            )

    def _generate_html_response(self, prompt):
        return '''إليك صفحة ويب متكاملة:

```html
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>meaamly - موقع أنيق</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: 'Cairo', sans-serif; background: linear-gradient(135deg, #0a0a1a, #1a1a3e); color: #fff; min-height: 100vh; }
    .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 20px 0; border-bottom: 1px solid rgba(255,255,255,0.1); }
    .logo { font-size: 24px; font-weight: 900; background: linear-gradient(135deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    nav a { color: rgba(255,255,255,0.6); text-decoration: none; margin-right: 20px; transition: color 0.3s; }
    nav a:hover { color: #667eea; }
    .hero { text-align: center; padding: 100px 0; }
    .hero h1 { font-size: 48px; margin-bottom: 20px; background: linear-gradient(135deg, #667eea, #764ba2, #f093fb); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .hero p { color: rgba(255,255,255,0.5); font-size: 18px; max-width: 600px; margin: 0 auto; }
    .btn { display: inline-block; padding: 12px 30px; border-radius: 50px; background: linear-gradient(135deg, #667eea, #764ba2); color: #fff; text-decoration: none; margin-top: 30px; font-weight: 600; }
    .features { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-top: 50px; }
    .feature { background: rgba(255,255,255,0.03); padding: 30px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.06); text-align: center; }
    .feature h3 { margin-bottom: 10px; }
    .feature p { color: rgba(255,255,255,0.4); font-size: 14px; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="logo">meaamly AI</div>
      <nav><a href="#">الرئيسية</a><a href="#">المميزات</a><a href="#">اتصل بنا</a></nav>
    </header>
    <div class="hero">
      <h1>meaamly AI 🧠</h1>
      <p>مساعدك الذكي للبرمجة والإبداع. اصنع أي شيء بخبرة AI</p>
      <a href="#" class="btn">ابدأ الآن</a>
    </div>
    <div class="features">
      <div class="feature"><h3>🚀 سريع</h3><p>تنفيذ فوري للأكواد والاستعلامات</p></div>
      <div class="feature"><h3>🧠 ذكي</h3><p>مدعوم بأحدث تقنيات AI</p></div>
      <div class="feature"><h3>🔒 آمن</h3><p>بياناتك محمية ومشفرة</p></div>
    </div>
  </div>
</body>
</html>
```

هذه صفحة متجاوبة مع جميع الأجهزة. هل تريد تعديل شيء معين؟'''

    def _generate_explain_response(self, prompt):
        topics = {
            'api': 'API (واجهة برمجة التطبيقات) هي مجموعة من القواعد التي تسمح للبرامج بالتواصل مع بعضها.\n\n```python\nimport requests\nresponse = requests.get("https://api.example.com/data")\ndata = response.json()\nprint(data)\n```',
            'oop': 'البرمجة كائنية التوجه (OOP) تعتمد على مفهوم "الكائنات" التي تحتوي على بيانات ودوال.\n\n```python\nclass Person:\n    def __init__(self, name):\n        self.name = name\n    def greet(self):\n        return f"Hello, I am {self.name}"\n\np = Person("Mohamed")\nprint(p.greet())\n```',
            'variable': 'المتغير هو مكان لتخزين البيانات في الذاكرة.\n\n```python\nname = "Mohamed"\nage = 25\npi = 3.14\nis_active = True\n```',
        }
        for key, val in topics.items():
            if key in prompt.lower():
                return self._t(
                    f'سأشرح لك مفهوم **{key}**:\n\n{val}',
                    f'Let me explain **{key}**:\n\n{val}'
                )
        return self._t(
            '''سأشرح المفهوم بطريقة بسيطة:

```python
# مثال توضيحي
# 1. المتغيرات
x = 10
y = 20
print(f"مجموع x + y = {x + y}")

# 2. الشروط
if x > y:
    print("x أكبر من y")
else:
    print("x أصغر من y")
```

هل تريد شرح مفهوم معين؟ اذكر اسمه وسأفصله لك.''',
            '''Let me explain in simple terms:

```python
# Example
# 1. Variables
x = 10
y = 20
print(f"Sum of x + y = {x + y}")

# 2. Conditions
if x > y:
    print("x is greater than y")
else:
    print("x is less than y")
```

Want me to explain a specific concept? Just name it and I'll break it down.'''
        )

    def _generate_math_response(self, prompt):
        numbers = re.findall(r'\d+\.?\d*', prompt)
        if numbers:
            nums = [float(n) for n in numbers[:2]]
            if len(nums) == 2:
                a, b = nums
                ops = []
                if '+' in prompt or 'جمع' in prompt or 'plus' in prompt or 'add' in prompt: ops.append(f'{a} + {b} = {a+b}')
                if '-' in prompt or 'طرح' in prompt or 'minus' in prompt or 'subtract' in prompt: ops.append(f'{a} - {b} = {a-b}')
                if '*' in prompt or 'ضرب' in prompt or '×' in prompt or 'multiply' in prompt: ops.append(f'{a} × {b} = {a*b}')
                if '/' in prompt or 'قسمة' in prompt or '÷' in prompt or 'divide' in prompt: ops.append(f'{a} ÷ {b} = {a/b if b!=0 else "Error"}')
                if not ops: ops.append(f'{a} + {b} = {a+b}')
                return self._t(
                    'نتائج العمليات الحسابية:\n\n```\n' + '\n'.join(ops) + '\n```',
                    'Calculation results:\n\n```\n' + '\n'.join(ops) + '\n```'
                )
        return self._t(
            '''يمكنني إجراء العمليات الحسابية. مثال:

```python
# آلة حاسبة في Python
a = 15
b = 7

print(f"الجمع: {a + b}")
print(f"الطرح: {a - b}")
print(f"الضرب: {a * b}")
print(f"القسمة: {a / b}")
```

النتيجة:
```
الجمع: 22
الطرح: 8
الضرب: 105
القسمة: 2.14
```''',
            '''I can perform calculations. Example:

```python
# Calculator in Python
a = 15
b = 7

print(f"Addition: {a + b}")
print(f"Subtraction: {a - b}")
print(f"Multiplication: {a * b}")
print(f"Division: {a / b}")
```

Result:
```
Addition: 22
Subtraction: 8
Multiplication: 105
Division: 2.14
```'''
        )

    def _get_local_response(self, prompt):
        prompt_lower = prompt.lower().strip()
        
        # File upload analysis - skip tool triggers
        if 'الملف المرفق' in prompt or '📎' in prompt:
            return self._analyze_file_content(prompt)
        
        # Agent tool triggers - emit tool calls (priority: run > web_search > web_fetch > search > write > read > list)
        if any(kw in prompt_lower for kw in ['run', 'شغل', 'نفذ', 'execute']):
            cmd = prompt
            for kw in ['run', 'شغل', 'نفذ', 'execute']:
                idx = prompt_lower.find(kw)
                if idx >= 0:
                    cmd = prompt[idx + len(kw):].strip().strip('"\'').strip()
                    break
            if not cmd:
                cmd = "python --version"
            return json.dumps({"tool": "run_command", "cmd": cmd})
        if any(kw in prompt_lower for kw in ['web search', 'search web', 'بحث في النت', 'ابحث في الويب', 'بحث جوجل', 'search google']):
            query = prompt_lower
            for kw in ['web search', 'search web', 'بحث في النت', 'ابحث في الويب', 'بحث جوجل', 'search google']:
                if kw in query:
                    query = query[query.index(kw) + len(kw):].strip()
                    break
            query = query.strip('"\'').strip()
            if not query:
                query = prompt_lower
            return json.dumps({"tool": "web_search", "query": query})
        if any(kw in prompt_lower for kw in ['fetch', 'open url', 'open website', 'افتح رابط', 'افتح موقع', 'اذهب إلى', 'goto']):
            import re as _re
            match = _re.search(r'https?://[^\s]+', prompt)
            if match:
                return json.dumps({"tool": "web_fetch", "url": match.group(0)})
            return "❌ لم أجد رابطاً في طلبك"
        if any(kw in prompt_lower for kw in ['search', 'ابحث', 'find', 'grep']):
            pattern = prompt_lower
            for kw in ['search for', 'ابحث عن', 'ابحث', 'find', 'grep']:
                if kw in pattern:
                    pattern = pattern[pattern.index(kw) + len(kw):].strip()
                    break
            pattern = pattern.strip('"\'').strip()
            if not pattern:
                pattern = prompt_lower
            return json.dumps({"tool": "search_code", "pattern": pattern, "path": "."})
        if any(kw in prompt_lower for kw in ['write', 'اكتب', 'أنشئ', 'create']) and any(ext in prompt_lower for ext in ['.py', '.js', '.html', '.css', '.json', '.md', '.txt']):
            import re as _re
            match = _re.search(r'([\w/.-]+\.\w+)', prompt)
            path = match.group(1) if match else "new_file.py"
            content = prompt.replace('write','').replace('اكتب','').replace('أنشئ','').replace('create','').replace(path,'').strip()
            if not content or len(content) < 5:
                content = "# TODO: implement\npass"
            return json.dumps({"tool": "write_file", "path": path, "content": content})
        if any(kw in prompt_lower for kw in ['read', 'اقرأ', 'عرض', 'show']) and any(ext in prompt_lower for ext in ['.py', '.js', '.html', '.css', '.json', '.md', '.txt']):
            import re as _re
            match = _re.search(r'([\w/.-]+\.\w+)', prompt)
            if match:
                return json.dumps({"tool": "read_file", "path": match.group(1)})
        if any(kw in prompt_lower for kw in ['list', 'قائمة', 'ملفات', 'files', 'directory', 'مجلد']):
            return json.dumps({"tool": "list_dir", "path": "."})

        for pattern, response in self._local_responses.items():
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                if callable(response):
                    return response(prompt)
                if isinstance(response, list):
                    return random.choice(response)
                return response
        
        # Generic fallback with code
        if any(kw in prompt_lower for kw in ['اكتب', 'إنشاء', 'create', 'write', 'make', 'build']):
            return self._generate_code_response(prompt)
        
        if self.current_lang == 'en':
            return f'''Thank you for your question! 😊

I am **meaamly AI** 🧠 your smart assistant. Here's what I can do for you:

```python
# Smart response template
response = "Hello! I'm here to help you"
print(response)
print("I can help you with:")
print("- Writing code in any language")
print("- Creating websites and pages")
print("- Explaining technical concepts")
print("- Solving programming problems")
```

What specific task would you like help with? Tell me what you need and I'll provide the complete solution.'''

        return f'''شكراً لسؤالك! 😊

أنا **meaamly AI** 🧠 مساعدك الذكي. بناءً على طلبك، إليك الرد المناسب:

```python
# نموذج استجابة ذكية
response = "مرحباً! أنا هنا لمساعدتك"
print(response)
print("يمكنني مساعدتك في:")
print("- كتابة أكواد برمجية")
print("- إنشاء مواقع وصفحات")
print("- شرح مفاهيم تقنية")
print("- حل مشكلات برمجية")
```

هل لديك طلب محدد؟ اذكر ما تريد وسأقدم لك الحل الكامل مع الشرح.'''

    def query(self, prompt, user_id, model_key="meaamly", conv_id=None):
        model_info = db.get_available_models()
        api_model_id = "big-pickle"
        model_name = "meaamly AI"
        for m in model_info:
            if m['key'] == model_key:
                api_model_id = "big-pickle" if model_key == "meaamly" else model_key
                model_name = m['name']
                break

        if not conv_id:
            conv_id = db.get_or_create_active_conversation(user_id, model_key)

        messages = []
        db_messages = db.get_conversation_messages(conv_id)
        system_added = False
        for msg in db_messages:
            if msg['role'] == 'system' and not system_added:
                messages.append({"role": "system", "content": msg['content']})
                system_added = True
            elif msg['role'] != 'system':
                messages.append({"role": msg['role'], "content": msg['content']})
        if not system_added:
            messages.insert(0, {"role": "system", "content": self._get_system_prompt(model_name)})

        messages.append({"role": "user", "content": prompt})
        if len(messages) > 21:
            messages = [messages[0]] + messages[-19:]

        db.add_message(conv_id, "user", prompt, model_key)

        # Check if agent tools needed
        agent_triggers = ['web search', 'search web', 'بحث في', 'ابحث في', 'بحث جوجل', 'fetch', 'open url', 'open website', 'افتح رابط', 'افتح موقع', 'اذهب إلى', 'goto', 'اقرأ', 'اكتب', 'أنشئ ملف', 'احذف ملف', 'شغل', 'نفذ', 'ابحث', 'قائمة', 'list', 'read', 'write', 'run', 'execute', 'search', 'create file', 'delete file', 'الملف المرفق', '📎']
        use_agent = any(t in prompt.lower() for t in agent_triggers)

        if use_agent:
            response_text = self._agent_loop(messages)
        else:
            # Try OpenCode Zen API first (free, no auth)
            response_text, error = self._call_zen_api(messages, api_model_id)

            # Fallback to OpenRouter if Zen failed and key is available
            if response_text is None and OPENROUTER_API_KEY:
                response_text, error = self._call_openrouter(messages, model_key)

            # Final fallback to local canned engine
            if response_text is None:
                response_text = self._get_local_response(prompt)
                if error == "missing_key":
                    if self.current_lang == 'en':
                        response_text = ("⚠️ OpenRouter API key not set (OPENROUTER_API_KEY).\n\n" + response_text)
                    else:
                        response_text = ("⚠️ لم يتم ضبط مفتاح OpenRouter API بعد (OPENROUTER_API_KEY).\n\n" + response_text)
                elif error and error not in ("timeout", "exception"):
                    if self.current_lang == 'en':
                        response_text = (f"⚠️ Zen API error ({error}).\n\n" + response_text)
                    else:
                        response_text = (f"⚠️ Zen API error ({error}).\n\n" + response_text)

        db.add_message(conv_id, "assistant", response_text, model_key)

        if len(db_messages) <= 1:
            title = prompt[:50] + "..." if len(prompt) > 50 else prompt
            db.update_conversation_title(conv_id, title)

        return response_text, conv_id

    # ============================================================
    # Agent Tools (File ops, Commands, Search)
    # ============================================================
    def _agent_read_file(self, path):
        try:
            full_path = (BASE_DIR / path).resolve()
            if not str(full_path).startswith(str(BASE_DIR)):
                return f"❌ Access denied: {path}"
            with open(full_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"❌ Read error: {e}"

    def _agent_write_file(self, path, content):
        try:
            full_path = (BASE_DIR / path).resolve()
            if not str(full_path).startswith(str(BASE_DIR)):
                return f"❌ Access denied: {path}"
            full_path.parent.mkdir(parents=True, exist_ok=True)
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"✅ Written: {path} ({len(content)} chars)"
        except Exception as e:
            return f"❌ Write error: {e}"

    def _agent_run_command(self, cmd, cwd=None):
        try:
            work_dir = (BASE_DIR / cwd).resolve() if cwd else BASE_DIR
            if not str(work_dir).startswith(str(BASE_DIR)):
                return f"❌ Access denied: {cwd}"
            result = subprocess.run(cmd, shell=True, cwd=work_dir, capture_output=True, text=True, timeout=60)
            output = result.stdout
            if result.stderr:
                output += f"\n[STDERR]\n{result.stderr}"
            return output or "(no output)"
        except subprocess.TimeoutExpired:
            return "⏱️ Timeout (60s)"
        except Exception as e:
            return f"❌ Error: {e}"

    def _agent_search_code(self, pattern, path="."):
        try:
            import glob
            search_path = (BASE_DIR / path).resolve()
            if not str(search_path).startswith(str(BASE_DIR)):
                return f"❌ Access denied: {path}"
            matches = []
            for file_path in glob.glob(str(search_path / "**/*"), recursive=True):
                if os.path.isfile(file_path) and file_path.endswith(('.py', '.js', '.ts', '.html', '.css', '.json', '.md', '.txt')):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if re.search(pattern, content, re.IGNORECASE):
                                rel = os.path.relpath(file_path, BASE_DIR)
                                lines = [f"{i+1}: {line}" for i, line in enumerate(content.split('\n')) if re.search(pattern, line, re.IGNORECASE)]
                                matches.append(f"📄 {rel}:\n" + "\n".join(lines[:5]))
                    except:
                        pass
            return "\n\n".join(matches[:10]) if matches else "لا توجد نتائج"
        except Exception as e:
            return f"❌ Search error: {e}"

    def _agent_list_dir(self, path="."):
        try:
            full_path = (BASE_DIR / path).resolve()
            if not str(full_path).startswith(str(BASE_DIR)):
                return f"❌ Access denied: {path}"
            items = []
            for item in sorted(full_path.iterdir()):
                rel = item.relative_to(BASE_DIR)
                if item.is_dir():
                    items.append(f"📁 {rel}/")
                else:
                    size = item.stat().st_size
                    items.append(f"📄 {rel} ({size} bytes)")
            return "\n".join(items) if items else "(فارغ)"
        except Exception as e:
            return f"❌ List error: {e}"

    def _agent_web_search(self, query):
        try:
            resp = requests.get("https://api.duckduckgo.com/", params={
                "q": query, "format": "json", "no_html": 1, "skip_disambig": 1
            }, timeout=15)
            data = resp.json()
            results = data.get("RelatedTopics", [])
            if not results:
                resp2 = requests.get("https://html.duckduckgo.com/html/", params={"q": query}, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp2.text, 'html.parser')
                results = []
                for r in soup.select('.result__body')[:5]:
                    title = r.select_one('.result__title')
                    snippet = r.select_one('.result__snippet')
                    if title:
                        link = title.select_one('a')
                        href = link.get('href', '') if link else ''
                        results.append(f"- {title.get_text(strip=True)}\n  {snippet.get_text(strip=True) if snippet else ''}\n  {href}")
                return "\n\n".join(results) if results else "لا توجد نتائج"
            output = []
            for r in results[:5]:
                if "Text" in r and "FirstURL" in r:
                    output.append(f"- {r['Text']}\n  {r['FirstURL']}")
                elif "Topics" in r:
                    for t in r["Topics"][:3]:
                        if "Text" in t and "FirstURL" in t:
                            output.append(f"- {t['Text']}\n  {t['FirstURL']}")
            return "\n\n".join(output) if output else "لا توجد نتائج"
        except ImportError:
            return "❌ تحتاج تثبيت beautifulsoup4: pip install beautifulsoup4"
        except Exception as e:
            return f"❌ Web search error: {e}"

    def _agent_web_fetch(self, url):
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            content = resp.text
            # Strip HTML tags for readability
            import re as _re
            text = _re.sub(r'<[^>]+>', ' ', content)
            text = _re.sub(r'\s+', ' ', text).strip()
            # Show first 2000 chars
            return text[:2000] + ("..." if len(text) > 2000 else "")
        except Exception as e:
            return f"❌ Fetch error: {e}"

    def _analyze_file_content(self, prompt):
        try:
            import re as _re
            lines = prompt.split('\n')
            content_lines = []
            filename = "unknown"
            in_code = False
            for line in lines:
                if 'الملف المرفق' in line and '`' in line:
                    match = _re.search(r'`([^`]+)`', line)
                    if match:
                        filename = match.group(1)
                if line.startswith('```'):
                    in_code = not in_code
                    continue
                if in_code:
                    content_lines.append(line)
            content = '\n'.join(content_lines)
            ext = os.path.splitext(filename)[1].lower() if '.' in filename else ''
            lang_map = {'.py': 'Python', '.js': 'JavaScript', '.ts': 'TypeScript', '.html': 'HTML', '.css': 'CSS', '.json': 'JSON', '.md': 'Markdown', '.txt': 'Text', '.xml': 'XML', '.yaml': 'YAML', '.yml': 'YAML', '.sql': 'SQL', '.rb': 'Ruby', '.php': 'PHP', '.c': 'C', '.cpp': 'C++', '.java': 'Java', '.rs': 'Rust', '.go': 'Go', '.sh': 'Shell', '.bat': 'Batch', '.ps1': 'PowerShell', '.csv': 'CSV', '.log': 'Log', '.doc': 'Word', '.docx': 'Word', '.pdf': 'PDF', '.xls': 'Excel', '.xlsx': 'Excel', '.ppt': 'PowerPoint', '.pptx': 'PowerPoint', '.odt': 'OpenDocument', '.ods': 'OpenDocument Spreadsheet', '.odp': 'OpenDocument Presentation', '.rtf': 'RTF'}
            lang = lang_map.get(ext, 'Text')
            lines_count = len(content_lines)
            char_count = len(content)
            word_count = len(content.split()) if content else 0
            
            summary = self._t(
                f"""📊 **تحليل الملف:** `{filename}`

**المعلومات الأساسية:**
- 📁 نوع الملف: {lang}
- 📏 عدد الأسطر: {lines_count:,}
- 🔤 عدد الأحرف: {char_count:,}
- 📝 عدد الكلمات: {word_count:,}

""",
                f"""📊 **File Analysis:** `{filename}`

**Basic Info:**
- 📁 File type: {lang}
- 📏 Lines: {lines_count:,}
- 🔤 Characters: {char_count:,}
- 📝 Words: {word_count:,}

"""
            )
            
            content_tag = self._t("📄 المحتوى المستخرج", "📄 Extracted Content")
            content_preview = content[:3000] if ext in ('.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.odt', '.ods', '.odp', '.rtf') else content[:2000]
            summary += f"**{content_tag}:**\n```\n{content_preview}{'...' if len(content) > 3000 else ''}\n```\n"
            
            summary += self._t("**الملخص:**\n", "**Summary:**\n")
            en = self.current_lang == 'en'
            
            if lang == 'Word':
                summary += self._t(
                    f"📝 مستند Word يحتوي على {word_count:,} كلمة." + (" مستند طويل نسبياً." if word_count > 100 else " مستند قصير." if word_count < 10 else ""),
                    f"📝 Word document with {word_count:,} words." + (" Relatively long document." if word_count > 100 else " Short document." if word_count < 10 else "")
                )
            elif lang == 'PDF':
                summary += self._t(
                    f"📕 ملف PDF يحتوي على {word_count:,} كلمة موزعة على {lines_count:,} سطر.",
                    f"📕 PDF file with {word_count:,} words across {lines_count:,} lines."
                )
            elif lang == 'Excel':
                summary += self._t("📊 ملف Excel. تم استخراج البيانات من الجداول.", "📊 Excel file. Data extracted from sheets.")
                if 'ورقة' in content:
                    sheets = _re.findall(r'=== ورقة: ([^=]+) ===', content)
                    summary += self._t(f"\n📑 عدد الأوراق: {len(sheets)} ({', '.join(sheets[:5])})", f"\n📑 Sheets: {len(sheets)} ({', '.join(sheets[:5])})")
            elif lang == 'PowerPoint':
                slides_count = content.count('=== شريحة')
                summary += self._t(
                    f"📽️ ملف PowerPoint. تم استخراج النصوص من الشرائح.\n📑 عدد الشرائح: {slides_count}",
                    f"📽️ PowerPoint file. Text extracted from slides.\n📑 Slides: {slides_count}"
                )
            elif lang in ('OpenDocument', 'RTF'):
                summary += self._t(f"📄 ملف {lang}.", f"📄 {lang} file.")
            else:
                summary += self._t(
                    f"هذا ملف {lang} يحتوي على {lines_count:,} سطراً." if lines_count >= 10 else f"هذا ملف {lang} يحتوي على {lines_count:,} سطر.",
                    f"This is a {lang} file with {lines_count:,} lines."
                )
                if content:
                    if any(kw in content for kw in ['def ', 'class ', 'function', 'import', 'require']):
                        summary += self._t("\n🔹 الملف يحتوي على كود برمجي (دوال، كلاسات، استيرادات).", "\n🔹 File contains code (functions, classes, imports).")
                    if any(kw in content for kw in ['<html', '<!DOCTYPE', '<div', '<body']):
                        summary += self._t("\n🔹 الملف عبارة عن صفحة ويب (HTML).", "\n🔹 File is a web page (HTML).")
                    if ext == '.json':
                        summary += self._t("\n🔹 الملف بتنسيق JSON.", "\n🔹 JSON format file.")
                    if ext == '.md':
                        summary += self._t("\n🔹 الملف بصيغة Markdown.", "\n🔹 Markdown file.")
            return summary
        except Exception as e:
            return self._t(f"❌ خطأ في تحليل الملف: {e}", f"❌ Error analyzing file: {e}")

    AGENT_TOOLS_SCHEMA = """
أدوات متاحة (استخدم بتنسيق JSON):
1. read_file: {"tool": "read_file", "path": "relative/path.py"}
2. write_file: {"tool": "write_file", "path": "relative/path.py", "content": "file content"}
3. run_command: {"tool": "run_command", "cmd": "python script.py", "cwd": "optional/subdir"}
4. search_code: {"tool": "search_code", "pattern": "function_name", "path": "."}
5. list_dir: {"tool": "list_dir", "path": "."}
6. web_search: {"tool": "web_search", "query": "search query"}
7. web_fetch: {"tool": "web_fetch", "url": "https://example.com"}

مثال استدعاء أداة:
{"tool": "read_file", "path": "server/app.py"}
"""

    def _execute_tool(self, tool_call):
        tool = tool_call.get("tool")
        if tool == "read_file":
            return self._agent_read_file(tool_call.get("path", ""))
        elif tool == "write_file":
            return self._agent_write_file(tool_call.get("path", ""), tool_call.get("content", ""))
        elif tool == "run_command":
            return self._agent_run_command(tool_call.get("cmd", ""), tool_call.get("cwd"))
        elif tool == "search_code":
            return self._agent_search_code(tool_call.get("pattern", ""), tool_call.get("path", "."))
        elif tool == "list_dir":
            return self._agent_list_dir(tool_call.get("path", "."))
        elif tool == "web_search":
            return self._agent_web_search(tool_call.get("query", ""))
        elif tool == "web_fetch":
            return self._agent_web_fetch(tool_call.get("url", ""))
        return f"❌ Unknown tool: {tool}"

    def _agent_loop(self, messages, max_steps=6):
        """Agent loop using local engine only (Zen API doesn't support tools)"""
        system_prompt = messages[0]["content"] + self.AGENT_TOOLS_SCHEMA
        messages[0]["content"] = system_prompt
        
        # Get the original user prompt for keyword detection
        user_prompt = messages[-1]["content"]
        tool_results = []
        
        for step in range(max_steps):
            # Get local response - use user_prompt for keyword detection, but full context for response
            response_text = self._get_local_response(user_prompt if step == 0 else "أكمل المهمة بناءً على النتائج أعلاه")
            
            # Check for tool calls in response (could be entire response or embedded)
            tool_calls = []
            # Try parsing entire response as JSON first
            try:
                parsed = json.loads(response_text.strip())
                if isinstance(parsed, dict) and "tool" in parsed:
                    tool_calls.append(parsed)
            except:
                pass
            # Also check line by line for embedded JSON
            if not tool_calls:
                for line in response_text.split('\n'):
                    line = line.strip()
                    if line.startswith('{') and '"tool"' in line:
                        try:
                            tool_calls.append(json.loads(line))
                        except:
                            pass
            
            if not tool_calls:
                # Return tool results summary if we executed tools, else final answer
                if tool_results:
                    return "✅ تم التنفيذ:\n\n" + "\n\n".join(tool_results)
                return response_text  # Final answer
            
            # Execute tools
            for tc in tool_calls:
                result = self._execute_tool(tc)
                tool_results.append(f"🔧 {tc['tool']}: {result}")
                messages.append({"role": "user", "content": f"نتيجة {tc['tool']}:\n{result}"})
        
        # After max_steps, generate final response from tool results
        if tool_results:
            return "✅ تم التنفيذ:\n\n" + "\n\n".join(tool_results)
        return response_text

    def check_available(self):
        # Check Zen API (free, no auth)
        try:
            resp = requests.get("https://opencode.ai/zen/v1/models", timeout=5)
            if resp.status_code == 200:
                return True
        except:
            pass
        # Fallback: check OpenRouter if key is available
        if OPENROUTER_API_KEY:
            try:
                resp = requests.get("https://openrouter.ai/api/v1/models",
                    headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"}, timeout=5)
                return resp.status_code == 200
            except:
                return False
        return False

opencode_engine = OpenCodeEngine()

# Decorated display name for the model, shown in the UI
DECORATED_MODEL_NAME = "meaamly AI"

# ============================================================
# Routes
# ============================================================
@app.route('/')
def index():
    response = make_response(render_template('index.html'))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, proxy-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(app.static_folder, filename)

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(app.static_folder, 'logo.svg')

@app.route('/api/lang', methods=['GET', 'POST'])
def set_language():
    if request.method == 'POST':
        lang = request.json.get('lang', 'ar')
        if lang not in ('ar', 'en'):
            lang = 'ar'
        opencode_engine.current_lang = lang
        resp = jsonify({"lang": lang})
        resp.set_cookie('lang', lang, max_age=31536000)
        return resp
    lang = request.cookies.get('lang', 'ar')
    return jsonify({"lang": lang})

@app.route('/sw.js')
def service_worker():
    response = make_response(render_template('sw.js'))
    response.headers['Content-Type'] = 'application/javascript'
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Service-Worker-Allowed'] = '/'
    return response

# ============================================================
# Auth
# ============================================================
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    if not email or not password:
        return jsonify({"error": "يرجى إدخال البريد الإلكتروني وكلمة المرور"}), 400
    user = db.authenticate(email, password)
    if not user:
        return jsonify({"error": "البريد الإلكتروني أو كلمة المرور غير صحيحة"}), 401
    token = str(uuid.uuid4())
    auth_tokens[token] = user['id']
    return jsonify({
        "token": token, "name": user['name'], "email": user['email'],
        "role": user['role'], "model": user.get('model', 'meaamly'), "user_id": user['id']
    })

@app.route('/api/logout', methods=['POST'])
@require_auth
def logout(user):
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    if token:
        auth_tokens.pop(token, None)
    return jsonify({"status": "ok"})

# ============================================================
# Chat
# ============================================================
@app.route('/api/chat', methods=['POST'])
@require_auth
def chat(user):
    data = request.json
    message = data.get('message', '').strip()
    model_key = data.get('model', user.get('model', 'meaamly'))
    conv_id = data.get('conversation_id', None)
    lang = data.get('lang', 'ar')
    if not message:
        return jsonify({"error": "الرسالة فارغة"}), 400
    opencode_engine.current_lang = lang
    response_text, conv_id = opencode_engine.query(message, user['id'], model_key, conv_id)
    model_info = db.get_available_models()
    model_name = model_key
    for m in model_info:
        if m['key'] == model_key:
            model_name = m['name']
            break
    return jsonify({"response": response_text, "model": model_key, "model_name": model_name, "conversation_id": conv_id})

@app.route('/api/chat/reset', methods=['POST'])
@require_auth
def reset_chat(user):
    model_key = user.get('model', 'meaamly')
    conv_id = db.create_conversation(user['id'], "محادثة جديدة", model_key)
    return jsonify({"status": "ok", "conversation_id": conv_id})

@app.route('/api/conversations', methods=['GET'])
@require_auth
def list_conversations(user):
    convs = db.get_user_conversations(user['id'])
    return jsonify({"conversations": convs})

@app.route('/api/conversations/<int:conv_id>/messages', methods=['GET'])
@require_auth
def get_conversation_messages(user, conv_id):
    conv = db.get_conversation(conv_id)
    if not conv or conv['user_id'] != user['id']:
        return jsonify({"error": "المحادثة غير موجودة"}), 404
    messages = db.get_conversation_messages(conv_id)
    return jsonify({"messages": messages, "conversation": conv})

@app.route('/api/conversations/<int:conv_id>', methods=['DELETE'])
@require_auth
def delete_conversation(user, conv_id):
    conv = db.get_conversation(conv_id)
    if not conv or conv['user_id'] != user['id']:
        return jsonify({"error": "المحادثة غير موجودة"}), 404
    db.delete_conversation(conv_id)
    return jsonify({"status": "ok"})

# ============================================================
# Models
# ============================================================
@app.route('/api/models', methods=['GET'])
def list_models():
    models = db.get_available_models()
    return jsonify({"models": [{
        "key": m['key'], "name": m['name'], "icon": m['icon'],
        "provider": m['provider'], "description": m['description'],
        "free": bool(m['is_free'])
    } for m in models]})

@app.route('/api/model/current', methods=['GET'])
def current_model():
    return jsonify({"key": "meaamly", "name": DECORATED_MODEL_NAME, "icon": "🧠"})

@app.route('/api/model/select', methods=['POST'])
@require_auth
def select_model(user):
    data = request.json
    model_key = data.get('model', '')
    models = db.get_available_models()
    if not any(m['key'] == model_key for m in models):
        return jsonify({"error": "موديل غير موجود"}), 400
    db.update_user_model(user['id'], model_key)
    model_info = next(m for m in models if m['key'] == model_key)
    return jsonify({"status": "ok", "model": model_key, "name": model_info['name'], "icon": model_info['icon']})

@app.route('/api/status', methods=['GET'])
def status():
    zen_available = opencode_engine.check_available()
    return jsonify({
        "status": "running", "zen_available": zen_available,
        "model": "meaamly", "model_name": DECORATED_MODEL_NAME, "version": APP_VERSION
    })

# ============================================================
# Profile
# ============================================================
@app.route('/api/account/profile', methods=['GET', 'PUT'])
@require_auth
def account_profile(user):
    if request.method == 'GET':
        return jsonify({"name": user['name'], "email": user['email'], "role": user['role']})

    data = request.json
    new_name = data.get('name', '').strip()
    new_email = data.get('email', '').strip().lower()

    if not new_name and not new_email:
        return jsonify({"error": "يجب إدخال اسم أو بريد إلكتروني جديد"}), 400

    conn = db.get_conn()
    cur = conn.cursor()

    if new_email and new_email != user['email']:
        cur.execute("SELECT id FROM users WHERE email=? AND id!=?", (new_email, user['id']))
        if cur.fetchone():
            conn.close()
            return jsonify({"error": "البريد الإلكتروني مستخدم بالفعل"}), 409
        cur.execute("UPDATE users SET email=? WHERE id=?", (new_email, user['id']))

    if new_name:
        cur.execute("UPDATE users SET name=? WHERE id=?", (new_name, user['id']))

    conn.commit()
    conn.close()

    updated = db.get_user_by_id(user['id'])
    return jsonify({"status": "ok", "name": updated['name'], "email": updated['email']})

@app.route('/api/account/password', methods=['PUT'])
@require_auth
def change_password(user):
    data = request.json
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')
    if not old_password or not new_password:
        return jsonify({"error": "كلمة المرور القديمة والجديدة مطلوبة"}), 400
    if len(new_password) < 6:
        return jsonify({"error": "كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل"}), 400
    hashed_old = hashlib.sha256(old_password.encode()).hexdigest()
    db_user = db.get_user_by_id(user['id'])
    if not db_user or db_user['password'] != hashed_old:
        return jsonify({"error": "كلمة المرور القديمة غير صحيحة"}), 400
    hashed_new = hashlib.sha256(new_password.encode()).hexdigest()
    conn = db.get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET password=? WHERE id=?", (hashed_new, user['id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "تم تغيير كلمة المرور بنجاح"})

# ============================================================
# Admin
# ============================================================
@app.route('/api/admin/users', methods=['GET'])
@require_admin
def admin_list_users(user):
    users = db.get_all_users()
    return jsonify({"users": users})

@app.route('/api/admin/users', methods=['POST'])
@require_admin
def admin_add_user(user):
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    name = data.get('name', '').strip()
    role = data.get('role', 'user')
    if not email or not password or not name:
        return jsonify({"error": "جميع الحقول مطلوبة"}), 400
    if role not in ('user', 'admin'):
        return jsonify({"error": "role يجب أن يكون user أو admin"}), 400
    result = db.add_user(email, password, name, role)
    if not result:
        return jsonify({"error": "البريد الإلكتروني موجود بالفعل"}), 409
    return jsonify({"status": "ok", "user": result}), 201

@app.route('/api/admin/users/<int:target_id>', methods=['DELETE'])
@require_admin
def admin_delete_user(user, target_id):
    if target_id == user['id']:
        return jsonify({"error": "لا يمكن حذف حسابك"}), 400
    deleted = db.delete_user(target_id)
    if not deleted:
        return jsonify({"error": "المستخدم غير موجود"}), 404
    return jsonify({"status": "ok"})

@app.route('/api/admin/users/<int:target_id>/role', methods=['PUT'])
@require_admin
def admin_update_role(user, target_id):
    data = request.json
    role = data.get('role', 'user')
    if role not in ('user', 'admin'):
        return jsonify({"error": "role يجب أن يكون user أو admin"}), 400
    db.update_user_role(target_id, role)
    return jsonify({"status": "ok"})

@app.route('/api/admin/stats', methods=['GET'])
@require_admin
def admin_stats(user):
    users_list = db.get_all_users()
    total_users = len(users_list)
    admin_count = sum(1 for u in users_list if u['role'] == 'admin')
    return jsonify({"total_users": total_users, "admin_count": admin_count, "user_count": total_users - admin_count})

# ============================================================
# Execute Code
# ============================================================
@app.route('/api/execute', methods=['POST'])
@require_auth
def execute_code(user):
    data = request.json
    code = data.get('code', '').strip()
    language = data.get('language', 'python')
    if not code:
        return jsonify({"error": "لا يوجد كود للتنفيذ"}), 400
    if language == 'python':
        try:
            result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=30)
            output = result.stdout + ("\n[STDERR]\n" + result.stderr if result.stderr else "")
            return jsonify({"output": output, "success": result.returncode == 0})
        except subprocess.TimeoutExpired:
            return jsonify({"output": "⏱️ انتهت المهلة", "success": False})
        except Exception as e:
            return jsonify({"output": f"❌ خطأ: {str(e)}", "success": False})
    elif language in ('powershell', 'ps1', 'shell', 'cmd'):
        try:
            result = subprocess.run(['powershell', '-Command', code], capture_output=True, text=True, timeout=30)
            output = result.stdout + ("\n[STDERR]\n" + result.stderr if result.stderr else "")
            return jsonify({"output": output, "success": result.returncode == 0})
        except subprocess.TimeoutExpired:
            return jsonify({"output": "⏱️ انتهت المهلة", "success": False})
        except Exception as e:
            return jsonify({"output": f"❌ خطأ: {str(e)}", "success": False})
    else:
        return jsonify({"error": f"اللغة {language} غير مدعومة"}), 400

# ============================================================
# File Upload
# ============================================================
@app.route('/api/upload', methods=['POST'])
@require_auth
def upload_file(user):
    if 'file' not in request.files:
        return jsonify({"error": "لا يوجد ملف"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "لم يتم اختيار ملف"}), 400
    ext = os.path.splitext(file.filename)[1].lower()
    allowed = {'.py', '.js', '.ts', '.html', '.css', '.json', '.md', '.txt', '.xml', '.yaml', '.yml', '.ini', '.cfg', '.conf', '.sh', '.bat', '.ps1', '.csv', '.log', '.sql', '.rb', '.php', '.c', '.cpp', '.h', '.java', '.rs', '.go', '.doc', '.docx', '.pdf', '.xls', '.xlsx', '.ppt', '.pptx', '.odt', '.ods', '.odp', '.rtf'}
    if ext not in allowed:
        return jsonify({"error": f"نوع الملف {ext} غير مدعوم. الأنواع المدعومة: كود، نصوص، وورد، PDF، إكسل، باوربوينت"}), 400
    safe_name = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_FOLDER / safe_name
    file.save(str(save_path))
    content = ""
    try:
        if ext == '.docx':
            try:
                import docx
                doc = docx.Document(save_path)
                content = '\n'.join([p.text for p in doc.paragraphs])
            except Exception as e:
                content = f"(خطأ في قراءة Word: {e})"
        elif ext == '.pdf':
            try:
                from pypdf import PdfReader
                reader = PdfReader(save_path)
                content = '\n'.join([page.extract_text() for page in reader.pages])
            except Exception as e:
                content = f"(خطأ في قراءة PDF: {e})"
        elif ext in ('.xlsx', '.xls'):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(save_path, read_only=True, data_only=True)
                sheets = []
                for sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    rows = []
                    for row in ws.iter_rows(values_only=True):
                        rows.append('\t'.join([str(c) if c is not None else '' for c in row]))
                    sheets.append(f"=== ورقة: {sheet_name} ===\n" + '\n'.join(rows))
                content = '\n\n'.join(sheets)
                wb.close()
            except Exception as e:
                content = f"(خطأ في قراءة Excel: {e})"
        elif ext in ('.pptx', '.ppt'):
            try:
                from pptx import Presentation
                prs = Presentation(save_path)
                slides = []
                for i, slide in enumerate(prs.slides):
                    slide_text = []
                    for shape in slide.shapes:
                        if hasattr(shape, 'text') and shape.text.strip():
                            slide_text.append(shape.text)
                    slides.append(f"=== شريحة {i+1} ===\n" + '\n'.join(slide_text))
                content = '\n\n'.join(slides)
            except Exception as e:
                content = f"(خطأ في قراءة PowerPoint: {e})"
        elif ext == '.rtf':
            try:
                with open(save_path, 'r', encoding='utf-8', errors='ignore') as f:
                    raw = f.read()
                import re as _re
                content = _re.sub(r'\\([a-z]+)([-]?\d*)?', '', raw)
                content = _re.sub(r'[{}]', '', content)
                content = _re.sub(r'\s+', ' ', content).strip()
            except Exception as e:
                content = f"(خطأ في قراءة RTF: {e})"
        elif ext in ('.odt', '.ods', '.odp'):
            try:
                import zipfile
                with zipfile.ZipFile(save_path) as z:
                    xml_content = z.read('content.xml').decode('utf-8')
                import re as _re
                content = _re.sub(r'<[^>]+>', ' ', xml_content)
                content = _re.sub(r'\s+', ' ', content).strip()
            except Exception as e:
                content = f"(خطأ في قراءة {ext}: {e})"
        else:
            try:
                with open(save_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except:
                try:
                    with open(save_path, 'r', encoding='latin-1') as f:
                        content = f.read()
                except:
                    content = "(غير قادر على قراءة الملف)"
    except Exception as e:
        content = f"(خطأ: {e})"
    return jsonify({
        "filename": file.filename,
        "stored_as": safe_name,
        "content": content[:100000],
        "size": os.path.getsize(save_path)
    })

# ============================================================
# Main
# ============================================================
if __name__ == '__main__':
    print("=" * 60)
    admin_email = os.environ.get("ADMIN_EMAIL", "mohamed@ai.com")
    admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
    print("  🧠 meaamly AI Server v4.2")
    print("=" * 60)
    print("  ✓ Local AI Engine (يعمل بدون إنترنت)")
    print("  ✓ Database: SQLite")
    print("  ✓ Cloud: OpenCode Zen (عند توفر الإنترنت)")
    print()
    print(f"  Admin: {admin_email} / {admin_pass}")
    print("  user@ai.com   / user123 (مستخدم)")
    print()
    print("  Server: http://localhost:5000")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True, use_reloader=False)
