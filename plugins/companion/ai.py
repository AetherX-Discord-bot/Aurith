from dependants.reply import reply
import requests
import os
import json
import threading
from ollama import Client

# Lock to ensure only one AI response happens at a time
ai_lock = threading.Lock()

def ai_respond(username, content):
    history_file = os.path.join("/home/amp/.ampdata/instances/Aurorachatbot01/python-app-runner/context", "history")
    # Log all messages
    with open(history_file, "a", encoding="utf-8") as f:
        f.write(f"{username}: {content}\n\n")
    # Maintain soft cap of 30 messages
    with open(history_file, "r", encoding="utf-8") as f:
        content_hist = f.read()
    messages = [msg.strip() for msg in content_hist.split("\n\n") if msg.strip()]
    if len(messages) > 30:
        messages = messages[-30:]
        with open(history_file, "w", encoding="utf-8") as f:
            f.write("\n\n".join(messages) + "\n\n")
    threading.Thread(target=process_ai, args=(username, content)).start()

def process_ai(username, content):
    with ai_lock:
        try:

            # Check if the message is from allowed users
            allowed_users = ["lmutt090", "rainy day", "day"]
            if username.lower() not in allowed_users:
                print(f"Message from {username} is not Lmutt... cool, he go talk to aurith, it workie now")
            else:
                username = "lmutt090"

            try:
                # Paths
                context_dir = "/home/amp/.ampdata/instances/Aurorachatbot01/python-app-runner/context"
                instructions_file = os.path.join(context_dir, "instructions")
                history_file = os.path.join("/home/amp/.ampdata/instances/Aurorachatbot01/python-app-runner/context", "history")
                memory_file = os.path.join(context_dir, "memory")
                print("-- AI Response Triggered --")

                # Read instructions
                instructions = ""
                if os.path.exists(instructions_file):
                    with open(instructions_file, "r", encoding="utf-8") as f:
                        instructions = f.read().strip()
                print("Instructions loaded.")
                # Read history
                history = ""
                if os.path.exists(history_file):
                    with open(history_file, "r", encoding="utf-8") as f:
                        history = f.read().strip()
                print("History loaded.")
                personalmemory = ""
                if os.path.exists(memory_file):
                    with open(memory_file, "r", encoding="utf-8") as f:
                        personalmemory = f.read().strip()
                # Fetch user info
                user_info = {}
                try:
                    token = "c904031a8f306e318cd745acae0e3e68a940148d02827427100729b828a43655.666a41bc8b8a6af0a697f886fa5c31d5"
                    url = f"https://aurith.aether-x.org/api/user/{username}?token={token}"
                    response = requests.get(url, timeout=10)
                    if response.status_code == 200:
                        user_info = response.json()
                    else:
                        print(f"Failed to fetch user info: {response.status_code}")
                except Exception as e:
                    print(f"Error fetching user info: {e}")

                print("User info fetched.")

                # Build prompt
                prompt_parts = []
                if instructions:
                    prompt_parts.append(f"Instructions:\n{instructions}")
                if history:
                    prompt_parts.append(f"History:\n{history}")
                if user_info:
                    prompt_parts.append(f"User Info:\n{json.dumps(user_info, indent=2)}")
                prompt_parts.append(f"Current Message: {content}")
                prompt_parts.append("If you don't want to reply, respond with exactly 'NO_REPLY'.")
                full_prompt = "\n\n".join(prompt_parts)

                print("Prompt constructed.")

                # Get token from environment variable
                token = os.getenv("sutpid_ollama_api")

                # Use Ollama API to generate response
                client = Client(
                    host="https://ollama.com",
                    headers={'Authorization': 'Bearer ' + token} if token else {}
                )
                response = client.generate(model='deepseek-v3.2', prompt=full_prompt, stream=False)
                ai_response = response.get('response', 'No response from AI')

                # Append AI response to history
                with open(history_file, "a", encoding="utf-8") as f:
                    f.write(f"Aurith: {ai_response}\n\n")
                    print("AI response appended to history.")

                if ai_response.strip() == "NO_REPLY":
                    return
                reply(ai_response)
            except requests.exceptions.RequestException as e:
                reply(f"AI failed: {e}")
            except Exception as e:
                reply(f"Unexpected AI error: {e}")
        except Exception as e:
            print(f"Error in ai_respond: {e}")