from types import NotImplementedType

import requests

token = None
ptoken = None
atoken = None
API_URL = "http://104.236.25.60:6767/api/"
def v6send_request(payload, type, pocki=1):
    global token, ptoken, atoken
    pocki2 = None

    try:
        if not type in ['login', 'signup']:
            try:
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
                        print("NO TOKENS!!!!!!!!!!!!!!!!")
                        pass
                return requests.post(f"{API_URL}{type}", data=payload, headers={'User-Agent': 'Aurith', 'auth': pocki, 'Content-type': 'text/plain'}, timeout=1)
            except:
                pass
        else:
            return requests.post(f"{API_URL}{type}", data=payload, headers={'User-Agent': 'Aurith', 'Content-type': 'text/plain'}, timeout=5)
    except Exception as e:
        print(e)
    except:
        pass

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