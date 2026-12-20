
# AI Bird Bot

An interactive AI-powered Twitch chatbot that brings two virtual bird personalities to life through real-time conversation, persistent viewer memory, and speech synthesis.

## Project Overview

AI Bird Bot combines local artificial intelligence, live streaming technology, and natural language processing to create an interactive entertainment experience on Twitch.

The bot features two distinct personalities:

- **BlueBird:** A mischievous male bird who loves millet.
- **WhiteBird:** A witty female bird who loves sunflower seeds.

The birds alternate responses to viewers, maintain individual personalities, and speak using distinct synthesized voices.

## Features

- Real-time Twitch chat integration
- Locally hosted large language model
- Character-based prompt engineering
- Persistent viewer memory
- Conversation history management
- Independent text-to-speech voices
- Multithreaded message and speech processing
- Automatic OAuth token renewal
- WebSocket reconnection handling
- Chat rate limiting
- Fallback responses when AI is unavailable

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Ollama | Local AI inference |
| Llama 3.2 | Natural language generation |
| Piper TTS | Voice synthesis |
| Twitch EventSub | Real-time chat events |
| WebSockets | Live event communication |
| OAuth 2.0 | Authentication |
| JSON | Persistent data storage |
| Git and GitHub | Version control |
| OBS Studio | Live streaming integration |

## System Architecture

Twitch Chat
    |
    v
Twitch EventSub / WebSocket
    |
    v
Message Processing Queue
    |
    v
Viewer Memory + Conversation History
    |
    v
Character Prompt + Ollama LLM
    |
    v
Generated AI Response
    |
    +--> Twitch Chat
    |
    +--> Speech Queue --> Piper TTS --> OBS Studio

## Installation and Configuration

### Prerequisites

- Windows 10 or 11
- Python 3.13
- Git
- Ollama
- A Twitch broadcaster account
- A Twitch bot account
- Twitch developer application credentials
- OBS Studio (optional, for live streaming)

### 1. Clone the Repository

```bash
git clone https://github.com/dmat619/AI-Bird-Bot.git
cd AI-Bird-Bot
```

### 2. Install Python Dependencies

Creating a virtual environment is recommended.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

These commands are intended for Git Bash on Windows.

### 3. Configure Ollama

Install Ollama from https://ollama.com/

Download the Llama 3.2 model:

```bash
ollama pull llama3.2
```

Ensure the Ollama server is running before starting the bot.

The original project uses a custom portable model named
`llama3.2-portable:latest`. If using a different model,
update the model name in `bird_bot_twitch.py` to match
the installed Ollama model.

### 4. Install Piper Voice Models

Download the Ryan and Amy medium-quality voice models
and their accompanying JSON configuration files.

- Ryan: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ryan/medium
- Amy: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/amy/medium

The current project expects the following folder structure:

```text
Project Parent Directory/
├── AI-Bird-Bot/
│   ├── bird_bot_twitch.py
│   └── requirements.txt
└── PortableAI/
    └── Piper/
        └── voices/
            ├── en_US-ryan-medium.onnx
            ├── en_US-ryan-medium.onnx.json
            ├── en_US-amy-medium.onnx
            └── en_US-amy-medium.onnx.json
```

Alternatively, update `VOICE_DIR` in the Python source
to point to the location of the downloaded voices.

### 5. Configure Twitch Authentication

Register an application through the Twitch Developer Console.

Obtain a refreshable user access token for the bot
account with the following permissions:

- user:read:chat
- user:write:chat

Create a local file named `bird_credentials.json`
in the AI-Bird-Bot directory.

```json
{
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "access_token": "YOUR_ACCESS_TOKEN",
    "refresh_token": "YOUR_REFRESH_TOKEN"
}
```

Replace the placeholders with your own credentials.

For authentication instructions, see:
https://dev.twitch.tv/docs/authentication/

Never publish or commit your authentication credentials.

### 6. Configure Twitch Account Settings

The current implementation contains account-specific
settings in `bird_bot_twitch.py`.

Before running the bot on another Twitch channel,
update the following values:

- Broadcaster user ID
- Bot user ID
- Bot username

Moving these settings into a separate configuration
file is planned for a future release.

### 7. Start the Bird Bot

Ensure Ollama is running, then execute:

```bash
python bird_bot_twitch.py
```

When the console displays `Listening for chat`,
send a test message in the configured Twitch channel.

Press Ctrl+C to stop the bot.

## Security and Privacy

Authentication credentials and private viewer memory are excluded from version control using .gitignore.

The language model runs locally through Ollama, reducing dependence on external AI services.

## Project Status

Active development.

Core chat interaction, local AI inference, persistent memory, voice synthesis, and Twitch integration have been implemented.

## Future Development

- Improved long-term conversation memory
- Enhanced character consistency
- Automated testing
- Performance optimization
- Simplified installation and configuration
- Expanded documentation

## Live Demonstration

- Twitch channel: https://www.twitch.tv/exilemelody
- Daily streaming hours: 6:00 PM – 7:00 PM Pacific Time (PT)
- Additional streams at various times throughout the day.

## Author

Developed by dmat619 as a practical AI engineering project demonstrating local language model integration, real-time APIs, concurrent programming, and conversational AI.
