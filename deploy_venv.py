import requests, time

h = {"Authorization": "Token 65bb0ffeb49473a27e185855315be29d5b6d3307"}
base = "https://www.pythonanywhere.com/api/v0/user/MeaamlyAI"

# Start a bash console
r = requests.post(base + "/consoles/", headers=h, data={"executable": "bash"})
print("Console:", r.status_code)
if r.status_code != 201:
    print("FAIL:", r.text[:300])
    exit(1)

cid = r.json()["id"]
print(f"Console {cid} started")

# Run venv creation
cmd = "cd ~/ai-website && python3.12 -m venv venv && source venv/bin/activate && pip install -r requirements.txt\n"
r2 = requests.post(
    base + f"/consoles/{cid}/send_text/",
    headers=h,
    data={"input": cmd}
)
print("Send:", r2.status_code)

# Wait for completion
print("Waiting for venv setup (up to 180s)...")
for i in range(90):
    time.sleep(2)
    r3 = requests.get(base + f"/consoles/{cid}/", headers=h)
    if r3.status_code == 200:
        data = r3.json()
        if data.get("finished"):
            print("VENV ready!")
            break
    if i % 10 == 0:
        print(f"  poll {i*2}s...")

# Set venv path on web app
r4 = requests.patch(
    base + "/webapps/MeaamlyAI.pythonanywhere.com/",
    headers=h,
    data={"virtualenv_path": "/home/MeaamlyAI/ai-website/venv"}
)
print("VENV config:", r4.status_code, r4.text[:200])

# Set static files
r5 = requests.post(
    base + "/webapps/MeaamlyAI.pythonanywhere.com/static_files/",
    headers=h,
    data={"url": "/static/", "path": "/home/MeaamlyAI/ai-website/static/"}
)
print("Static:", r5.status_code, r5.text[:200])

# Reload
r6 = requests.post(
    base + "/webapps/MeaamlyAI.pythonanywhere.com/reload/",
    headers=h
)
print("Reload:", r6.status_code, r6.text[:200])

print("\nDone! Visit: https://MeaamlyAI.pythonanywhere.com")
