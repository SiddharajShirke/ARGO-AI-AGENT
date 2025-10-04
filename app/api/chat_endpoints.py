"""
Enhanced Chat API Endpoints with Persistent History
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime
import logging

from ..models.chat import ChatService, ChatSession, ChatMessage
from ..core.database import get_db_session
from ..agent.rag import rag_pipeline
from ..agent.multilingual import multilingual_processor

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v2/chat", tags=["chat"])

@router.post("/message")
async def send_chat_message(
    message_data: dict,
    db: Session = Depends(get_db_session)
):
    """Send message and get AI response with persistent storage"""
    
    try:
        query = message_data.get("query", "").strip()
        user_id = message_data.get("user_id", "anonymous")
        session_id = message_data.get("session_id")
        language = message_data.get("language", "en")
        region = message_data.get("region")
        
        if not query:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        chat_service = ChatService(db)
        
        # Get or create session
        if session_id:
            session = await chat_service.get_session(session_id)
            if not session:
                session = await chat_service.create_session(user_id, language)
        else:
            session = await chat_service.create_session(user_id, language)
        
        # Save user message
        user_message = await chat_service.save_message(
            session_id=session.session_id,
            content=query,
            sender="user",
            language=language,
            metadata={"region": region, "timestamp": datetime.utcnow().isoformat()}
        )
        
        # Process with RAG pipeline
        rag_response = await rag_pipeline.process_query(
            query=query,
            region=region,
            language=language,
            limit=10
        )
        
        # Save assistant response
        assistant_message = await chat_service.save_message(
            session_id=session.session_id,
            content=rag_response["response"],
            sender="assistant",
            language=language,
            metadata={
                "profiles_found": rag_response.get("profiles_found", 0),
                "processing_time": rag_response.get("metadata", {}).get("processing_time", 0),
                "data_sources": rag_response.get("metadata", {}).get("data_sources", [])
            }
        )
        
        return {
            "success": True,
            "session_id": session.session_id,
            "message_id": assistant_message.id,
            "response": rag_response["response"],
            "data_summary": rag_response.get("data_summary", []),
            "metadata": rag_response.get("metadata", {}),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Chat message processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history/{user_id}")
async def get_chat_history(
    user_id: str,
    session_id: str = None,
    limit: int = 50,
    db: Session = Depends(get_db_session)
):
    """Get chat history for user"""
    
    try:
        chat_service = ChatService(db)
        
        if session_id:
            # Get specific session messages
            messages = await chat_service.get_session_messages(session_id, limit)
            return {
                "success": True,
                "session_id": session_id,
                "messages": [msg.to_dict() for msg in messages]
            }
        else:
            # Get all user sessions
            sessions = await chat_service.get_user_sessions(user_id)
            return {
                "success": True,
                "sessions": [session.to_dict() for session in sessions]
            }
            
    except Exception as e:
        logger.error(f"Chat history retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/session/{session_id}")
async def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_db_session)
):
    """Delete chat session and all messages"""
    
    try:
        chat_service = ChatService(db)
        deleted = await chat_service.delete_session(session_id)
        
        if deleted:
            return {"success": True, "message": "Session deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
            
    except Exception as e:
        logger.error(f"Session deletion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/translate")
async def translate_message(translation_data: dict):
    """Translate message to different language"""
    
    try:
        text = translation_data.get("text", "")
        target_language = translation_data.get("target_language", "en")
        source_language = translation_data.get("source_language", "auto")
        
        if not text:
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        detected_lang, translated_text = await detect_and_translate(text, target_language)
        
        return {
            "success": True,
            "original_text": text,
            "translated_text": translated_text,
            "detected_language": detected_lang,
            "target_language": target_language
        }
        
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
