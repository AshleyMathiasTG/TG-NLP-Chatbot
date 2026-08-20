"""
FastAPI Application: LangGraph NL-SQL Chatbot
Main application entry point with API endpoints.
"""
import asyncio
import re
import uuid
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Resolve langchain_openai.ChatOpenAI forward references (BaseCache, Callbacks)
# so the first instantiation doesn't raise PydanticUserError. This is a
# known issue with langchain-openai==0.2.8 + pydantic>=2.10.
def _rebuild_chat_openai() -> None:
    try:
        from langchain_core.caches import BaseCache  # noqa: F401
        from langchain_core.callbacks import Callbacks  # noqa: F401
        from langchain_openai import ChatOpenAI
        ChatOpenAI.model_rebuild()
    except Exception as ex:
        logging.getLogger("app.main").warning(
            "Could not rebuild ChatOpenAI forward refs: %s", ex
        )


_rebuild_chat_openai()

from app.langgraph_workflow import process_chat_request
from app.config import db_config, llm_config

# Configure logging based on environment
if os.getenv("DEBUG", "false").lower() == "true":
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)
logger.info("RAG API: GET/DELETE /api/rag/documents, POST /api/rag/upload")

# Request/Response Models
class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    text: str
    preferred_language: Optional[str] = None
    use_rag: Optional[bool] = False
    # None: use configured default; True/False: explicit per-request override
    use_reranker: Optional[bool] = None

class ChatResponse(BaseModel):
    session_id: str
    reply: str
    sql: str
    chart_data: Optional[Dict[str, Any]] = None  # Chart.js payload (react-chartjs-2)
    chart_title: Optional[str] = None
    error: Optional[str] = None
    results: Optional[List[Dict[str, Any]]] = None
    followup_questions: Optional[List[str]] = None
    answer_source: Optional[str] = "database"
    rag_sources: Optional[List[Dict[str, Any]]] = None

class RagDocumentInfo(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    uploaded_at: str
    chunking_strategy: Optional[str] = None

class RagDocumentsResponse(BaseModel):
    documents: List[RagDocumentInfo]
    rag_enabled: bool
    reranking_enabled: bool = False
    chunking_strategies: List[str] = []
    default_chunking_strategy: str = "fixed"

class RagUploadResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    uploaded_at: str
    chunking_strategy: Optional[str] = None
    message: str

class HealthResponse(BaseModel):
    status: str
    message: str

class SessionResponse(BaseModel):
    session_id: str
    title: str
    last_message: str
    message_count: int
    last_activity: str

class SessionsListResponse(BaseModel):
    sessions: List[SessionResponse]

class NewSessionResponse(BaseModel):
    session_id: str
    reply: str
    sql: str
    chart_data: Optional[Dict[str, Any]] = None
    chart_title: Optional[str] = None
    error: Optional[str] = None
    results: Optional[List[Dict[str, Any]]] = None
    is_greeting: bool = True
    followup_questions: Optional[List[str]] = None

class MessagesResponse(BaseModel):
    session_id: str
    messages: List[Dict[str, Any]]

class DeleteResponse(BaseModel):
    message: str
    session_id: str

class AccuracyResponse(BaseModel):
    total_requests: int
    successful_responses: int
    response_rate_percentage: float
    accuracy_validated_responses: int
    accuracy_validation_rate_percentage: float
    chart_requests: int
    successful_charts: int
    chart_success_rate_percentage: float
    average_accuracy_score: float
    system_status: str

class TranscribeRequest(BaseModel):
    audio: str
    language: Optional[str] = None

class TranscribeResponse(BaseModel):
    text: str
    language: Optional[str] = None

class DownloadRequest(BaseModel):
    results: List[Dict[str, Any]]
    filename: Optional[str] = None

class RootResponse(BaseModel):
    message: str
    version: str
    docs: str

# In-memory session storage (replace with database in production)
SESSION_STORE: Dict[str, List[Dict[str, Any]]] = {}

# No longer using LLM-based dynamic questions, so no cache needed

# Session cleanup mechanism
import threading
import time
from datetime import datetime, timedelta

def cleanup_old_sessions():
    """Clean up sessions older than 24 hours with enhanced memory management."""
    while True:
        try:
            current_time = datetime.now()
            cutoff_time = current_time - timedelta(hours=24)
            
            # Limit session store size to prevent memory exhaustion
            if len(SESSION_STORE) > 1000:  # Max 1000 sessions
                logger.warning(f"Session store size limit reached: {len(SESSION_STORE)} sessions")
                # Remove oldest sessions first - create a copy to avoid race conditions
                try:
                    sorted_sessions = sorted(list(SESSION_STORE.items()), 
                                           key=lambda x: x[1][-1].get("timestamp", "") if x[1] else "")
                    for session_id, _ in sorted_sessions[:len(SESSION_STORE)-500]:
                        try:
                            del SESSION_STORE[session_id]
                            logger.info(f"Removed session due to size limit: {session_id}")
                        except KeyError:
                            pass  # Session already removed by another thread
                except Exception as e:
                    logger.error(f"Error sorting sessions for cleanup: {e}")
            
            sessions_to_remove = []
            # Create a copy of items to avoid RuntimeError during iteration
            for session_id, messages in list(SESSION_STORE.items()):
                if messages:
                    try:
                        last_message = messages[-1]
                        last_activity = datetime.fromisoformat(last_message.get('timestamp', current_time.isoformat()))
                        if last_activity < cutoff_time:
                            sessions_to_remove.append(session_id)
                    except (ValueError, KeyError, IndexError) as e:
                        logger.warning(f"Error processing session {session_id}: {e}")
                        # Remove malformed sessions
                        sessions_to_remove.append(session_id)
            
            for session_id in sessions_to_remove:
                try:
                    del SESSION_STORE[session_id]
                    logger.info(f"Cleaned up old session: {session_id}")
                except KeyError:
                    pass  # Session already removed
            
            if sessions_to_remove:
                logger.info(f"Cleaned up {len(sessions_to_remove)} old sessions")
                
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")
            # Continue running even if cleanup fails
        
        # Sleep for 1 hour before next cleanup with error handling
        try:
            time.sleep(3600)
        except KeyboardInterrupt:
            logger.info("Cleanup thread interrupted, shutting down")
            break
        except Exception as e:
            logger.error(f"Error in cleanup thread sleep: {e}")
            # If sleep fails, wait a shorter time and continue
            try:
                time.sleep(60)  # Wait 1 minute and try again
            except:
                logger.error("Cleanup thread cannot sleep, exiting")
                break

# Start cleanup thread in background
cleanup_thread = threading.Thread(target=cleanup_old_sessions, daemon=True)
cleanup_thread.start()

# Health monitoring is handled by the health endpoint

# Accuracy monitoring (replace with database in production)
ACCURACY_METRICS: Dict[str, Any] = {
    "total_requests": 0,
    "successful_responses": 0,
    "accuracy_validated_responses": 0,
    "chart_requests": 0,
    "successful_charts": 0,
    "average_accuracy_score": 0.0,
    "recent_accuracy_scores": []
}

def store_message(session_id: str, message: Dict[str, Any]) -> None:
    """Store a message in the session store."""
    if session_id not in SESSION_STORE:
        SESSION_STORE[session_id] = []
    SESSION_STORE[session_id].append(message)

def get_session_messages(session_id: str) -> List[Dict[str, Any]]:
    """Get all messages for a session."""
    return SESSION_STORE.get(session_id, [])

def get_active_sessions() -> SessionsListResponse:
    """Get list of active sessions with metadata and meaningful titles."""
    sessions = []
    for session_id, messages in SESSION_STORE.items():
        if messages:
            last_message = messages[-1] if messages else {}
            
            # Generate meaningful title from first user message
            title = generate_session_title(messages)
            
            sessions.append(SessionResponse(
                session_id=session_id,
                title=title,
                last_message=last_message.get("user") or last_message.get("reply", "")[:50] + "...",
                message_count=len(messages),
                last_activity=last_message.get("timestamp", "")
            ))
    return SessionsListResponse(sessions=sessions)

def generate_session_title(messages: List[Dict[str, Any]]) -> str:
    """Generate a meaningful title for a session based on the first user message."""
    # Find the first user message (skip greeting)
    first_user_message = None
    for message in messages:
        if message.get("user") and not message.get("is_greeting"):
            first_user_message = message.get("user")
            break
    
    if not first_user_message:
        return "New Chat"
    
    # Generate title based on the first user message
    user_text = first_user_message.strip()
    
    # If it's a greeting or very short, use a default
    if len(user_text or "") < 3 or (user_text or "").lower() in ["hi", "hello", "hey", "hi there", "hello there"]:
        return "New Chat"
    
    # Clean up the title
    title = (user_text or "").replace("\n", " ").replace("\r", " ")
    
    # Create more meaningful titles based on content
    title_lower = title.lower()
    
    # Chart/visualization requests
    import re
    chart_words = ["chart", "graph", "plot", "visualize", "pie", "bar", "line", "scatter"]
    chart_match = any(re.search(r'\b' + re.escape(word) + r'\b', title_lower) for word in chart_words)
    if chart_match:
        if "employee" in title_lower or "worker" in title_lower or "staff" in title_lower:
            return "Employee Charts"
        elif "production" in title_lower:
            return "Production Charts"
        elif "task" in title_lower:
            return "Task Charts"
        else:
            return "Data Visualization"
    
    # Data analysis requests
    data_words = ["show me", "display", "list", "find", "get"]
    data_match = any(re.search(r'\b' + re.escape(word) + r'\b', title_lower) for word in data_words)
    if data_match:
        if "employee" in title_lower or "worker" in title_lower or "staff" in title_lower:
            return "Employee Data"
        elif "production" in title_lower:
            return "Production Data"
        elif "task" in title_lower:
            return "Task Data"
        elif "plant" in title_lower or "facility" in title_lower:
            return "Plant Information"
        else:
            return "Data Query"
    
    # Count/analysis requests
    count_words = ["count", "how many", "total", "sum", "average"]
    count_match = any(re.search(r'\b' + re.escape(word) + r'\b', title_lower) for word in count_words)
    if count_match:
        if "employee" in title_lower or "worker" in title_lower or "staff" in title_lower:
            return "Employee Analysis"
        elif "production" in title_lower:
            return "Production Analysis"
        elif "task" in title_lower:
            return "Task Analysis"
        else:
            return "Data Analysis"
    
    # Multi-part requests
    multipart_words = ["and then", "then create", "then show", "then make"]
    multipart_match = any(re.search(r'\b' + re.escape(word) + r'\b', title_lower) for word in multipart_words)
    if multipart_match:
        return "Multi-step Query"
    
    # Truncate if too long
    if len(title or "") > 50:
        title = title[:47] + "..."
    
    return title

# Debug: Log API key status (without exposing the actual key)
api_key = os.getenv("OPENAI_API_KEY", "")
if api_key:
    logger.info(f"OpenAI API key loaded: {api_key[:10]}...")
else:
    logger.warning("No OpenAI API key found in environment variables")

# Create FastAPI app
app = FastAPI(
    title="NL-SQL Chatbot",
    description="LangGraph-based Natural Language to SQL Chatbot",
    version="1.0.0"
)

# Configure CORS based on environment
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3001").split(",")
if os.getenv("DEBUG", "false").lower() == "true":
    cors_origins = ["*"]  # Allow all origins in development

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# API Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        message="NL-SQL Chatbot is running"
    )

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Main chat endpoint for processing natural language queries.
    
    Args:
        request: Chat request with session_id and message
        
    Returns:
        Chat response with reply, SQL, and optional chart
    """
    try:
        # Validate request
        if not request or not hasattr(request, 'text'):
            raise HTTPException(status_code=400, detail="Invalid request format")
        
        # Validate input text
        if not request.text or not isinstance(request.text, str):
            raise HTTPException(status_code=400, detail="Invalid text input")
        
        # Enhanced input validation and sanitization
        text = request.text.strip()
        if len(text) > 10000:  # Limit text length
            raise HTTPException(status_code=400, detail="Text too long (max 10000 characters)")
        
        if not text:
            raise HTTPException(status_code=400, detail="Empty text input")
        
        # Additional security validation
        import re
        # Remove potentially dangerous characters
        sanitized_text = re.sub(r'[<>"\']', '', text)
        if not sanitized_text:
            raise HTTPException(status_code=400, detail="Text contains only invalid characters")
        
        # Validate session ID format if provided
        if request.session_id and not re.match(r'^[a-zA-Z0-9\-_]+$', request.session_id):
            raise HTTPException(status_code=400, detail="Invalid session ID format")
        
        text = sanitized_text
        
        # Update accuracy metrics safely (thread-safe increment)
        try:
            import threading
            if not hasattr(ACCURACY_METRICS, '_lock'):
                ACCURACY_METRICS['_lock'] = threading.Lock()
            
            with ACCURACY_METRICS.get('_lock', threading.Lock()):
                ACCURACY_METRICS["total_requests"] = ACCURACY_METRICS.get("total_requests", 0) + 1
        except Exception as e:
            logger.warning(f"Could not update accuracy metrics: {e}")
            # Continue processing even if metrics fail
            pass
        
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Validate session ID format
        if request.session_id and not isinstance(request.session_id, str):
            raise HTTPException(status_code=400, detail="Invalid session ID format")
        
        if request.session_id and len(request.session_id) > 100:
            raise HTTPException(status_code=400, detail="Session ID too long")
        
        logger.info(f"Processing chat request for session {session_id}")
        
        # Store user message
        user_message = {
            "user": request.text,
            "bot": None,
            "sql": None,
            "chart_data": None,
            "error": None,
            "results": None,
            "timestamp": datetime.now().isoformat()
        }
        store_message(session_id, user_message)

        # Only pass preferred language if it's not 'auto'
        preferred_lang = request.preferred_language if request.preferred_language != 'auto' else None

        # --- Smalltalk short-circuit ---------------------------------------
        # If the user is just greeting / thanking / saying bye, skip the
        # SQL workflow entirely and respond instantly. We still persist
        # the turn to Redis (best-effort) for context.
        try:
            from app.smalltalk import (
                detect_smalltalk,
                smalltalk_reply,
                smalltalk_suggestions,
            )
            smalltalk_kind = detect_smalltalk(text)
        except Exception as e:
            logger.warning(f"smalltalk detection failed, falling through: {e}")
            smalltalk_kind = None

        if smalltalk_kind and not request.use_rag:
            reply_text = smalltalk_reply(smalltalk_kind, preferred_lang)
            suggestions = smalltalk_suggestions(preferred_lang)

            bot_message = {
                "user": None,
                "bot": reply_text,
                "sql": "",
                "chart_data": None,
                "chart_title": None,
                "error": None,
                "results": None,
                "followup_questions": suggestions,
                "answer_source": "smalltalk",
                "rag_sources": None,
                "timestamp": datetime.now().isoformat(),
            }
            store_message(session_id, bot_message)

            try:
                from app.redis_memory import save_conversation_turn
                asyncio.create_task(
                    save_conversation_turn(session_id, request.text, reply_text)
                )
            except Exception as redis_err:
                logger.warning(f"smalltalk redis persist failed: {redis_err}")

            return ChatResponse(
                session_id=session_id,
                reply=reply_text,
                sql="",
                chart_data=None,
                chart_title=None,
                error=None,
                results=None,
                followup_questions=suggestions,
                answer_source="smalltalk",
                rag_sources=None,
            )

        # Process through LangGraph workflow
        result = process_chat_request(
            session_id,
            request.text,
            preferred_lang,
            use_rag=bool(request.use_rag),
            use_reranker=request.use_reranker,
        )
        
        # Check if we got a valid response
        reply = result.get("reply", "").strip()
        if not reply:
            # Use comprehensive classification system as fallback
            try:
                from nodes.llm_nodes import classify_and_handle_question, validate_response_accuracy, enhance_response_with_accuracy_validation
                from nodes.schema_fetch import get_schema
                from nodes.memory_hooks import get_conversation_context
                
                # Get schema for classification
                try:
                    schema_dict, _ = get_schema()
                except Exception as e:
                    logger.error(f"Could not get schema: {e}")
                    schema_dict = {}
                
                # Get conversation context
                try:
                    context = get_conversation_context(session_id, limit=3)
                except Exception as e:
                    logger.error(f"Could not get conversation context: {e}")
                    context = ""
                
                # Classify and handle the question
                sql_query, chart_spec, explanation, question_type = classify_and_handle_question(
                    request.text, context, schema_dict
                )
                
                if explanation:
                    # Apply accuracy validation and enhancement
                    enhanced_sql, enhanced_chart, enhanced_explanation = enhance_response_with_accuracy_validation(
                        request.text, sql_query or "", chart_spec, explanation, schema_dict
                    )
                    
                    reply = enhanced_explanation
                    # Update result with classification response
                    result["reply"] = reply
                    result["sql"] = enhanced_sql
                    # Fallback path doesn't build chart_data; surface raw spec for debugging only.
                    result["chart_spec"] = enhanced_chart
                    result["chart_data"] = None
                    result["error"] = None
                    result["accuracy_validated"] = True
                else:
                    # Final fallback
                    reply = "I'm here to help you explore your database. You can ask me to show data, create reports, or answer questions about your data. What would you like to know?"
                    
            except ImportError as e:
                logger.error(f"Could not import required modules: {e}")
                reply = "I'm experiencing technical difficulties. Please try again later."
            except Exception as e:
                logger.error(f"Error in fallback classification: {e}")
                # Final fallback
                reply = "I'm here to help you explore your database. You can ask me to show data, create reports, or answer questions about your data. What would you like to know?"
            
            # Update the result with the fallback response
            result["reply"] = reply
            result["sql"] = ""
            result["chart_data"] = None
            result["error"] = None
        
        # Update accuracy metrics safely
        try:
            with ACCURACY_METRICS.get('_lock', threading.Lock()):
                if reply and reply.strip():
                    ACCURACY_METRICS["successful_responses"] = ACCURACY_METRICS.get("successful_responses", 0) + 1
                
                if result.get("accuracy_validated"):
                    ACCURACY_METRICS["accuracy_validated_responses"] = ACCURACY_METRICS.get("accuracy_validated_responses", 0) + 1
                
                if result.get("chart_data"):
                    ACCURACY_METRICS["chart_requests"] = ACCURACY_METRICS.get("chart_requests", 0) + 1
                    ACCURACY_METRICS["successful_charts"] = ACCURACY_METRICS.get("successful_charts", 0) + 1
        except Exception as e:
            logger.warning(f"Could not update accuracy metrics: {e}")
        
        # Get dynamic suggestions from workflow result
        dynamic_suggestions = result.get("followup_questions", [])
        
        # Store bot response
        bot_message = {
            "user": None,
            "bot": reply,
            "sql": result.get("sql", ""),
            "chart_data": result.get("chart_data"),
            "chart_title": result.get("chart_title"),
            "error": result.get("error"),
            "results": result.get("results"),
            "followup_questions": dynamic_suggestions,
            "answer_source": result.get("answer_source", "database"),
            "rag_sources": result.get("rag_sources"),
            "timestamp": datetime.now().isoformat()
        }
        store_message(session_id, bot_message)

        # Persist turns to Redis in order (user then assistant); non-blocking for the response
        from app.redis_memory import save_conversation_turn

        asyncio.create_task(
            save_conversation_turn(
                session_id,
                request.text,
                reply,
                sql=result.get("sql"),
                results=result.get("results"),
            )
        )
        
        # Debug logging
        logger.info(f"Workflow result: {result}")
        
        # Ensure chart_title is included in the response
        if result.get("chart_data") and not result.get("chart_title"):
            result["chart_title"] = "Generated Chart"
        
        return ChatResponse(**result)
        
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/api/rag/documents", response_model=RagDocumentsResponse)
async def list_rag_documents():
    """List uploaded documents available for RAG."""
    from app.qdrant_rag import get_rag_service

    from app.rag_reranker import is_reranking_active

    from app.document_processor import DEFAULT_STRATEGY, SUPPORTED_STRATEGIES

    service = get_rag_service()
    docs = service.list_documents()
    return RagDocumentsResponse(
        documents=[
            RagDocumentInfo(
                document_id=d.get("document_id", ""),
                filename=d.get("filename", ""),
                chunk_count=d.get("chunk_count", 0),
                uploaded_at=d.get("uploaded_at", ""),
                chunking_strategy=d.get("chunking_strategy"),
            )
            for d in docs
        ],
        rag_enabled=service.enabled,
        reranking_enabled=is_reranking_active(),
        chunking_strategies=list(SUPPORTED_STRATEGIES),
        default_chunking_strategy=DEFAULT_STRATEGY,
    )


@app.post("/api/rag/upload", response_model=RagUploadResponse)
async def upload_rag_document(
    file: UploadFile = File(...),
    chunking_strategy: Optional[str] = Form(None),
):
    """
    Upload a PDF or DOCX file for document-based Q&A.

    ``chunking_strategy``: optional form field. One of ``fixed`` (default),
    ``recursive``, ``paragraph``, ``sentence``. Unknown/empty values fall back
    to the default ``fixed`` strategy.
    """
    from app.document_processor import SUPPORTED_STRATEGIES
    from app.qdrant_rag import get_rag_service

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    lower = file.filename.lower()
    if not (lower.endswith(".pdf") or lower.endswith(".docx")):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")

    if chunking_strategy and chunking_strategy.lower() not in SUPPORTED_STRATEGIES:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown chunking_strategy. Use one of: {', '.join(SUPPORTED_STRATEGIES)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 20MB)")

    try:
        service = get_rag_service()
        entry = service.ingest_file(
            file.filename,
            content,
            chunking_strategy=chunking_strategy,
        )
        return RagUploadResponse(
            **entry,
            message=(
                f"Uploaded {file.filename} "
                f"({entry['chunk_count']} chunks, strategy={entry.get('chunking_strategy', 'fixed')})"
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error("RAG upload failed: %s", e, exc_info=True)
        msg = str(e).strip() or "unknown error"
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process document: {msg}",
        )


@app.delete("/api/rag/documents/{document_id}")
async def delete_rag_document(document_id: str):
    """Remove a document and its vectors from Qdrant."""
    from app.qdrant_rag import get_rag_service

    if not re.match(r"^[a-f0-9\-]{36}$", document_id):
        raise HTTPException(status_code=400, detail="Invalid document ID")

    service = get_rag_service()
    removed = service.delete_document(document_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document deleted", "document_id": document_id}


@app.get("/api/sessions", response_model=SessionsListResponse)
async def get_sessions():
    """Get list of active sessions."""
    return get_active_sessions()

def get_static_suggested_questions(preferred_language: str = None) -> List[str]:
    """Suggested questions for Rosendin Electric PostgreSQL schema."""
    if preferred_language == 'ar':
        return [
            "أظهر المشاريع النشطة مع أسماء العملاء والمناطق",
            "ما هي المنطقة التي لديها أكبر عدد من الموظفين؟",
            "أنشئ رسمًا بيانيًا لساعات العمل الإضافية حسب المشروع",
            "أظهر أوامر الشراء المفتوحة مع قيمتها",
            "ما هي حوادث السلامة القابلة للتسجيل OSHA؟",
            "أي مشروع لديه أعلى قيمة عقد؟",
            "أظهر عناصر قائمة النقاط المفتوحة حسب الأولوية",
            "ما هي المواد التي انخفض مخزونها عن نقطة إعادة الطلب؟",
            "أظهر RFIs المفتوحة مع تأثيرها على الجدول",
            "أنشئ رسمًا بيانيًا لتوزيع الموظفين حسب الدور",
            "ما هو إجمالي ساعات العمل العادية لكل مشروع نشط؟",
            "أظهر المقاولين من الباطن النشطين مع قيمة العقد",
            "أي مشروع لديه أكبر عدد من حوادث السلامة؟",
            "أظهر المعدات المخصصة حاليًا للمشاريع",
            "ما هي نسبة إنجاز الميزانية لكل مشروع؟",
        ]
    return [
        "Show active projects with client names and regions",
        "Which region has the most employees?",
        "Create a chart of overtime hours by project",
        "List open purchase orders with their amounts",
        "Show OSHA-recordable safety incidents by project",
        "Which project has the highest contract value?",
        "Show open punchlist items by priority",
        "Which materials are below reorder point in inventory?",
        "List open RFIs with schedule impact days",
        "Create a chart of employees by role",
        "What are total regular hours per active project?",
        "Show active subcontracts with contract value",
        "Which project has the most safety incidents?",
        "Show equipment currently assigned to projects",
        "What is budget percent complete by project?",
    ]

def get_dynamic_suggested_questions(preferred_language: str = None) -> List[str]:
    """Return a rotating subset of 6 questions from the static business questions."""
    import random
    
    # Get all static questions
    all_questions = get_static_suggested_questions(preferred_language)
    
    # Return a random subset of 6 questions for variety
    return random.sample(all_questions, min(6, len(all_questions)))

@app.post("/api/new_session", response_model=NewSessionResponse)
async def create_new_session(request: Optional[dict] = None):
    """Create a new chat session with initial greeting."""
    session_id = str(uuid.uuid4())
    
    # Get preferred language from request or default to None (auto)
    preferred_language = None
    if request and isinstance(request, dict):
        preferred_language = request.get('preferred_language')
    
    # Get suggested questions (use dynamic for variety)
    suggested_questions = get_dynamic_suggested_questions(preferred_language)
    
    # Create initial greeting message with language awareness
    if preferred_language == 'ar':
        greeting_text = "مرحباً! أنا مساعد البيانات — ماذا تريد أن تستكشف في بياناتك اليوم؟"
    else:
        greeting_text = "Hello! I'm your Data Assistant — what would you like to explore in your data today?"
    
    greeting_message = {
        "user": None,
        "bot": greeting_text,
        "sql": "",
        "chart_data": None,
        "error": None,
        "results": None,
        "is_greeting": True,
        "followup_questions": suggested_questions,
        "timestamp": datetime.now().isoformat()
    }
    
    # Store the greeting message
    store_message(session_id, greeting_message)
    
    return {
        "session_id": session_id,
        "reply": greeting_message["bot"],
        "sql": "",
        "chart_data": None,
        "error": None,
        "results": None,
        "is_greeting": True,
        "followup_questions": greeting_message["followup_questions"]
    }

@app.get("/api/sessions/{session_id}/messages", response_model=MessagesResponse)
async def get_session_messages_endpoint(session_id: str):
    """Get messages for a specific session."""
    messages = get_session_messages(session_id)
    return MessagesResponse(session_id=session_id, messages=messages)

@app.delete("/api/sessions/{session_id}", response_model=DeleteResponse)
async def delete_session_endpoint(session_id: str):
    """Delete a specific session and all its messages."""
    try:
        from app.redis_memory import get_redis_memory_client

        memory_client = get_redis_memory_client()
        await memory_client.delete_session(session_id)

        if session_id in SESSION_STORE:
            del SESSION_STORE[session_id]
            logger.info(f"Deleted session {session_id}")
            return DeleteResponse(message="Session deleted successfully", session_id=session_id)
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")

@app.get("/api/accuracy", response_model=AccuracyResponse)
async def get_accuracy_metrics():
    """Get accuracy metrics for the system."""
    # Calculate success rates
    total_requests = ACCURACY_METRICS["total_requests"]
    successful_responses = ACCURACY_METRICS["successful_responses"]
    accuracy_validated = ACCURACY_METRICS["accuracy_validated_responses"]
    chart_requests = ACCURACY_METRICS["chart_requests"]
    successful_charts = ACCURACY_METRICS["successful_charts"]
    
    response_rate = (successful_responses / total_requests * 100) if total_requests > 0 else 0
    accuracy_validation_rate = (accuracy_validated / total_requests * 100) if total_requests > 0 else 0
    chart_success_rate = (successful_charts / chart_requests * 100) if chart_requests > 0 else 0
    
    return AccuracyResponse(
        total_requests=total_requests,
        successful_responses=successful_responses,
        response_rate_percentage=round(response_rate, 2),
        accuracy_validated_responses=accuracy_validated,
        accuracy_validation_rate_percentage=round(accuracy_validation_rate, 2),
        chart_requests=chart_requests,
        successful_charts=successful_charts,
        chart_success_rate_percentage=round(chart_success_rate, 2),
        average_accuracy_score=ACCURACY_METRICS["average_accuracy_score"],
        system_status="High Accuracy Mode Active" if accuracy_validation_rate > 80 else "Standard Mode"
    )

@app.post("/api/download/csv")
async def download_csv(data: DownloadRequest):
    """
    Download data as CSV file.
    
    Args:
        data: Dictionary containing 'results' (list of dicts) and 'filename' (optional)
        
    Returns:
        CSV file as streaming response
    """
    try:
        import csv
        import io
        from fastapi.responses import StreamingResponse
        
        results = data.results
        filename = data.filename if data.filename else "data_export"
        
        if not results:
            raise HTTPException(status_code=400, detail="No data provided for download")
        
        # Create CSV content
        output = io.StringIO()
        
        # Get headers from first row
        if results and len(results) > 0:
            headers = list(results[0].keys())
            writer = csv.DictWriter(output, fieldnames=headers)
            writer.writeheader()
            
            # Write data rows
            for row in results:
                writer.writerow(row)
        
        # Prepare response
        output.seek(0)
        csv_content = output.getvalue()
        try:
            output.close()
        except Exception as e:
            logger.warning(f"Error closing CSV output: {e}")
        
        # Create streaming response
        def generate():
            yield csv_content
        
        return StreamingResponse(
            generate(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}.csv"}
        )
        
    except Exception as e:
        logger.error(f"Error generating CSV: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating CSV: {str(e)}")

@app.post("/api/download/excel")
async def download_excel(data: DownloadRequest):
    """
    Download data as Excel file.
    
    Args:
        data: Dictionary containing 'results' (list of dicts) and 'filename' (optional)
        
    Returns:
        Excel file as streaming response
    """
    try:
        import pandas as pd
        import io
        from fastapi.responses import StreamingResponse
        
        results = data.results
        filename = data.filename if data.filename else "data_export"
        
        if not results:
            raise HTTPException(status_code=400, detail="No data provided for download")
        
        # Convert to DataFrame
        df = pd.DataFrame(results)
        
        # Create Excel content in memory
        output = io.BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data', index=False)
        
        output.seek(0)
        excel_content = output.getvalue()
        try:
            output.close()
        except Exception as e:
            logger.warning(f"Error closing Excel output: {e}")
        
        # Create streaming response
        def generate():
            yield excel_content
        
        return StreamingResponse(
            generate(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"}
        )
        
    except ImportError:
        logger.error("openpyxl not installed. Please install it with: pip install openpyxl")
        raise HTTPException(status_code=500, detail="Excel export requires openpyxl. Please install it with: pip install openpyxl")
    except Exception as e:
        logger.error(f"Error generating Excel: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating Excel: {str(e)}")

@app.post("/api/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(request: TranscribeRequest):
    """
    Transcribe audio to text using OpenAI Whisper API.
    
    Args:
        request: JSON with audio (base64) and optional language
        
    Returns:
        Transcribed text
    """
    try:
        import openai
        import base64
        from io import BytesIO
        
        if not request.audio:
            raise HTTPException(status_code=400, detail="No audio data provided")
        
        logger.info(f"Transcribing audio, language: {request.language or 'auto'}")
        
        # Decode base64 audio data
        try:
            audio_bytes = base64.b64decode(request.audio)
        except Exception as e:
            logger.error(f"Failed to decode base64 audio: {e}")
            raise HTTPException(status_code=400, detail="Invalid base64 audio data")
        
        # Create a file-like object from bytes
        audio_file = BytesIO(audio_bytes)
        # Use a generic name that works with different formats
        audio_file.name = "audio.webm"
        
        # Check if OpenAI API key is available
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OpenAI API key not found")
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")
        
        # Use OpenAI Whisper API for transcription
        client = openai.OpenAI(api_key=api_key)
        
        transcription = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language=request.language if request.language else None  # Auto-detect if not specified
        )
        
        logger.info(f"Transcription successful: {transcription.text[:50]}...")
        
        return TranscribeResponse(
            text=transcription.text,
            language=request.language or "auto"
        )
        
    except ImportError:
        logger.error("OpenAI library not installed. Install with: pip install openai")
        raise HTTPException(status_code=500, detail="OpenAI library required for audio transcription")
    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        raise HTTPException(status_code=500, detail=f"Error transcribing audio: {str(e)}")

@app.get("/", response_model=RootResponse)
async def root():
    """Root endpoint."""
    return RootResponse(
        message="NL-SQL Chatbot API",
        version="1.0.0",
        docs="/docs"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8001,
        reload=True
    )
        