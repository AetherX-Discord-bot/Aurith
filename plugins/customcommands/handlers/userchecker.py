import os

import requests


def check_user(user):
    if not user:
        print("No user")
        return None

    token = os.getenv("personal_token")
    if not token:
        print("No token")
        return None

    url = "https://aurith.net/api/user/" + user
    response = requests.get(
        url,
        headers={"User-Agent": "Aurith Custom Commands", "Authorization": token},
        timeout=5,
    )
    if response.status_code == 200:
        return response.json()
    if response.status_code == 404:
        print("User not found")
    elif response.status_code == 401:
        print("Token not found")
    return None
