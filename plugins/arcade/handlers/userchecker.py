import requests
import json
import os
import dotenv
token = os.getenv('personal_token')

def check_user(user):
    if not user:
        print("No user")
        return None
    elif not token:
        print("No token")
        return None
    url = "https://aurith.net/api/user/" + user # replace "https://aurith.net/api/user/" with "http://localhost:7081/api/user/" if you dont want to use Aurith's database
    response = requests.get(url, headers={'User-Agent': 'Aurith Arcade', 'Authorization': token}, timeout=5) # replace "Aurith Arcade" to whatever you want this to appear as
    if response.status_code == 200:
        return response.json  
    elif response.status_code == 404:
        print("User not found")
        return None
    elif response.status_code == 401:
        print("Token not found")
        return None
    else:
        return None