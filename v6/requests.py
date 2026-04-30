from types import NotImplementedType
import os

import requests

token = None  # bot token in general
ptoken = None  # personal account token
atoken = None  # alias token
API_URL = os.getenv("V6_API_URL") or os.getenv("v6_api_url") or "http://104.236.25.60:6767/api/"

def v6send_request(payload, req_type, auth_slot=1):
    global token, ptoken, atoken
    auth_token = None

    try:
        if req_type not in ['login', 'signup']:
            if auth_slot == 2 and ptoken:
                auth_token = ptoken
            elif auth_slot == 3 and atoken:
                auth_token = atoken
            elif auth_slot == 1 and token:
                auth_token = token
            else:
                auth_token = token or ptoken or atoken

            if not auth_token:
                print("NO TOKENS available for V6 request")
                return None

            return requests.post(
                f"{API_URL}{req_type}",
                data=payload,
                headers={
                    'User-Agent': 'Aurith',
                    'auth': auth_token,
                    'Content-type': 'text/plain'
                },
                timeout=1
            )

        return requests.post(
            f"{API_URL}{req_type}",
            data=payload,
            headers={'User-Agent': 'Aurith', 'Content-type': 'text/plain'},
            timeout=5
        )
    except Exception as e:
        print(f"V6 request failed: {e}")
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
        return None
    except Exception:
        return None