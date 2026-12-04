import requests

API_URL = "http://104.236.25.60:3072/api"

def send_request(payload):
    try:
        response = requests.post(API_URL, json=payload, headers={'User-Agent': 'PyBot'}, timeout=5)
        if not response.ok:
            print(f"[HTTP] POST to {API_URL} returned {response.status_code}: {response.text[:200]}")
        return response
    except requests.Timeout as e:
        print(f"[HTTP] TIMEOUT posting to {API_URL} (cmd: {payload.get('cmd', 'unknown')}): {e}")
    except requests.ConnectionError as e:
        print(f"[HTTP] CONNECTION ERROR posting to {API_URL} (cmd: {payload.get('cmd', 'unknown')}): {e}")
    except requests.HTTPError as e:
        print(f"[HTTP] HTTP ERROR posting to {API_URL} (cmd: {payload.get('cmd', 'unknown')}): {e}")
    except requests.RequestException as e:
        print(f"[HTTP] REQUEST ERROR posting to {API_URL} (cmd: {payload.get('cmd', 'unknown')}): {type(e).__name__}: {e}")
    except Exception as e:
        print(f"[HTTP] UNEXPECTED ERROR posting to {API_URL} (cmd: {payload.get('cmd', 'unknown')}): {type(e).__name__}: {e}")
    return None