from sqlalchemy import Column, String, Text, DateTime, Index, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid
from database import Base

class ChatMessage(Base):
    """
    Represents a single message in a conversation.
    
    Now properly linked to a Conversation model with foreign key relationship.
    """
    __tablename__ = "chat_messages"
    
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False
    )
    
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey('conversations.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    role = Column(
        String(20),
        nullable=False
    )
    
    content = Column(
        Text,
        nullable=False
    )
    
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    
    conversation = relationship("Conversation", back_populates="messages")
    
    __table_args__ = (
        Index('idx_conversation_created', 'conversation_id', 'created_at'),
        Index('idx_conversation_role', 'conversation_id', 'role'),
    )
    
    def __repr__(self) -> str:
        return f"<ChatMessage(id={self.id}, conversation_id={self.conversation_id}, role='{self.role}')>"
    
    def to_dict(self) -> dict:
        return {
            'id': str(self.id),
            'conversation_id': str(self.conversation_id),
            'role': self.role,
            'content': self.content,
            'created_at': self.created_at.isoformat()
        }
    
    @classmethod
    def create_user_message(cls, conversation_id: str, content: str) -> 'ChatMessage':
        return cls(
            conversation_id=uuid.UUID(conversation_id),
            role='user',
            content=content
        )
    
    @classmethod
    def create_assistant_message(cls, conversation_id: str, content: str) -> 'ChatMessage':
        return cls(
            conversation_id=uuid.UUID(conversation_id),
            role='assistant',
            content=content
        )