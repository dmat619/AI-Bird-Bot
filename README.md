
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
