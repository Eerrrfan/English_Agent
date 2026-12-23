import json
import urllib.request
import urllib.error

BASE_URL = "https://api.xingchiapi.com/v1"
API_KEY = "sk-e5bfb12ca6f5658fd0c8cb85f5bba05934b350202a73f729149db02b696c7930"
MODEL = "gpt-6.1-sol"  # 改成你实际要用的模型名

def test_responses():
    url = f"{BASE_URL}/responses"
    payload = {
        "model": MODEL,
        "input": "سلام، فقط بگو OK",
        "max_output_tokens": 20,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            "x-openai-actor-authorization": "local-image-extension",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            print("HTTP", resp.status)
            print(body[:1000])
    except urllib.error.HTTPError as e:
        print("HTTP", e.code)
        print(e.read().decode("utf-8", errors="replace")[:1000])
    except Exception as e:
        print("ERROR:", repr(e))

def list_models():
    url = f"{BASE_URL}/models"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {API_KEY}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            ids = [m.get("id") for m in data.get("data", [])]
            print("MODELS:", ids[:30])
    except urllib.error.HTTPError as e:
        print("MODELS HTTP", e.code)
        print(e.read().decode("utf-8", errors="replace")[:500])
    except Exception as e:
        print("MODELS ERROR:", repr(e))

if __name__ == "__main__":
    list_models()
    test_responses()