"""
Chat History Database Models
Persistent storage for user conversations
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import json

Base = declarative_base()

class ChatSession(Base):
    __tablename__ = 'chat_sessions'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(255), unique=True, nullable=False)
    user_id = Column(String(255), nullable=False, index=True)
    language = Column(String(10), default='en')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationship to messages
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")
    
    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "language": self.language,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_active": self.is_active,
            "message_count": len(self.messages)
        }

class ChatMessage(Base):
    __tablename__ = 'chat_messages'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(255), ForeignKey('chat_sessions.session_id'), nullable=False)
    content = Column(Text, nullable=False)
    sender = Column(String(20), nullable=False)  # 'user' or 'assistant'
    language = Column(String(10), default='en')
    metadata = Column(Text)  # JSON string for additional data
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to session
    session = relationship("ChatSession", back_populates="messages")
    
    def to_dict(self):
        metadata_dict = {}
        if self.metadata:
            try:
                metadata_dict = json.loads(self.metadata)
            except:
                pass
        
        return {
            "id": self.id,
            "session_id": self.session_id,
            "content": self.content,
            "sender": self.sender,
            "language": self.language,
            "metadata": metadata_dict,
            "created_at": self.created_at.isoformat()
        }
    
    def set_metadata(self, metadata_dict: dict):
        """Set metadata as JSON string"""
        self.metadata = json.dumps(metadata_dict)
    
    def get_metadata(self) -> dict:
        """Get metadata as dictionary"""
        if self.metadata:
            try:
                return json.loads(self.metadata)
            except:
                return {}
        return {}

# Chat service functions
class ChatService:
    def __init__(self, db_session):
        self.db = db_session
    
    async def create_session(self, user_id: str, language: str = 'en') -> ChatSession:
        """Create new chat session"""
        import uuid
        
        session = ChatSession(
            session_id=str(uuid.uuid4()),
            user_id=user_id,
            language=language
        )
        
        self.db.add(session)
        self.db.commit()
        return session
    
    async def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Get chat session by ID"""
        return self.db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
    
    async def get_user_sessions(self, user_id: str) -> List[ChatSession]:
        """Get all sessions for user"""
        return self.db.query(ChatSession).filter(
            ChatSession.user_id == user_id,
            ChatSession.is_active == True
        ).order_by(ChatSession.updated_at.desc()).all()
    
    async def save_message(self, 
                          session_id: str, 
                          content: str, 
                          sender: str,
                          language: str = 'en',
                          metadata: dict = None) -> ChatMessage:
        """Save message to session"""
        
        message = ChatMessage(
            session_id=session_id,
            content=content,
            sender=sender,
            language=language
        )
        
        if metadata:
            message.set_metadata(metadata)
        
        self.db.add(message)
        
        # Update session timestamp
        session = await self.get_session(session_id)
        if session:
            session.updated_at = datetime.utcnow()
        
        self.db.commit()
        return message
    
    async def get_session_messages(self, session_id: str, limit: int = 50) -> List[ChatMessage]:
        """Get messages for session"""
        return self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.created_at.asc()).limit(limit).all()
    
    async def delete_session(self, session_id: str) -> bool:
        """Delete chat session and all messages"""
        session = await self.get_session(session_id)
        if session:
            self.db.delete(session)
            self.db.commit()
            return True
        return False
