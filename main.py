from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, UUID4, Field
from typing import List, Annotated
import logging
from contextlib import asynccontextmanager

from database import get_db_session, init_db
from services.conversation_service import ConversationService
from services.llm_service import LLMService

from fastapi.responses import FileResponse
import os

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and long-lived services on startup."""
    try:
        init_db()
        app.state.llm_service = LLMService()
        logger.info("Database initialized and LLM service created")
        yield
    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise
    finally:
        logger.info("Application shutdown")


app = FastAPI(
    title="LLM Chatbot API",
    description="A REST API for chatting with an LLM with conversation persistence",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: UUID4
    user_message: Annotated[str, Field(min_length=1)]


class ChatResponse(BaseModel):
    assistant_message: str
    session_id: str


class HealthResponse(BaseModel):
    status: str
    version: str


class ConversationResponse(BaseModel):
    id: str
    title: str
    message_count: int
    created_at: str
    updated_at: str
    is_active: bool


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: str


def get_conversation_service(
    request: Request,
    db_session=Depends(get_db_session),
) -> ConversationService:
    """Provide a ConversationService that reuses the app-scoped LLMService."""
    llm_service = request.app.state.llm_service
    return ConversationService(db_session, llm_service)


@app.get("/ui", include_in_schema=False)
def ui():
    file_path = os.path.join(os.path.dirname(__file__), "chatbot", "chat.html")
    return FileResponse(file_path)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="1.0.0")


@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ChatResponse:
    """
    Main chat endpoint:
    - Validates session_id (UUID via Pydantic)
    - Creates/loads conversation
    - Sends message to LLM with context
    - Stores messages in DB
    - Returns assistant response
    """
    try:
        logger.info(f"Processing chat request for session: {request.session_id}")
        assistant_message = await conversation_service.process_message(
            session_id=str(request.session_id),  
            user_message=request.user_message,
        )
        return ChatResponse(
            assistant_message=assistant_message,
            session_id=str(request.session_id),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing chat request: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error occurred while processing your request",
        )


@app.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    limit: int = 50,
    offset: int = 0,
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    """List all active conversations with pagination."""
    try:
        conversations = conversation_service.list_conversations(limit, offset)
        return [
            ConversationResponse(
                id=str(conv.id),
                title=conv.title,
                message_count=conv.message_count,
                created_at=conv.created_at.isoformat(),
                updated_at=conv.updated_at.isoformat(),
                is_active=conv.is_active,
            )
            for conv in conversations
        ]
    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve conversations")


@app.get("/conversations/{session_id}")
async def get_conversation(
    session_id: UUID4,
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    """Get a specific conversation with all its messages."""
    try:
        conversation = conversation_service.get_conversation(str(session_id))
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        return {
            "conversation": {
                "id": str(conversation.id),
                "title": conversation.title,
                "message_count": conversation.message_count,
                "created_at": conversation.created_at.isoformat(),
                "updated_at": conversation.updated_at.isoformat(),
                "is_active": conversation.is_active,
            },
            "messages": [
                {
                    "id": str(msg.id),
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat(),
                }
                for msg in conversation.messages
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve conversation")


@app.delete("/conversations/{session_id}")
async def delete_conversation(
    session_id: UUID4,
    conversation_service: ConversationService = Depends(get_conversation_service),
):
    """Soft delete a conversation (marks as inactive)."""
    try:
        deleted = conversation_service.delete_conversation(str(session_id))
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"message": "Conversation deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete conversation")


@app.get("/", include_in_schema=False)
def home():
    return HTMLResponse('<p>API running — see <a href="/docs">/docs</a>.</p>')


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
