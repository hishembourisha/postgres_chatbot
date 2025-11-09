from sqlalchemy import Column, Integer, Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid

from database import Base


class Conversation(Base):
    """
    Represents a complete conversation session.

    Stores:
    - title/description
    - message_count
    - active flag
    - created/updated timestamps
    """
    __tablename__ = "conversations"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    title = Column(String(200), nullable=True, default="New Conversation")
    description = Column(Text, nullable=True)

    message_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    messages = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )

    def __repr__(self) -> str:
        return f"<Conversation(id={self.id}, title='{self.title}', messages={self.message_count})>"

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "title": self.title,
            "description": self.description,
            "message_count": self.message_count,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def create_new(cls, conversation_id: uuid.UUID, title: str | None = None) -> "Conversation":
        """Factory method to create a new conversation."""
        return cls(
            id=conversation_id,
            title=title or "New Conversation",
            message_count=0,
            is_active=True,
        )

    def increment_message_count(self):
        """Increment message count and update timestamp (defensive against legacy NULLs)."""
        self.message_count = (self.message_count or 0) + 1
        self.updated_at = datetime.now(timezone.utc)

    def generate_title_from_first_message(self, first_message: str) -> str:
        """Auto-generate title from first user message."""
        return (first_message[:47] + "...") if len(first_message) > 50 else first_message
