from sqlalchemy.orm import Session
from typing import List, Optional
import logging
import uuid

from models.conversation import Conversation
from models.message import ChatMessage
from services.llm_service import BaseLLMService

logger = logging.getLogger(__name__)


class ConversationService:
    """
    Service for managing conversations and their messages.

    - Creating new conversations
    - Loading existing conversations
    - Managing conversation metadata
    - Coordinating with LLM service
    """

    def __init__(self, db_session: Session, llm_service: BaseLLMService):
        self.db_session = db_session
        self.llm_service = llm_service

    async def process_message(self, session_id: str, user_message: str) -> str:
        """Process a message within a conversation context."""
        try:
            conversation = self._get_or_create_conversation(session_id)

            if conversation.message_count == 0:
                conversation.title = conversation.generate_title_from_first_message(user_message)

            user_msg = ChatMessage.create_user_message(session_id, user_message)
            self.db_session.add(user_msg)
            conversation.increment_message_count()
            
            self.db_session.commit()

            messages = self._get_conversation_messages(session_id)

            formatted_messages = self.llm_service.format_messages_for_llm(messages)
            assistant_response = await self.llm_service.generate_response(formatted_messages)

            assistant_msg = ChatMessage.create_assistant_message(session_id, assistant_response)
            self.db_session.add(assistant_msg)
            conversation.increment_message_count()

            self.db_session.commit()
            logger.info(f"Processed message for conversation {session_id}")
            return assistant_response

        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Error processing message: {e}")
            raise

    def _get_or_create_conversation(self, session_id: str) -> Conversation:
        """Get existing conversation or create a new one."""
        session_uuid = uuid.UUID(session_id)
        conversation = (
            self.db_session.query(Conversation)
            .filter(Conversation.id == session_uuid)
            .first()
        )

        if not conversation:
            conversation = Conversation.create_new(session_uuid)
            self.db_session.add(conversation)
            logger.info(f"Created new conversation: {session_id}")

        return conversation

    def _get_conversation_messages(self, session_id: str) -> List[ChatMessage]:
        """Get all messages for a conversation."""
        session_uuid = uuid.UUID(session_id)
        messages = (
            self.db_session.query(ChatMessage)
            .filter(ChatMessage.conversation_id == session_uuid)
            .order_by(ChatMessage.created_at)
            .all()
        )

        return messages

    def get_conversation(self, session_id: str) -> Optional[Conversation]:
        """Get conversation with all its messages."""
        try:
            session_uuid = uuid.UUID(session_id)
            return (
                self.db_session.query(Conversation)
                .filter(Conversation.id == session_uuid)
                .first()
            )
        except Exception as e:
            logger.error(f"Error getting conversation: {e}")
            return None

    def list_conversations(self, limit: int = 50, offset: int = 0) -> List[Conversation]:
        """List all active conversations with pagination."""
        return (
            self.db_session.query(Conversation)
            .filter(Conversation.is_active)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )

    def delete_conversation(self, session_id: str) -> bool:
        """Soft delete a conversation."""
        try:
            session_uuid = uuid.UUID(session_id)
            conversation = (
                self.db_session.query(Conversation)
                .filter(Conversation.id == session_uuid)
                .first()
            )

            if conversation:
                conversation.is_active = False
                self.db_session.commit()
                return True

            return False

        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Error deleting conversation: {e}")
            raise
