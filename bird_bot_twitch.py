import wave
from piper import PiperVoice
import subprocess
import winsound
import sys
import threading
from queue import Queue

from contextlib import ExitStack
import time
from http.client import HTTPException
from websockets.exceptions import ConnectionClosed

from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

import json
from pathlib import Path

from websockets.sync.client import connect

credentials_path = Path(__file__).with_name("bird_credentials.json")

with credentials_path.open(encoding="utf-8-sig") as file:
    credentials = json.load(file)

print("Bot credentials loaded.")

def refresh_access_token():
    body = {
        "grant_type": "refresh_token",
        "client_id": credentials["client_id"],
        "client_secret": credentials["client_secret"],
        "refresh_token": credentials["refresh_token"],
    }

    request = Request(
        "https://id.twitch.tv/oauth2/token",
        data=urlencode(body).encode("utf-8"),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            renewed = json.load(response)
    except HTTPError as error:
        print("Token refresh failed. HTTP status:", error.code)
        raise SystemExit("Bot stopped; credentials were not changed.")

    credentials["access_token"] = renewed["access_token"]
    credentials["refresh_token"] = renewed["refresh_token"]

    temporary_path = credentials_path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(credentials, indent=4),
        encoding="utf-8",
    )
    temporary_path.replace(credentials_path)

    print("Renewed tokens saved.")

def check_access_token():
    request = Request(
        "https://id.twitch.tv/oauth2/validate",
        headers={
            "Authorization": f"OAuth {credentials['access_token']}",
        },
    )

    try:
        with urlopen(request, timeout=10) as response:
            account = json.load(response)

        print(f"Token valid for: {account['login']}")

    except HTTPError as error:
        if error.code == 401:
            print("Token invalid. Renewing...")
            refresh_access_token()
        else:
            print("Token check failed. HTTP status:", error.code)
            raise SystemExit

def get_next_bird(answered_count):
    if answered_count % 2 == 0:
        return "BlueBird"
    return "WhiteBird"

# Shared short-term memory for BlueBird and WhiteBird
conversation_history = []
memory_path = Path(__file__).with_name("viewer_memory.json")

if memory_path.exists():
    with memory_path.open(encoding="utf-8") as file:
        viewer_memory = json.load(file)
else:
    viewer_memory = {}

def save_viewer_memory():
    with memory_path.open("w", encoding="utf-8") as file:
        json.dump(viewer_memory, file, indent=4)
        print(f"Viewer memory saved to: {memory_path}")

MAX_HISTORY = 10
MIN_CHAT_INTERVAL = 2.0
last_chat_sent = 0.0
speech_queue = Queue()
chat_queue = Queue(maxsize=50)
viewers_seen_this_session = set()

def speak(bird, message):
    if bird == "BlueBird":
        voice = bluebird_voice
    else:
        voice = whitebird_voice

    audio_file = Path(__file__).resolve().parent / "bird_speech.wav"

    with wave.open(str(audio_file), "wb") as wav_file:
        voice.synthesize_wav(message, wav_file)

    winsound.PlaySound(str(audio_file), winsound.SND_FILENAME)

# Shared short-term memory for BlueBird and WhiteBird
conversation_history = []
MAX_HISTORY = 10
speech_queue = Queue()
VOICE_DIR = Path(__file__).resolve().parent.parent / "PortableAI" / "Piper" / "voices"

print("Loading BlueBird's voice...")
bluebird_voice = PiperVoice.load(
    str(VOICE_DIR / "en_US-ryan-medium.onnx")
)

print("Loading WhiteBird's voice...")
whitebird_voice = PiperVoice.load(
    str(VOICE_DIR / "en_US-amy-medium.onnx")
)

print("Both bird voices loaded.")

def speech_worker():
    while True:
        bird, message = speech_queue.get()

        try:
            speak(bird, message)
        except Exception as error:
            print(f"Speech error: {error}")
        finally:
            speech_queue.task_done()


speech_thread = threading.Thread(
    target=speech_worker,
    daemon=True
)

speech_thread.start()

def remember_viewer_fact(viewer_name, message):
    viewer = viewer_name.lower()
    text = message.lower().strip().rstrip(".!?")

    if viewer not in viewer_memory:
        viewer_memory[viewer] = {}

    if text.startswith("my favorite color is "):
        viewer_memory[viewer]["favorite_color"] = text.removeprefix(
            "my favorite color is "
        )
        save_viewer_memory()

    elif text.startswith("my favorite food is "):
        viewer_memory[viewer]["favorite_food"] = text.removeprefix(
            "my favorite food is "
        )
        save_viewer_memory()

def ask_ollama(message, bird, viewer_name, is_first_message=False):
    if bird == "BlueBird":
        personality = (
            "You are BlueBird, a playful male pet bird. "
            "You are mischievous, curious, funny, and a little cheeky. "
            "You love millet and showing off. "
            "WhiteBird is your clever female cage companion. "
            "You occasionally tease WhiteBird affectionately. "
        )
    else:
        personality = (
            "You are WhiteBird, a clever female pet bird. "
            "You are sweet, witty, confident, and sometimes sassy. "
            "You love sunflower seeds. "
            "BlueBird is your mischievous male cage companion. "
            "You enjoy teasing BlueBird back. "
        )

    recent_history = "\n".join(conversation_history[-MAX_HISTORY:])
    facts = viewer_memory.get(viewer_name.lower(), {})
    remembered_facts = "\n".join(
        f"{key.replace('_', ' ')}: {value}"
        for key, value in facts.items()
    )

    prompt = (
        personality
        + "\nSpeak naturally and conversationally.\n"
        + f"You are speaking directly to the viewer named {viewer_name}.\n"
        + "Do not use the viewer's name in your reply.\n"
        + "Never confuse the viewer with either bird.\n"
        + "Respond directly to the latest viewer message.\n"
        + "Use conversation history when relevant.\n"
        + (
            "A welcome with the viewer's name will come before your reply. "
            "Do not greet the viewer again. Keep your reply under 8 words.\n"
            if is_first_message else ""
        )
        + "Give one short sentence under 20 words.\n"
        + "Do not use stage directions or sound effects.\n"
        + "Do not say chirp or squawk.\n"
        + "Do not repeat earlier replies.\n"
        + f"Known facts about {viewer_name}:\n"
        + (remembered_facts or "None")
        + "\nRecent conversation:\n"
        + recent_history
        + f"\nViewer {viewer_name}: {message}\n"
        + f"{bird}:"
    )

    payload = {
        "model": "llama3.2-portable:latest",
        "prompt": prompt,
        "stream": False,
        "keep_alive": "8h",
        "options": {
            "num_predict": 50,
            "temperature": 0.4
        }
    }

    request = Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start = time.perf_counter()

    with urlopen(request, timeout=60) as response:
        result = json.load(response)

    elapsed = time.perf_counter() - start
    print(f"AI response time: {elapsed:.2f} seconds")

    return result["response"].strip()


def get_bluebird_reply(message):
    message = message.lower()
    if "millet" in message:
        return "Millet is my favorite!"
    elif "sleep" in message:
        return "One last chirp, then bedtime!"
    elif "hello" in message:
        return "Chirp! Glad you joined us!"
    return "Chirp! What is happening in chat?"

def get_whitebird_reply(message):
    message = message.lower()
    if "millet" in message:
        return "Save some millet for me!"
    elif "sleep" in message:
        return "Good night! Keep the cage quiet."
    elif "hello" in message:
        return "Hello! Welcome to our bird cage!"
    elif "sunflower" in message or "seeds" in message:
        return "Save some sunflower seeds for me!"
    return "Hello, everyone!"

def recall_viewer_fact(viewer_name, message):
    facts = viewer_memory.get(viewer_name.lower(), {})
    text = message.lower().strip().rstrip(".!?")

    if text == "what is my favorite color":
        color = facts.get("favorite_color")
        if color:
            return f"Your favorite color is {color}!"
        return "You haven't told me your favorite color yet!"

    if text == "what is my favorite food":
        food = facts.get("favorite_food")
        if food:
            return f"Your favorite food is {food}!"
        return "You haven't told me your favorite food yet!"

    return None

def build_reply(message, reply_count, viewer_name, is_first_message=False):
    bird = get_next_bird(reply_count)
    remembered_reply = recall_viewer_fact(viewer_name, message)

    if remembered_reply is not None:
        return bird, remembered_reply

    try:
        reply = ask_ollama(message, bird, viewer_name, is_first_message)

        if not reply:
            raise ValueError("Ollama returned an empty response.")

    except (OSError, ValueError, KeyError) as error:
        print(f"Ollama error: {error}")

        if isinstance(error, HTTPError):
           print(error.read().decode("utf-8"))

        print("Using canned reply as backup.")

        if bird == "BlueBird":
            reply = get_bluebird_reply(message)
        else:
            reply = get_whitebird_reply(message)

    return bird, reply

def send_chat_message(text):
    global last_chat_sent

    elapsed = time.monotonic() - last_chat_sent

    if elapsed < MIN_CHAT_INTERVAL:
        time.sleep(MIN_CHAT_INTERVAL - elapsed)

    body = {
        "broadcaster_id": "785787930",
        "sender_id": "1432299391",
        "message": text,
    }

    for attempt in range(2):
        request = Request(
            "https://api.twitch.tv/helix/chat/messages",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {credentials['access_token']}",
                "Client-Id": credentials["client_id"],
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=10) as response:
                result = json.load(response)

        except HTTPError as error:
            if error.code == 401 and attempt == 0:
                print("Chat token invalid. Renewing and retrying...")
                refresh_access_token()
                continue

            print("Chat send failed:", error.code)
            print(error.read().decode("utf-8"))
            return False

        sent = result["data"][0]

        if not sent["is_sent"]:
            print("Message not sent:", sent["drop_reason"])
            return False

        last_chat_sent = time.monotonic()
        return True

    return False

reply_count = 0

def chat_worker():
    global reply_count, conversation_history

    while True:
        viewer_name, message = chat_queue.get()

        try:
            viewer_key = viewer_name.casefold()
            is_first_message = (
                viewer_key not in viewers_seen_this_session
            )

            remember_viewer_fact(viewer_name, message)

            bird, reply = build_reply(
                message,
                reply_count,
                viewer_name,
                is_first_message,
            )

            if is_first_message:
                reply = f"Welcome, {viewer_name}! {reply}"

            outgoing = f"{bird} says to {viewer_name}: {reply}"

            if send_chat_message(outgoing):
                viewers_seen_this_session.add(viewer_key)

                print(f"[{time.strftime('%H:%M:%S')}] {outgoing}")
                speech_queue.put((bird, reply))

                reply_count += 1
                print(f"Chat messages answered: {reply_count}")

                conversation_history.append(
                    f"Viewer {viewer_name}: {message}"
                )
                conversation_history.append(
                    f"{bird}: {reply}"
                )
                conversation_history = conversation_history[-MAX_HISTORY:]

        except Exception as error:
            print(f"Chat worker error: {error}")

        finally:
            chat_queue.task_done()


chat_thread = threading.Thread(
    target=chat_worker,
    daemon=True
)

chat_thread.start()
try:
    while True:
        try:
            check_access_token()
            print("Connecting to Twitch...")

            with ExitStack() as connections:
                websocket = connections.enter_context(
                    connect("wss://eventsub.wss.twitch.tv/ws")
                )
                welcome = json.loads(websocket.recv(timeout=10))
                session = welcome["payload"]["session"]
                session_id = session["id"]
                receive_timeout = session["keepalive_timeout_seconds"] + 5

                print(f"Session ID: {session_id}")

                subscription = {
                    "type": "channel.chat.message",
                    "version": "1",
                    "condition": {
                        "broadcaster_user_id": "785787930",
                        "user_id": "1432299391",
                    },
                    "transport": {
                        "method": "websocket",
                        "session_id": session_id,
                    },
                }

                request = Request(
                    "https://api.twitch.tv/helix/eventsub/subscriptions",
                    data=json.dumps(subscription).encode("utf-8"),
                    headers={
                        "Authorization": (
                            f"Bearer {credentials['access_token']}"
                        ),
                        "Client-Id": credentials["client_id"],
                        "Content-Type": "application/json",
                    },
                    method="POST",
                )

                with urlopen(request, timeout=10) as response:
                    print("Subscription HTTP status:", response.status)

                print("Listening for chat. Press Ctrl+C to stop.")

                while True:
                    incoming = json.loads(
                        websocket.recv(timeout=receive_timeout)
                    )
                    message_type = incoming["metadata"]["message_type"]

                    if message_type == "notification":
                        event = incoming["payload"]["event"]
                        viewer_name = event["chatter_user_name"]
                        message = event["message"]["text"]

                        if viewer_name.lower() == "birds1952":
                            print("Skipping the bot's own message.")
                            continue

                        if not chat_queue.full():
                            chat_queue.put_nowait((viewer_name, message))
                            print(f"Queued message from {viewer_name}: {message}")
                        else:
                            print("Chat queue full. Message skipped.")
                    elif message_type == "session_reconnect":
                        print("Twitch requested a server handoff.")

                        reconnect_url = (
                            incoming["payload"]["session"]["reconnect_url"]
                        )

                        replacement = connections.enter_context(
                            connect(reconnect_url)
                        )

                        new_welcome = json.loads(
                            replacement.recv(timeout=10)
                        )

                        if (
                            new_welcome["metadata"]["message_type"]
                            != "session_welcome"
                        ):
                            raise OSError("Handoff welcome not received.")

                        websocket.close()
                        websocket = replacement

                        new_session = new_welcome["payload"]["session"]
                        receive_timeout = (
                            new_session["keepalive_timeout_seconds"] + 5
                        )

                        print("Server handoff complete. Still listening.")

                    elif message_type == "revocation":
                        status = incoming["payload"]["subscription"]["status"]
                        raise SystemExit(
                            f"Subscription revoked: {status}"
                        )

                    elif message_type != "session_keepalive":
                        print("Twitch event:", message_type)

        except HTTPError as error:
            if error.code == 401:
                print("Authorization rejected. Renewing...")
                refresh_access_token()
            elif error.code == 429 or error.code >= 500:
                print("Twitch temporarily unavailable:", error.code)
            else:
                print("Twitch request failed:", error.code)
                print(error.read().decode("utf-8"))
                raise SystemExit("Bot stopped.")

        except (ConnectionClosed, OSError, HTTPException) as error:
            print("Connection interrupted:", type(error).__name__)

        print("Reconnecting in 5 seconds...")
        time.sleep(5)

except KeyboardInterrupt:
    print("\nBird bot stopped.")