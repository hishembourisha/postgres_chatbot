from sqlalchemy.orm import Session
from typing import List
import logging
import uuid
from models.message import ChatMessage
from services.llm_service import BaseLLMService

logger = logging.getLogger(__name__)

class ChatService:
    """Service class handling chat business logic."""
    
    def __init__(self, db_session: Session, llm_service: BaseLLMService):
        self.db_session = db_session
        self.llm_service = llm_service
    
    async def process_message(self, session_id: str, user_message: str) -> str:
        try:
            user_msg = ChatMessage.create_user_message(session_id, user_message)
            self.db_session.add(user_msg)
            self.db_session.commit()
            
            chat_history = self._get_session_messages(session_id)
            
            formatted_messages = self.llm_service.format_messages_for_llm(chat_history)
            assistant_response = await self.llm_service.generate_response(formatted_messages)
            
            assistant_msg = ChatMessage.create_assistant_message(session_id, assistant_response)
            self.db_session.add(assistant_msg)
            self.db_session.commit()
            
            return assistant_response
            
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Error processing message: {e}")
            raise
    
    def _get_session_messages(self, session_id: str) -> List[ChatMessage]:
        try:
            session_uuid = uuid.UUID(session_id)
            messages = (
                self.db_session.query(ChatMessage)
                .filter(ChatMessage.conversation_id == session_uuid)  
                .order_by(ChatMessage.created_at)
                .all()
            )
            return messages
        except Exception as e:
            logger.error(f"Database error: {e}")
            raise