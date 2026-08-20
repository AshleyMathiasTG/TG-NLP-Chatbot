"""
LangGraph Workflow: NL-SQL Chatbot
Main workflow orchestrating the complete NL→SQL→NL pipeline.
"""
from typing import Dict, Any, List, Optional
import logging
from langgraph.graph import StateGraph, END
# from langgraph.checkpoint.memory import MemorySaver

# Import all nodes
from nodes.schema_fetch import schema_fetch_node
from nodes.sql_validator import sql_validator_node
from nodes.sql_execution import sql_execution_node
from nodes.chart_generation import chart_generation_node
from nodes.memory_hooks import memory_retrieval_node, memory_upsert_node
from nodes.llm_nodes import nl_to_sql_llm_node, result_to_nl_llm_node
from nodes.rag_nodes import rag_retrieval_node, rag_answer_node
from app.config import app_config

logger = logging.getLogger(__name__)

# Arabic column name mapping
ARABIC_COLUMN_MAPPING = {
    # Plant table
    'plant_id': 'معرف المصنع',
    'plant_name': 'اسم المصنع',
    'location': 'الموقع',
    
    # Employee table
    'emp_id': 'معرف الموظف',
    'full_name': 'الاسم الكامل',
    'role': 'الدور',
    'plant_id': 'معرف المصنع',
    
    # Machine table
    'machine_id': 'معرف الماكينة',
    'machine_name': 'اسم الماكينة',
    'machine_type': 'نوع الماكينة',
    'status': 'الحالة',
    
    # WorkOrder table
    'workorder_id': 'معرف أمر العمل',
    'description': 'الوصف',
    'created_at': 'تاريخ الإنشاء',
    'due_date': 'تاريخ الاستحقاق',
    
    # Task table
    'task_id': 'معرف المهمة',
    'assigned_to': 'مكلف إلى',
    'machine_id': 'معرف الماكينة',
    'task_description': 'وصف المهمة',
    'start_time': 'وقت البداية',
    'end_time': 'وقت النهاية',
    
    # Production table
    'production_id': 'معرف الإنتاج',
    'date': 'التاريخ',
    'shift': 'الوردية',
    'output_tons': 'الإنتاج بالأطنان',
    
    # Inventory table
    'inventory_id': 'معرف المخزون',
    'product_type': 'نوع المنتج',
    'stock_qty': 'كمية المخزون',
    'last_updated': 'آخر تحديث',
    
    # Common aggregations and calculations
    'total': 'المجموع',
    'count': 'العدد',
    'average': 'المتوسط',
    'sum': 'المجموع',
    'max': 'الحد الأقصى',
    'min': 'الحد الأدنى',
    'avg': 'المتوسط',
    
    # Custom column patterns and aliases
    'employee_count': 'عدد الموظفين',
    'total_production': 'إجمالي الإنتاج',
    'avg_production': 'متوسط الإنتاج',
    'max_production': 'أقصى إنتاج',
    'min_production': 'أقل إنتاج',
    'production_count': 'عدد عمليات الإنتاج',
    'machine_count': 'عدد الماكينات',
    'plant_count': 'عدد المصانع',
    'task_count': 'عدد المهام',
    'workorder_count': 'عدد أوامر العمل',
    'inventory_count': 'عدد عناصر المخزون',
    'total_stock': 'إجمالي المخزون',
    'avg_stock': 'متوسط المخزون',
    'max_stock': 'أقصى مخزون',
    'min_stock': 'أقل مخزون',
    'total_output': 'إجمالي الإنتاج',
    'avg_output': 'متوسط الإنتاج',
    'max_output': 'أقصى إنتاج',
    'min_output': 'أقل إنتاج',
    'total_tasks': 'إجمالي المهام',
    'pending_tasks': 'المهام المعلقة',
    'completed_tasks': 'المهام المكتملة',
    'overdue_tasks': 'المهام المتأخرة',
    'active_machines': 'الماكينات النشطة',
    'broken_machines': 'الماكينات المعطلة',
    'maintenance_machines': 'الماكينات تحت الصيانة',
    'total_employees': 'إجمالي الموظفين',
    'active_employees': 'الموظفين النشطين',
    'total_plants': 'إجمالي المصانع',
    'active_plants': 'المصانع النشطة',
    'total_workorders': 'إجمالي أوامر العمل',
    'pending_workorders': 'أوامر العمل المعلقة',
    'completed_workorders': 'أوامر العمل المكتملة',
    'overdue_workorders': 'أوامر العمل المتأخرة',
    
    # Status values
    'Active': 'نشط',
    'Inactive': 'غير نشط',
    'Maintenance': 'صيانة',
    'Broken': 'معطل',
    'Pending': 'معلق',
    'In Progress': 'قيد التنفيذ',
    'Completed': 'مكتمل',
    'Cancelled': 'ملغي',
    'Not Started': 'لم يبدأ',
    'On Hold': 'معلق',
    
    # Shift values
    'Morning': 'صباحي',
    'Evening': 'مسائي',
    'Night': 'ليلي',
    
    # Product types
    'Cement': 'أسمنت',
    'Clinker': 'كلنكر',
    'Gypsum': 'جبس',
    'Limestone': 'حجر جيري',
    
    # Roles - Keep in English (not translated)
    # 'Plant Manager': 'Plant Manager',
    # 'Production Supervisor': 'Production Supervisor',
    # 'Technician': 'Technician',
    # 'Quality Inspector': 'Quality Inspector',
    # 'Manager': 'Manager',
    # 'Operator': 'Operator',
    # 'Supervisor': 'Supervisor',
    
    # Time-related columns
    'month': 'الشهر',
    'year': 'السنة',
    'monthly_production': 'الإنتاج الشهري',
    'yearly_production': 'الإنتاج السنوي',
    'daily_production': 'الإنتاج اليومي',
    'weekly_production': 'الإنتاج الأسبوعي',
    'quarterly_production': 'الإنتاج الربعي',
    'production_by_month': 'الإنتاج حسب الشهر',
    'production_by_year': 'الإنتاج حسب السنة',
    'production_by_quarter': 'الإنتاج حسب الربع',
    'production_by_week': 'الإنتاج حسب الأسبوع',
    'production_by_day': 'الإنتاج حسب اليوم',
    
    # Production comparison columns
    'lowest_production': 'أقل إنتاج',
    'highest_production': 'أعلى إنتاج',
    'best_production': 'أفضل إنتاج',
    'worst_production': 'أسوأ إنتاج',
    'top_production': 'أعلى إنتاج',
    'bottom_production': 'أقل إنتاج'
}

def translate_column_names_to_arabic(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Translate column names in query results to Arabic.
    
    Args:
        results: List of dictionaries containing query results
        
    Returns:
        List of dictionaries with Arabic column names
    """
    if not results:
        return results
    
    def translate_column_name(column_name: str) -> str:
        """
        Translate a column name to Arabic with pattern matching for custom columns.
        """
        # Direct mapping first
        if column_name in ARABIC_COLUMN_MAPPING:
            return ARABIC_COLUMN_MAPPING[column_name]
        
        # Pattern matching for common SQL patterns
        column_lower = column_name.lower()
        
        # Handle COUNT(*) patterns
        if column_lower.endswith('_count') or column_lower == 'count':
            if 'employee' in column_lower:
                return 'عدد الموظفين'
            elif 'machine' in column_lower:
                return 'عدد الماكينات'
            elif 'plant' in column_lower:
                return 'عدد المصانع'
            elif 'task' in column_lower:
                return 'عدد المهام'
            elif 'workorder' in column_lower:
                return 'عدد أوامر العمل'
            elif 'inventory' in column_lower:
                return 'عدد عناصر المخزون'
            elif 'production' in column_lower:
                return 'عدد عمليات الإنتاج'
            else:
                return 'العدد'
        
        # Handle SUM/AVG/MAX/MIN patterns
        if column_lower.startswith('total_') or column_lower.startswith('sum_'):
            if 'production' in column_lower or 'output' in column_lower:
                return 'إجمالي الإنتاج'
            elif 'stock' in column_lower:
                return 'إجمالي المخزون'
            elif 'task' in column_lower:
                return 'إجمالي المهام'
            elif 'employee' in column_lower:
                return 'إجمالي الموظفين'
            elif 'plant' in column_lower:
                return 'إجمالي المصانع'
            elif 'workorder' in column_lower:
                return 'إجمالي أوامر العمل'
            else:
                return 'المجموع'
        
        if column_lower.startswith('avg_') or column_lower.startswith('average_'):
            if 'production' in column_lower or 'output' in column_lower:
                return 'متوسط الإنتاج'
            elif 'stock' in column_lower:
                return 'متوسط المخزون'
            else:
                return 'المتوسط'
        
        if column_lower.startswith('max_'):
            if 'production' in column_lower or 'output' in column_lower:
                return 'أقصى إنتاج'
            elif 'stock' in column_lower:
                return 'أقصى مخزون'
            else:
                return 'الحد الأقصى'
        
        if column_lower.startswith('min_'):
            if 'production' in column_lower or 'output' in column_lower:
                return 'أقل إنتاج'
            elif 'stock' in column_lower:
                return 'أقل مخزون'
            else:
                return 'الحد الأدنى'
        
        # Handle status-based columns
        if 'pending' in column_lower:
            if 'task' in column_lower:
                return 'المهام المعلقة'
            elif 'workorder' in column_lower:
                return 'أوامر العمل المعلقة'
            else:
                return 'المعلق'
        
        if 'completed' in column_lower:
            if 'task' in column_lower:
                return 'المهام المكتملة'
            elif 'workorder' in column_lower:
                return 'أوامر العمل المكتملة'
            else:
                return 'المكتمل'
        
        if 'overdue' in column_lower:
            if 'task' in column_lower:
                return 'المهام المتأخرة'
            elif 'workorder' in column_lower:
                return 'أوامر العمل المتأخرة'
            else:
                return 'المتأخر'
        
        if 'active' in column_lower:
            if 'machine' in column_lower:
                return 'الماكينات النشطة'
            elif 'employee' in column_lower:
                return 'الموظفين النشطين'
            elif 'plant' in column_lower:
                return 'المصانع النشطة'
            else:
                return 'النشط'
        
        if 'broken' in column_lower and 'machine' in column_lower:
            return 'الماكينات المعطلة'
        
        if 'maintenance' in column_lower and 'machine' in column_lower:
            return 'الماكينات تحت الصيانة'
        
        # If no pattern matches, return original name
        return column_name
    
    translated_results = []
    for row in results:
        translated_row = {}
        for key, value in row.items():
            # Translate column name using enhanced logic
            arabic_key = translate_column_name(key)
            
            # Translate value if it's a status or enum value
            if isinstance(value, str) and value in ARABIC_COLUMN_MAPPING:
                translated_value = ARABIC_COLUMN_MAPPING[value]
            else:
                translated_value = value
            
            translated_row[arabic_key] = translated_value
        
        translated_results.append(translated_row)
    
    return translated_results

# Define the state schema
from typing import TypedDict

class ChatState(TypedDict):
    """State schema for the LangGraph workflow."""
    # Input
    session_id: str
    user_text: str
    preferred_language: str
    
    # Schema
    schema_dict: Dict[str, List[str]]
    schema_str: str
    column_types: Dict[str, Dict[str, str]]
    distinct_values: Dict[str, Dict[str, List[str]]]
    schema_fetch_success: bool
    schema_fetch_error: str
    
    # Memory
    conversation_history: List[Dict[str, Any]]
    retrieved_memory: List[str]
    long_term_memories: List[Dict[str, Any]]
    short_term_memories: List[Dict[str, Any]]
    conversation_context: str
    
    # LLM Processing
    llm_response: Dict[str, Any]
    sql: str
    chart_spec: Dict[str, Any]
    explain: str
    llm_success: bool
    llm_error: str
    
    # Validation
    sql_valid: bool
    sql_validation_error: str
    
    # Execution
    query_df: Any  # pandas DataFrame
    sql_execution_success: bool
    sql_execution_error: str
    
    # Chart Generation (Chart.js payload built by chart_generation_node)
    chart_data: Optional[Dict[str, Any]]
    chart_base64: Optional[str]  # legacy; always None now (PNG generation removed)
    chart_generation_success: bool
    chart_generation_error: str
    
    # Result Processing
    reply: str
    result_llm_success: bool
    result_llm_error: str
    
    # Memory Upsert
    memory_upsert_success: bool
    memory_upsert_error: str
    
    # Chart Title
    chart_title: str
    
    # Final Output
    error: str

    # RAG mode (optional — set when answering from uploaded documents)
    use_rag: bool
    use_reranker: Optional[bool]  # None = config default; True/False = per-request override
    rag_chunks: List[Dict[str, Any]]
    rag_context: str
    rag_error: str
    rag_sources: List[Dict[str, Any]]
    answer_source: str

def _route_after_memory(state: Dict[str, Any]) -> str:
    """Branch to document RAG or database SQL pipeline."""
    if state.get("use_rag"):
        return "rag_retrieval"
    return "schema_fetch"

def create_workflow() -> StateGraph:
    """Create and configure the LangGraph workflow."""
    
    # Create the state graph
    workflow = StateGraph(ChatState)
    
    # Add nodes
    workflow.add_node("schema_fetch", schema_fetch_node)
    workflow.add_node("memory_retrieval", memory_retrieval_node)
    workflow.add_node("nl_to_sql_llm", nl_to_sql_llm_node)
    workflow.add_node("sql_validator", sql_validator_node)
    workflow.add_node("sql_execution", sql_execution_node)
    workflow.add_node("chart_generation", chart_generation_node)
    workflow.add_node("result_to_nl_llm", result_to_nl_llm_node)
    workflow.add_node("memory_upsert", memory_upsert_node)
    workflow.add_node("rag_retrieval", rag_retrieval_node)
    workflow.add_node("rag_answer", rag_answer_node)
    
    # Add error handling node
    def end_error_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Handle workflow errors and return appropriate response."""
        error_msg = "I couldn't process your request. Please try rephrasing your question."
        
        # Check for specific errors
        if state.get("sql_validation_error"):
            error_msg = f"I couldn't create a safe query for that. {state.get('sql_validation_error', '')}"
        elif state.get("llm_error"):
            error_msg = "I couldn't understand your request. Please try rephrasing."
        elif state.get("schema_fetch_error"):
            error_msg = "Unable to connect to database. Please try again later."
        
        return {
            **state,
            "reply": error_msg,
            "error": error_msg,
            "sql": "",
            "chart_data": None,
            "chart_base64": None,
            "chart_title": None
        }
    
    workflow.add_node("end_error", end_error_node)
    
    # Entry: load session memory first, then branch on use_rag
    workflow.set_entry_point("memory_retrieval")

    workflow.add_conditional_edges(
        "memory_retrieval",
        _route_after_memory,
        {
            "rag_retrieval": "rag_retrieval",
            "schema_fetch": "schema_fetch",
        },
    )

    # RAG path: retrieve chunks → generate answer → persist memory
    workflow.add_edge("rag_retrieval", "rag_answer")
    workflow.add_edge("rag_answer", "memory_upsert")

    # Database path: schema → NL→SQL → validate → execute → chart → NL reply
    workflow.add_edge("schema_fetch", "nl_to_sql_llm")
    
    # NL→SQL LLM → SQL Validator
    workflow.add_edge("nl_to_sql_llm", "sql_validator")
    
    # SQL Validator → SQL Execution (if valid) or Result→NL LLM (if no SQL but has explanation) or end_error (if invalid)
    workflow.add_conditional_edges(
        "sql_validator",
        lambda state: (
            "sql_execution" if state.get("sql_valid", False) 
            else "result_to_nl_llm" if state.get("explain", "").strip() and not state.get("sql", "").strip()
            else "end_error"
        ),
        {
            "sql_execution": "sql_execution",
            "result_to_nl_llm": "result_to_nl_llm",
            "end_error": "end_error"
        }
    )
    
    # SQL Execution → Chart Generation
    workflow.add_edge("sql_execution", "chart_generation")
    
    # Chart Generation → Result→NL LLM
    workflow.add_edge("chart_generation", "result_to_nl_llm")
    
    # Result→NL LLM → Memory Upsert
    workflow.add_edge("result_to_nl_llm", "memory_upsert")
    
    # Memory Upsert → END
    workflow.add_edge("memory_upsert", END)
    
    # end_error → END
    workflow.add_edge("end_error", END)
    
    return workflow

def create_error_handler() -> StateGraph:
    """Create error handling workflow."""
    error_workflow = StateGraph(ChatState)
    
    def error_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Handle errors and return appropriate response."""
        error_msg = "An error occurred while processing your request."
        
        # Check for specific errors
        if state.get("schema_fetch_error"):
            error_msg = "Unable to connect to database. Please try again later."
        elif state.get("llm_error"):
            error_msg = "I couldn't understand your request. Please try rephrasing."
        elif state.get("sql_validation_error"):
            error_msg = f"I couldn't create a safe query for that. {state.get('sql_validation_error', '')}"
        elif state.get("sql_execution_error"):
            error_msg = "There was an error executing the query. Please check your request."
        
        return {
            **state,
            "reply": error_msg,
            "error": error_msg,
            "sql": "",
            "chart_base64": None
        }
    
    error_workflow.add_node("error_handler", error_node)
    error_workflow.set_entry_point("error_handler")
    error_workflow.add_edge("error_handler", END)
    
    return error_workflow

def process_chat_request(
    session_id: str,
    user_text: str,
    preferred_language: str = None,
    use_rag: bool = False,
    use_reranker: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Process a chat request through the LangGraph workflow.

    Args:
        session_id: Session identifier
        user_text: User's natural language query
        preferred_language: User's preferred response language ('ar' or 'en')
        use_rag: When True, answer from Qdrant document chunks instead of SQL database
        use_reranker: Override the global reranker setting for this request.
            ``None`` uses the configured default, ``True``/``False`` forces on/off.

    Returns:
        Dict containing the response
    """
    try:
        # Input validation
        if not session_id or not isinstance(session_id, str):
            raise ValueError("Invalid session_id")
        
        if not user_text or not isinstance(user_text, str):
            raise ValueError("Invalid user_text")
        
        if preferred_language and preferred_language not in ['ar', 'en', 'auto', None]:
            logger.warning(f"Invalid preferred_language: {preferred_language}, using auto")
            preferred_language = 'auto'
        
        # Sanitize inputs
        session_id = session_id.strip()
        user_text = user_text.strip()
        
        if len(user_text) > 10000:
            raise ValueError("User text too long (max 10000 characters)")
        
        if not user_text:
            raise ValueError("Empty user text")
        # Create workflow
        workflow = create_workflow()
        
        # Compile the workflow
        app = workflow.compile()
        
        # Initial state
        initial_state = {
            "session_id": session_id,
            "user_text": user_text,
            "preferred_language": preferred_language,
            "schema_dict": {},
            "schema_str": "",
            "schema_fetch_success": False,
            "schema_fetch_error": None,
            "conversation_history": [],
            "retrieved_memory": [],
            "long_term_memories": [],
            "short_term_memories": [],
            "conversation_context": "",
            "llm_response": None,
            "sql": "",
            "chart_spec": None,
            "explain": "",
            "llm_success": False,
            "llm_error": None,
            "sql_valid": False,
            "sql_validation_error": None,
            "query_df": None,
            "sql_execution_success": False,
            "sql_execution_error": None,
            "chart_base64": None,
            "chart_generation_success": False,
            "chart_generation_error": None,
            "chart_title": "",
            "reply": "",
            "result_llm_success": False,
            "result_llm_error": None,
            "memory_upsert_success": False,
            "memory_upsert_error": None,
            "error": None,
            "use_rag": bool(use_rag),
            "use_reranker": use_reranker,
            "rag_chunks": [],
            "rag_context": "",
            "rag_error": None,
            "rag_sources": [],
            "answer_source": "rag" if use_rag else "database",
        }
        
        # Run the workflow with timeout (Windows compatible)
        import threading
        import time
        
        result = None
        error = None
        
        def run_workflow():
            nonlocal result, error
            try:
                result = app.invoke(initial_state)
            except Exception as e:
                error = e
        
        # Start workflow in a thread
        thread = threading.Thread(target=run_workflow)
        thread.daemon = True
        thread.start()
        
        # Wait for completion with timeout (two LLM calls + DB can exceed 60s)
        workflow_timeout = max(30, int(getattr(app_config, "WORKFLOW_TIMEOUT", 120) or 120))
        thread.join(timeout=workflow_timeout)
        
        if thread.is_alive():
            # Timeout occurred
            raise TimeoutError("Workflow execution timeout")
        
        if error:
            raise error
        
        if result is None:
            raise RuntimeError("Workflow execution failed")
        
        # Debug logging
        logger.info(f"Workflow execution result: {result}")
        logger.info(f"Reply field: {result.get('reply', 'NOT_FOUND')}")
        
        # Convert query_df to results list if available
        results = None
        query_df = result.get("query_df")
        if query_df is not None and not query_df.empty:
            # Convert DataFrame to list of dictionaries
            results = query_df.to_dict('records')
            
            # Translate column names to Arabic if preferred language is Arabic
            if preferred_language == 'ar':
                results = translate_column_names_to_arabic(results)
        
        # Generate followup questions using static questions
        followup_questions = []
        try:
            from app.main import get_dynamic_suggested_questions
            
            # Use static suggested questions instead of LLM-generated ones
            followup_questions = get_dynamic_suggested_questions(preferred_language)
        except Exception as e:
            logger.warning(f"Failed to generate followup questions in workflow: {e}")
            followup_questions = []
        
        # Surface SQL execution errors clearly so the frontend can show a
        # diagnostic (and not just an ambiguous "no results" message).
        final_error = result.get("error") or result.get("sql_execution_error")

        return {
            "session_id": result.get("session_id", session_id),
            "reply": result.get("reply", "No response generated"),
            "sql": result.get("sql", ""),
            "chart_data": result.get("chart_data"),
            "chart_title": result.get("chart_title", ""),
            "chart_spec": result.get("chart_spec"),
            "chart_generation_success": result.get("chart_generation_success"),
            "chart_generation_error": result.get("chart_generation_error"),
            "error": final_error,
            "results": results,
            "followup_questions": followup_questions,
            "answer_source": result.get("answer_source", "database" if not use_rag else "rag"),
            "rag_sources": result.get("rag_sources") or [],
        }
        
    except TimeoutError as e:
        logger.error(f"Workflow execution timeout: {e}")
        return {
            "session_id": session_id,
            "reply": "I'm sorry, the request took too long to process. Please try a simpler question.",
            "sql": "",
            "chart_data": None,
            "chart_title": "",
            "chart_spec": None,
            "chart_generation_success": None,
            "chart_generation_error": "Timeout",
            "error": "Timeout",
            "results": None,
            "followup_questions": [],
            "answer_source": "rag" if use_rag else "database",
            "rag_sources": [],
        }
    except ValueError as e:
        logger.error(f"Workflow input validation failed: {e}")
        return {
            "session_id": session_id,
            "reply": f"I'm sorry, there was an issue with your request: {str(e)}",
            "sql": "",
            "chart_data": None,
            "chart_title": "",
            "chart_spec": None,
            "chart_generation_success": None,
            "chart_generation_error": str(e),
            "error": str(e),
            "results": None,
            "followup_questions": [],
            "answer_source": "rag" if use_rag else "database",
            "rag_sources": [],
        }
    except Exception as e:
        logger.error(f"Workflow execution failed: {e}")
        import traceback
        logger.error(f"Workflow error traceback: {traceback.format_exc()}")
        
        # Provide more specific error messages based on error type
        error_message = "I'm sorry, there was an error processing your request. Please try again."
        if "timeout" in str(e).lower():
            error_message = "The request timed out. Please try a simpler question."
        elif "connection" in str(e).lower():
            error_message = "Database connection issue. Please try again in a moment."
        elif "memory" in str(e).lower():
            error_message = "System is experiencing high load. Please try again later."
        
        return {
            "session_id": session_id,
            "reply": error_message,
            "sql": "",
            "chart_data": None,
            "chart_title": "",
            "chart_spec": None,
            "chart_generation_success": None,
            "chart_generation_error": str(e),
            "error": str(e),
            "results": None,
            "followup_questions": [],
            "answer_source": "rag" if use_rag else "database",
            "rag_sources": [],
        }
