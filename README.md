# LLM Chatbot with Session History

A FastAPI-based chatbot that integrates with OpenAI's GPT models and persists conversation history in PostgreSQL.

## Features

- Session-based chat with conversation history
- PostgreSQL database for message persistence
- Web UI for chatting and conversation management
- Docker Compose deployment
- OpenAI GPT integration

## Architecture

- **Backend**: FastAPI (Python web framework) with SQLAlchemy ORM (Object-Relational Mapping tool for database operations)
- **Database**: PostgreSQL with proper relational design
- **Frontend**: Vanilla HTML/CSS/JavaScript (no frameworks)
- **LLM Integration**: OpenAI ChatCompletion API (Large Language Model for generating responses)
- **Deployment**: Docker Compose (container orchestration tool)

## Quick Start

1. **Environment Setup**
   ```bash
   echo "OPENAI_API_KEY=your_api_key_here" > .env
   ```

2. **Run with Docker Compose**
   ```bash
   docker compose up --build
   ```

3. **Access the Application**
   - Web UI: http://localhost:8000/ui
   - API Documentation: http://localhost:8000/docs

## API Endpoints

- `POST /chat` - Send message and get LLM response
- `GET /conversations` - List all conversations
- `GET /conversations/{id}` - Get specific conversation with messages
- `DELETE /conversations/{id}` - Delete conversation

## Database Schema

**Conversations Table:**
- `id` (UUID, Primary Key)
- `title` (String, auto-generated from first message)
- `message_count` (Integer)
- `created_at`, `updated_at` (Timestamps)
- `is_active` (Boolean, for soft deletion)

**Messages Table:**
- `id` (UUID, Primary Key)
- `conversation_id` (UUID, Foreign Key)
- `role` ('user' or 'assistant')
- `content` (Text)
- `created_at` (Timestamp)

## Configuration

Environment variables:
- `OPENAI_API_KEY` - Required for LLM integration
- `DATABASE_URL` - PostgreSQL connection string
- `OPENAI_MODEL` - Model name (default: gpt-4.1)
- `OPENAI_MAX_TOKENS` - Response limit (default: 1500)
- `OPENAI_TEMPERATURE` - Model creativity (default: 0.3)

## Development

The codebase follows clean architecture principles:
- **Models**: Database entities (`models/`)
- **Services**: Business logic (`services/`)
- **API**: FastAPI endpoints (`main.py`)
- **Database**: Connection and configuration (`database.py`)

Session management uses UUID-based conversation IDs provided by the client.