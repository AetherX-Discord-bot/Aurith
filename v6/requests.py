from typing import Type
import requests

token = None
ptoken = None
atoken = None
API_URL = "http://104.236.25.60:6767/api/"
def v6send_request(payload, endpoint, pocki=1):
    global token, ptoken, atoken
    pocki2 = None

    try:
        if endpoint not in ['login', 'signup']:
            if pocki == 2 and ptoken:
                pocki2 = ptoken
            elif pocki == 1 and token:
                pocki2 = token
            elif pocki == 3 and atoken:
                pocki2 = atoken
            else:
                if token:
                    pocki2 = token
                elif ptoken:
                    pocki2 = ptoken
                elif atoken:
                    pocki2 = atoken
                else:
                    print(f"[V6 API] {endpoint} BLOCKED: no token available")
                    return None

            res = requests.post(
                f"{API_URL}{endpoint}",
                data=payload,
                headers={
                    'User-Agent': 'Aurith',
                    'auth': pocki2,
                    'Content-type': 'text/plain'
                },
                timeout=5
            )

        else:
            res = requests.post(
                f"{API_URL}{endpoint}",
                data=payload,
                headers={
                    'User-Agent': 'Aurith',
                    'Content-type': 'text/plain'
                },
                timeout=5
            )

        return res

    except Exception as e:
        # print(f"[V6 API] {endpoint} FAILED: {type(e).__name__}: {e}")
        return None

def settoken(pocki=None, pocki2=1):
    try:
        global token, ptoken, atoken
        if pocki:
            if pocki2 == 1:
                token = pocki
            elif pocki2 == 2:
                ptoken = pocki
            elif pocki2 == 3:
                atoken = pocki
        else:
            if pocki2 == 1:
                token = None
            elif pocki2 == 2:
                ptoken = None
            elif pocki2 == 3:
                atoken = None
        if pocki2 == 1:
            return token
        elif pocki2 == 2:
            return ptoken
        elif pocki2 == 3:
            return atoken
        else:
            return None
    except Exception:
        return None