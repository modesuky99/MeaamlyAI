#!/usr/bin/env python3
"""
Deploy meaamly AI to PythonAnywhere via API (file upload only)
"""
import os, sys, time, requests
from pathlib import Path

API_TOKEN = "65bb0ffeb49473a27e185855315be29d5b6d3307"
USERNAME = "MeaamlyAI"
BASE = Path(os.path.dirname(os.path.abspath(__file__)))

HEADERS = {"Authorization": f"Token {API_TOKEN}"}
API = f"https://www.pythonanywhere.com/api/v0/user/{USERNAME}"

def upload_file(local_path, remote_rel):
    remote_path = f"/home/{USERNAME}/ai-website/{remote_rel}"
    local_file = BASE / local_path
    if not local_file.exists():
        print(f"  SKIP {local_path} (not found)")
        return False
    with open(local_file, "rb") as f:
        content = f.read()
    r = requests.post(
        f"{API}/files/path{remote_path}",
        headers=HEADERS,
        files={"content": ("content", content)}
    )
    status = "OK" if r.status_code == 201 else f"FAIL({r.status_code})"
    print(f"  [{status}] {remote_rel}")
    return r.status_code == 201

def make_dir(path):
    r = requests.post(f"{API}/files/tree{path}/", headers=HEADERS)
    return r.status_code in (200, 201, 204)

def reload_webapp():
    domain = f"{USERNAME}.pythonanywhere.com"
    r = requests.post(f"{API}/webapps/{domain}/reload/", headers=HEADERS)
    if r.status_code == 200:
        print(f"\n  ✅ Web app reloaded: https://{domain}")
        return True
    else:
        print(f"\n  ❌ Reload failed: {r.status_code}")
        return False

def main():
    print(f"🚀 Deploying meaamly AI to {USERNAME}.pythonanywhere.com\n")
    
    # 1. Create directories
    print("📁 Creating directories...")
    for d in ["/home/MeaamlyAI/ai-website", "/home/MeaamlyAI/ai-website/server",
              "/home/MeaamlyAI/ai-website/static/css", "/home/MeaamlyAI/ai-website/static/js",
              "/home/MeaamlyAI/ai-website/static/images", "/home/MeaamlyAI/ai-website/templates",
              "/home/MeaamlyAI/ai-website/uploads"]:
        make_dir(d)
    
    # 2. Upload files
    print("\n📄 Uploading files...")
    files = [
        ("server/app.py", "server/app.py"),
        ("server/database.py", "server/database.py"),
        ("templates/index.html", "templates/index.html"),
        ("templates/sw.js", "templates/sw.js"),
        ("static/css/style.css", "static/css/style.css"),
        ("static/js/main.js", "static/js/main.js"),
        ("static/images/meaamly.png", "static/images/meaamly.png"),
        ("static/logo.svg", "static/logo.svg"),
        ("requirements.txt", "requirements.txt"),
        ("wsgi.py", "wsgi.py"),
        (".env", ".env"),
    ]
    for local, remote in files:
        upload_file(local, remote)
    
    # 3. Set up WSGI file
    print("\n🔧 Setting up WSGI file...")
    wsgi_content = "import sys, os\npath = '/home/MeaamlyAI/ai-website'\nif path not in sys.path:\n    sys.path.append(path)\nos.chdir(path)\nfrom wsgi import application\n"
    r = requests.post(
        f"{API}/files/path/var/www/MeaamlyAI_pythonanywhere_com_wsgi.py",
        headers=HEADERS,
        files={"content": ("content", wsgi_content)}
    )
    print(f"  [{'OK' if r.status_code == 201 else 'FAIL'}] WSGI config")
    
    # 4. Reload web app
    print("\n🔄 Reloading web app...")
    reload_webapp()
    
    # 5. Instructions
    print("\n" + "=" * 55)
    print("  📋 NEXT STEPS - Do these manually:")
    print("=" * 55)
    print("  1. Open Bash console on PythonAnywhere:")
    print("     https://www.pythonanywhere.com/user/MeaamlyAI/consoles/")
    print()
    print("  2. Run these commands:")
    print("     cd ~/ai-website")
    print("     python3.12 -m venv venv")
    print("     source venv/bin/activate")
    print("     pip install -r requirements.txt")
    print()
    print("  3. Go to Web tab and set:")
    print("     - Virtualenv: /home/MeaamlyAI/ai-website/venv")
    print("     - Static files: /static/ → /home/MeaamlyAI/ai-website/static/")
    print()
    print("  4. Reload: https://www.pythonanywhere.com/user/MeaamlyAI/webapps/")
    print()
    print("  🌐 Site will be at: https://MeaamlyAI.pythonanywhere.com")
    print("=" * 55)

if __name__ == "__main__":
    main()
