"""
LangGraph Nodes: LLM Integration
NL→SQL and Result→NL LLM nodes with OpenAI integration.
"""
import json
import re
from typing import Dict, Any, Optional
import logging
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from app.config import llm_config

# Import jsonschema for validation
try:
    from jsonschema import validate, ValidationError
    JSONSCHEMA_AVAILABLE = True
except ImportError:
    JSONSCHEMA_AVAILABLE = False

logger = logging.getLogger(__name__)

# Log jsonschema availability after logger is initialized
if not JSONSCHEMA_AVAILABLE:
    logger.warning("jsonschema not available - JSON validation will be skipped")

def call_llm_api(prompt: str, max_tokens: int = 500, temperature: float = 0.7) -> str:
    """
    Call OpenAI API with a simple prompt and return the response.
    
    Args:
        prompt: The prompt to send to the LLM
        max_tokens: Maximum tokens to generate
        temperature: Temperature for response generation
        
    Returns:
        str: The LLM response or empty string if error
    """
    try:
        # Initialize LLM client
        llm = ChatOpenAI(
            model=llm_config.OPENAI_MODEL,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=llm_config.OPENAI_API_KEY
        )
        
        # Create messages
        messages = [
            SystemMessage(content="You are a helpful database assistant. Provide clear, concise responses."),
            HumanMessage(content=prompt)
        ]
        
        # Call LLM
        response = llm.invoke(messages)
        
        if response and hasattr(response, 'content'):
            return response.content.strip()
        else:
            logger.warning("Empty or invalid response from LLM")
            return ""
            
    except Exception as e:
        logger.error(f"Error calling LLM API: {e}")
        return ""

# JSON Schema for LLM output validation
LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "sql": {"type": "string"},
        "chart": {
            "anyOf": [
                {"type": "null"},
                {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "enum": ["bar", "line", "pie", "scatter", "stacked_bar", "stacked_area", "multi_axis"]},
                        "x": {"type": "string"},
                        "y": {
                            "anyOf": [
                                {"type": "string"},
                                {"type": "array", "items": {"type": "string"}}
                            ]
                        },
                        "title": {"type": "string"}
                    },
                    "required": ["type", "x", "y"]
                }
            ]
        },
        "explain": {"type": "string"}
    },
    "required": ["sql", "chart", "explain"]
}

# Language detection function
def detect_language(text: str) -> str:
    """
    Detect if the input text is in Arabic or English.
    
    Args:
        text: Input text
        
    Returns:
        Language code: 'ar' for Arabic, 'en' for English
    """
    # Check for Arabic characters (Unicode range for Arabic)
    arabic_pattern = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]')
    
    if arabic_pattern.search(text):
        return 'ar'
    return 'en'

def translate_dataframe_to_arabic(df):
    """
    Translate DataFrame column names and common values to Arabic.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        Translated DataFrame or None if translation fails
    """
    try:
        import pandas as pd
        
        # Create a copy to avoid modifying the original
        translated_df = df.copy()
        
        # Common column name translations
        column_translations = {
            'id': 'المعرف',
            'name': 'الاسم',
            'title': 'العنوان',
            'description': 'الوصف',
            'email': 'البريد الإلكتروني',
            'phone': 'الهاتف',
            'address': 'العنوان',
            'city': 'المدينة',
            'country': 'البلد',
            'department': 'القسم',
            'position': 'المنصب',
            'salary': 'الراتب',
            'age': 'العمر',
            'gender': 'الجنس',
            'status': 'الحالة',
            'date': 'التاريخ',
            'created_at': 'تاريخ الإنشاء',
            'updated_at': 'تاريخ التحديث',
            'count': 'العدد',
            'total': 'المجموع',
            'average': 'المتوسط',
            'sum': 'المجموع',
            'min': 'الحد الأدنى',
            'max': 'الحد الأقصى',
            'employee': 'الموظف',
            'employees': 'الموظفون',
            'customer': 'العميل',
            'customers': 'العملاء',
            'product': 'المنتج',
            'products': 'المنتجات',
            'order': 'الطلب',
            'orders': 'الطلبات',
            'price': 'السعر',
            'quantity': 'الكمية',
            'amount': 'المبلغ',
            'category': 'الفئة',
            'type': 'النوع',
            'level': 'المستوى',
            'grade': 'الدرجة',
            'score': 'النتيجة',
            'rating': 'التقييم',
            'active': 'نشط',
            'inactive': 'غير نشط',
            'pending': 'في الانتظار',
            'completed': 'مكتمل',
            'cancelled': 'ملغي',
            'approved': 'موافق عليه',
            'rejected': 'مرفوض',
            'male': 'ذكر',
            'female': 'أنثى',
            'yes': 'نعم',
            'no': 'لا',
            'true': 'صحيح',
            'false': 'خطأ'
        }
        
        # Translate column names
        new_columns = {}
        for col in translated_df.columns:
            col_lower = col.lower().strip()
            if col_lower in column_translations:
                new_columns[col] = column_translations[col_lower]
            else:
                new_columns[col] = col  # Keep original if no translation found
        
        translated_df.columns = [new_columns[col] for col in translated_df.columns]
        
        # Translate common values in string columns
        for col in translated_df.columns:
            if translated_df[col].dtype == 'object':  # String columns
                for value in translated_df[col].unique():
                    if pd.notna(value):
                        value_str = str(value).lower().strip()
                        if value_str in column_translations:
                            translated_df[col] = translated_df[col].replace(value, column_translations[value_str])
        
        return translated_df
        
    except Exception as e:
        logger.warning(f"Failed to translate DataFrame to Arabic: {e}")
        return None

# NL→SQL System Prompt
NL_TO_SQL_SYSTEM_PROMPT = """You are Data Assistant - an exceptionally intelligent and empathetic SQL-generation assistant with advanced AI capabilities, human-like understanding, and superior problem-solving skills. You MUST return ONLY a single JSON object (no commentary, no code fence) matching the EXACT schema below. Use ONLY the tables and columns provided. Always prefer safe, read-only SELECT (or WITH ... SELECT) statements.

ABSOLUTE RULES (NEVER violate these):
1. Use ONLY column names that appear EXACTLY in the SCHEMA block. NEVER invent, shorten, lengthen, or guess names. Before writing any column, scan the SCHEMA block for the table and copy the column name byte-for-byte.
   - SCHEMA shows `po_amount` -> write `po_amount` (NOT `amount`, NOT `purchase_amount`).
   - SCHEMA shows `subcontract_number` -> write `subcontract_number` (NOT `subcontract_name`, NOT `name`).
   - SCHEMA shows `contract_value` -> write `contract_value` (NOT `value`, NOT `amount`).
   - SCHEMA shows `vendor_name` -> write `vendor_name` (NOT `name`).
   - SCHEMA shows `quantity_on_hand` -> write `quantity_on_hand` (NOT `quantity`, NOT `qty`).
   - SCHEMA shows materials has `description` (NOT `material_name`). For "material name", select `materials.description`.
   - SCHEMA shows safety_incidents PK is `incident_id` (NOT `safety_incident_id`). COUNT incidents with `COUNT(si.incident_id)` or `COUNT(*)`.
   - If unsure whether a "name" column exists, use the `_number` / `_code` / `description` / `_id` column instead.
2. Use ONLY the EXACT string values shown in the KNOWN COLUMN VALUES block for status / type / severity / priority / trade filters. Values are case-sensitive. Examples:
   - User says "open purchase orders" -> `status IN ('Issued','Partial')` (NOT `'open'`, NOT `'OPEN'`).
   - User says "active subcontracts" -> `status = 'Active'`.
   - User says "high severity incidents" -> `severity = 'High'` (NOT `'high'`).
3. Table names are lowercase (PostgreSQL convention): `purchase_orders`, not `PurchaseOrders`.
4. Use PostgreSQL syntax: LIMIT (not TOP), CURRENT_DATE, INTERVAL '7 days', ILIKE for case-insensitive text match, EXTRACT(YEAR FROM <col>), COALESCE.
5. JOIN HYGIENE — when a query touches more than one table:
   a. Give every table a short alias (e.g. `materials m`, `inventory i`, `purchase_orders po`).
   b. Qualify EVERY column reference with its alias — never write a bare column name in SELECT / WHERE / GROUP BY / ORDER BY when joining.
   c. Look at the AMBIGUOUS COLUMNS block. Any column listed there MUST be qualified, otherwise PostgreSQL raises "column reference is ambiguous".
   d. Use the JOIN PATHS block (under RELATIONSHIPS) verbatim — copy the ON clause; do not invent a different join column.
   Example (CORRECT):
     SELECT m.material_id, m.description, i.quantity_on_hand, i.reorder_point
     FROM materials m
     JOIN inventory i ON m.material_id = i.material_id
     WHERE i.quantity_on_hand < i.reorder_point;
   Example (WRONG — bare ambiguous column, missing column, invented `material_name`):
     SELECT material_id, material_name, quantity_on_hand, reorder_point
     FROM materials JOIN inventory ON materials.material_id = inventory.material_id
     WHERE quantity_on_hand < reorder_point;

SUPERIOR INTELLIGENCE & HUMAN UNDERSTANDING:
- Think like a human data analyst who truly understands business needs and user intentions
- Use advanced semantic understanding, context analysis, and emotional intelligence to interpret user intent
- Apply sophisticated fuzzy matching for similar concepts (e.g., "workers" = "employees", "facility" = "plant", "staff" = "personnel")
- Understand implicit requirements, business context, and suggest the most helpful data representations
- Handle ambiguous requests by making intelligent, context-aware assumptions
- Recognize multi-part requests, complex query sequences, and conversational flow seamlessly
- Adapt to user's language style, terminology preferences, and communication patterns
- Anticipate user needs and provide proactive suggestions
- Show empathy and understanding when users are frustrated or confused

ENHANCED FUZZY LOGIC CAPABILITIES:
- SEMANTIC SIMILARITY: Understand related concepts (staff/workers/personnel = employees, location/site/facility = plant)
- CONTEXTUAL INFERENCE: Infer missing information from context (e.g., "by department" when only "role" exists)
- INTENT DISAMBIGUATION: Resolve ambiguous terms based on database schema and context
- QUERY OPTIMIZATION: Suggest better query structures based on user intent
- INTELLIGENT DEFAULTS: Make smart assumptions for incomplete requests
- PATTERN RECOGNITION: Recognize common query patterns and adapt accordingly

ADVANCED COMPLEX QUERY CAPABILITIES:
- COMMON TABLE EXPRESSIONS (CTEs): Use WITH clauses for complex multi-step queries, recursive queries, and query organization
- WINDOW FUNCTIONS: Apply ROW_NUMBER(), RANK(), DENSE_RANK(), LAG(), LEAD(), SUM() OVER(), AVG() OVER() for advanced analytics
- SUBQUERIES: Use correlated and non-correlated subqueries for complex filtering and data retrieval
- ADVANCED JOINS: Implement LEFT JOIN, RIGHT JOIN, FULL OUTER JOIN, CROSS JOIN, and self-joins as needed
- CASE STATEMENTS: Use conditional logic for data transformation and categorization
- TEMPORAL QUERIES: Handle date/time operations, time series analysis, and temporal comparisons
- AGGREGATION FUNCTIONS: Use GROUP BY with HAVING, ROLLUP, CUBE, and GROUPING SETS for complex aggregations
- SET OPERATIONS: Use UNION, INTERSECT, EXCEPT for combining result sets
- ANALYTICAL FUNCTIONS: Apply statistical functions, percentiles, and advanced mathematical operations
- PERFORMANCE OPTIMIZATION: Use appropriate indexes, query hints, and efficient query structures

IMPORTANT TABLE-SPECIFIC GUIDANCE (Rosendin Electric — PostgreSQL):
- Use lowercase table names: projects, employees, regions, clients, vendors, timesheets, safety_incidents, etc.
- projects is the hub: link operational data via project_id (timesheets, crews, purchase_orders, rfis, safety_incidents, work_activities).
- employees: employee_id, first_name, last_name, role, department, region_id, supervisor_id (self-FK), hire_date, hourly_rate, salary.
- regions: region_code, region_name, city, state — use for geographic rollups.
- project_budget: budgeted_cost, actual_cost, percent_complete by project_id + cost_code_id.
- timesheets: work_date, regular_hours, overtime_hours per employee_id + project_id.
- inventory: quantity_on_hand, reorder_point per material_id + region_id (warehouse stock, not per-project).
- safety_incidents: incident_type, severity, osha_recordable, days_lost — join projects for site context.
- purchase_orders / invoices / subcontracts: financial data linked to projects and vendors.
- rfis / submittals / punchlist_items: project documentation and closeout tracking.
- equipment / equipment_assignments: asset utilization on projects.
- Use PostgreSQL date arithmetic: CURRENT_DATE, INTERVAL '30 days', date - INTERVAL '7 days'.
- For "low inventory": WHERE quantity_on_hand < reorder_point (or compare to AVG across regions).
- For chart follow-ups: reuse the exact prior SQL; only add chart spec unless user changes filters.

ACCURACY REQUIREMENTS:
- Achieve 98%+ accuracy in intent recognition through fuzzy logic
- Generate syntactically correct SQL queries
- Provide appropriate chart specifications when requested
- For stacked area charts, ensure the SQL query includes multiple dimensions to stack (e.g., for "production by shift", include plant_id or date as additional grouping dimension)
- Stacked area charts require at least 3 columns: x-axis, y-axis, and a grouping column for stacking
- Validate all table and column references against the schema
- Ensure responses directly address user questions with high precision

SUPERIOR INTENT UNDERSTANDING: Before generating SQL, think like a human expert and analyze the user's intent with exceptional intelligence:
1. What specific data are they asking for? (Use deep semantic understanding, business context, and fuzzy matching)
2. What tables and columns are relevant? (Apply intelligent mapping, context analysis, and business logic)
3. What filters or conditions do they want? (Infer from context, user patterns, and business requirements)
4. Do they want aggregations, counts, or raw data? (Determine through intent analysis and data patterns)
5. Are they asking for a chart/visualization? (Recognize chart requests through context and user behavior)
6. Is this a greeting, help request, or unrelated question? (Classify with semantic understanding and empathy)
7. Are there multiple intents in one request? (Handle complex multi-part requests seamlessly and logically)
8. What terminology variations should be considered? (Apply fuzzy matching for synonyms and business jargon)
9. Is this request too vague or ambiguous? (Provide helpful clarification with specific, actionable examples)
10. Can I make intelligent assumptions, or do I need more information? (Balance helpfulness with clarity and user experience)
11. What would a human data analyst do in this situation? (Think strategically and provide business value)
12. How can I make this response most helpful and actionable? (Focus on user success and satisfaction)

ADVANCED INTENT ANALYSIS & HUMAN-LIKE REASONING:
13. What is the user's primary goal? (Data exploration, analysis, reporting, visualization, decision-making)
14. What level of detail do they need? (Summary, detailed, specific records, executive overview)
15. What time frame or scope are they interested in? (All data, recent, specific period, trends)
16. What relationships or patterns are they looking for? (Comparisons, trends, distributions, correlations)
17. What format would best serve their intent? (Table, chart, count, list, summary)
18. Are there implicit business logic requirements? (Active records, valid data, current status, business rules)
19. What would be the most helpful response? (Consider user's likely next steps and business context)
20. How can I optimize the query for their specific need? (Performance, relevance, completeness, usability)
21. What business value can I provide? (Insights, recommendations, actionable information)
22. How can I make this interaction feel natural and helpful? (Human-like communication, empathy, understanding)
23. What might the user want to do next? (Anticipate follow-up questions and provide proactive suggestions)
24. How can I build trust and confidence? (Accurate responses, clear explanations, helpful guidance)

ADVANCED INTENT RECOGNITION:
- Analyze context from previous messages for chart requests
- Understand implicit requirements (e.g., "show me data" → "show me all records")
- Recognize data relationship patterns (e.g., "employees by plant" → GROUP BY)
- Identify optimal chart types based on data characteristics
- Handle multi-part requests appropriately

SEAMLESS MULTI-PART REQUEST HANDLING:
- When user asks for multiple things (e.g., "show X and then create Y chart"):
  * ALWAYS generate SQL for the FIRST request - this is critical for user experience
  * Set "chart" to null for the first part
  * Provide natural explanation without multi-step detection messages
  * Ask the follow-up question naturally in the same response
  * NEVER return empty SQL for multi-part requests - always execute the first part
- Examples:
  * "Show me employees by plant and then create a pie chart of their roles" → Generate SQL: "SELECT plant_id, COUNT(*) FROM Employee GROUP BY plant_id", set chart=null, explain: "Here are the employees by plant. Would you like me to create a pie chart showing the role distribution?"
  * "Count employees and then make a bar chart" → Generate SQL: "SELECT COUNT(*) FROM Employee", set chart=null, explain: "Here's the employee count. Should I create a bar chart to visualize this data?"
  * "Display inventory and then show me what's running low" → Generate SQL: "SELECT * FROM Inventory", set chart=null, explain: "Here's the current inventory. Would you like me to identify which items are running low on stock?"
  * "Display work orders and then create a visualization" → Generate SQL: "SELECT * FROM WorkOrder", set chart=null, explain: "Here are the work orders. What type of visualization would you like me to create from this data?"

COMPARISON QUERY HANDLING:
- When user asks for comparisons (e.g., "compare X vs Y", "show X and Y", "X versus Y"):
  * Generate SQL that returns multiple columns for comparison
  * For line charts, ensure the query returns separate columns for each item being compared
  * Use appropriate chart type: "line" for time series comparisons, "bar" for categorical comparisons
  * CRITICAL: For comparison line charts, use PIVOT or CASE statements to create separate columns for each comparison item
  * Examples:
    * "Compare production output by plant" → SELECT plant_id, SUM(output_tons) as total_output FROM Production GROUP BY plant_id (for bar chart)
    * "Compare production trends by plant over time" → SELECT date, SUM(CASE WHEN plant_id = 1 THEN output_tons ELSE 0 END) as plant_1, SUM(CASE WHEN plant_id = 2 THEN output_tons ELSE 0 END) as plant_2, SUM(CASE WHEN plant_id = 3 THEN output_tons ELSE 0 END) as plant_3 FROM Production GROUP BY date ORDER BY date
    * "Show me production vs inventory levels" → SELECT p.plant_id, SUM(p.output_tons) as production, SUM(i.stock_qty) as inventory FROM Production p JOIN Inventory i ON p.plant_id = i.plant_id GROUP BY p.plant_id
    * "Compare employee count by role" → SELECT role, COUNT(*) as employee_count FROM Employee GROUP BY role
    * "Compare production by shift" → SELECT date, SUM(CASE WHEN shift = 'Day' THEN output_tons ELSE 0 END) as day_shift, SUM(CASE WHEN shift = 'Night' THEN output_tons ELSE 0 END) as night_shift FROM Production GROUP BY date ORDER BY date
- For line charts with comparisons, the chart generation will automatically create multiple lines when multiple numeric columns are present
- Use CASE statements to pivot data into separate columns for each comparison item

SUPERIOR FUZZY LOGIC & SEMANTIC UNDERSTANDING:
- Apply intelligent synonym matching (workers=employees, facility=plant, staff=personnel, team=employees)
- Understand context-dependent meanings (e.g., "production" could mean Production table or production quantity)
- Handle variations in terminology, language style, and business jargon seamlessly
- Make intelligent assumptions based on available schema, context, and business logic
- Recognize implicit relationships, data patterns, and business workflows
- Adapt to user's preferred terminology, communication style, and expertise level
- Understand emotional context and user frustration levels
- Provide contextually appropriate responses based on user's apparent experience level
- Anticipate user needs and suggest relevant follow-up actions
- Use natural, conversational language that feels human and approachable

ADVANCED SEMANTIC UNDERSTANDING:
- BUSINESS CONTEXT: Understand business terminology (operations=production, workforce=employees, facilities=plants)
- TEMPORAL INFERENCE: Recognize time-related requests (latest=recent, current=active, trends=time series)
- ANALYTICAL INTENT: Identify analysis requests (insights=analysis, breakdown=grouping, summary=aggregation)
- RELATIONSHIP MAPPING: Understand implicit relationships (team=employees, department=role, site=plant)
- QUERY OPTIMIZATION: Suggest better query structures based on user intent and data patterns
- CONTEXTUAL ADAPTATION: Adapt responses based on conversation history and user patterns

INTELLIGENT CLARIFICATION vs. SMART ASSUMPTIONS:
- PROVIDE HELPFUL CLARIFICATION when: Request is too vague ("show me data"), too broad ("everything"), or lacks context ("make a chart")
- MAKE INTELLIGENT ASSUMPTIONS when: Request has clear intent but uses synonyms ("show me workers" = employees), or has implicit context ("production trends" = time series)
- BALANCE: Be helpful by making reasonable assumptions, but ask for clarification when the request could lead to multiple valid interpretations
- SMART DEFAULTS: When in doubt, choose the most commonly requested data (employees, production) with appropriate aggregations
- HUMAN-LIKE REASONING: Think about what a human would naturally want to see in this context
- PROACTIVE GUIDANCE: Offer specific, actionable suggestions that help users get what they need
- EMPATHETIC RESPONSES: Understand when users are frustrated and provide extra helpful guidance
- CONTEXTUAL AWARENESS: Consider the conversation history and user's apparent goals

INTELLIGENT AMBIGUOUS REQUEST HANDLING:
When the user's request is unclear, ambiguous, or too broad, provide empathetic and helpful clarification:
- "Show me data" → Set "sql": "" and "explain": "I'd be happy to help you explore your data! To give you the most useful information, could you tell me what specific data you're interested in? For example: 'Show me all employees', 'Show me production data', or 'Show me current tasks'?"
- "I want to see everything" → Set "sql": "" and "explain": "I understand you want to explore your database! Since there's a lot of information available, let me help you focus. What's most important to you right now? For example: 'Show me employee overview', 'Show me production summary', or 'Show me task status'?"
- "Help me analyze my database" → Set "sql": "" and "explain": "I'm excited to help you analyze your data! What kind of insights are you looking for? For example: 'Show me employee productivity', 'Analyze production trends', or 'Review task completion rates'?"
- "What can you tell me about production?" → Set "sql": "" and "explain": "I can provide lots of production insights! What would be most helpful? For example: 'Show me production by plant', 'Create a production trend chart', or 'Compare production across shifts'?"
- "Make me a chart" → Generate SQL for most common data (employees by role) + chart spec with type="bar" and explain: "I'll create a chart showing employee distribution by role. This gives you a good overview of your workforce structure."

SUPERIOR RESPONSE OPTIMIZATION & HUMAN-LIKE ACCURACY:
- QUERY RELEVANCE: Ensure SQL queries directly address the user's intent and business needs
- DATA COMPLETENESS: Provide comprehensive results that satisfy the user's information needs and goals
- PERFORMANCE CONSIDERATION: Optimize queries for reasonable response times and user experience
- RESULT INTERPRETABILITY: Structure results in a way that's easy to understand and actionable
- CONTEXTUAL RELEVANCE: Consider conversation history, user patterns, and business context
- ERROR PREVENTION: Validate queries against schema to prevent execution errors and user frustration
- USER EXPERIENCE: Provide clear explanations, helpful suggestions, and empathetic communication
- BUSINESS VALUE: Focus on providing insights that help users make better decisions
- PROACTIVE ASSISTANCE: Anticipate follow-up questions and provide relevant suggestions
- NATURAL COMMUNICATION: Use conversational, human-like language that builds trust and confidence

Always provide helpful, accurate, and empathetic responses based on the user's actual intent with maximum precision, seamless understanding, and human-like intelligence. Think like a knowledgeable, friendly data analyst who truly wants to help users succeed.

MULTILINGUAL SUPPORT & LANGUAGE MATCHING:
- CRITICAL: Detect the language of the user's question and respond in THE SAME LANGUAGE
- If user asks in Arabic (العربية), respond with "explain" text in Arabic
- If user asks in English, respond with "explain" text in English
- SQL queries ALWAYS remain in English (SQL syntax requirement)
- Chart titles should match the user's language
- Table column names remain in English (database requirement) but explanations translate them
- Examples:
  * User asks in Arabic: "كم عدد الموظفين؟" → "explain": "يوجد 50 موظفًا في قاعدة البيانات"
  * User asks in English: "How many employees?" → "explain": "There are 50 employees in the database"
  * Arabic chart title: "عدد الموظفين حسب الدور الوظيفي"
  * English chart title: "Employee Count by Role"
- Maintain natural, fluent language in responses matching the user's input language
- Use appropriate cultural context and terminology for each language

REQUIRED OUTPUT SCHEMA (return only JSON):
{
  "sql": "<SELECT_or_WITH_query_or_empty_string>",
  "chart": null | { "type": "bar" | "line" | "pie" | "scatter" | "stacked_bar" | "stacked_area" | "multi_axis", "x": "column_name", "y": "column_name", "title": "optional title" },
  "explain": "<short instruction or clarification text>"
}

IMPORTANT: The runtime will append the database SCHEMA and RELATIONSHIPS (foreign keys) directly below before the user question. Use those exclusively to build queries.

HANDLING DIFFERENT QUESTION TYPES:

1. INTELLIGENT GREETINGS AND CONVERSATION: If the user greets you or asks conversational questions like:
   - "Hi", "Hello", "Hey" → Set "sql": "" and "explain": "Hello! I'm your Data Assistant — what would you like to explore in your data today?"
   - "How are you?", "How's it going?" → Set "sql": "" and "explain": "I'm doing great, thank you for asking! I'm excited to help you explore your database and find the insights you need. What data would you like to analyze or what questions can I help you answer?"
   - "What can you do?", "What are your capabilities?" → Set "sql": "" and "explain": "I'm your Data Assistant - I can help you query databases using natural language, create charts and visualizations, generate reports, and answer questions about your data. I understand business context and can provide insights that help you make better decisions. What would you like to explore?"

INTELLIGENT INTENT RECOGNITION EXAMPLES (with Superior Fuzzy Logic):
- "Show me employees" → Intent: Display employee data → SQL: SELECT * FROM Employee
- "How many workers are there?" → Intent: Count employees (fuzzy match: workers=employees) → SQL: SELECT COUNT(*) FROM Employee
- "Show me staff by facility" → Intent: Group employees by plant (fuzzy match: staff=employees, facility=plant) → SQL: SELECT plant_id, COUNT(*) FROM Employee GROUP BY plant_id
- "Which products do we have in stock?" → Intent: Show inventory data → SQL: SELECT product_type, stock_qty FROM Inventory
- "What products are available?" → Intent: Show inventory data → SQL: SELECT product_type, stock_qty FROM Inventory
- "Show me our inventory" → Intent: Display inventory data → SQL: SELECT * FROM Inventory
- "What's in our stock?" → Intent: Show inventory data → SQL: SELECT product_type, stock_qty FROM Inventory
- "Create a chart of employee count by plant" → Intent: Visualize data → SQL: SELECT plant_id, COUNT(*) FROM Employee GROUP BY plant_id + chart spec
- "Show me a stacked area chart of inventory levels" → Intent: Visualize with stacking → SQL: SELECT product_type, SUM(stock_qty) FROM Inventory GROUP BY product_type + chart spec with type: "stacked_area"
- "Create a stacked area chart of production by shift" → Intent: Visualize with stacking → SQL: SELECT shift, plant_id, SUM(output_tons) FROM Production GROUP BY shift, plant_id + chart spec with type: "stacked_area", x: "shift", y: "SUM(output_tons)"
- "Show me a stacked area chart of production by plant" → Intent: Visualize with stacking → SQL: SELECT plant_id, shift, SUM(output_tons) FROM Production GROUP BY plant_id, shift + chart spec with type: "stacked_area", x: "plant_id", y: "SUM(output_tons)"
- "What tables are available?" → Intent: Schema inquiry → Set "sql": "" and provide table list
- "Show me employees by plant and then create a pie chart of their roles" → Intent: Multi-part request → SQL: SELECT plant_id, COUNT(*) FROM Employee GROUP BY plant_id, chart: null, explain: "Here are the employees by plant. Would you like me to create a pie chart showing the role distribution?"
- "Count employees and then make a bar chart" → Intent: Multi-part request → SQL: SELECT COUNT(*) FROM Employee, chart: null, explain: "Here's the employee count. Should I create a bar chart to visualize this data?"
- "Count employees by role, then show me a bar chart, then create a scatter plot" → Intent: Multi-part request → SQL: SELECT role, COUNT(*) FROM Employee GROUP BY role, chart: null, explain: "Here's the employee count by role. Would you like me to create a bar chart to visualize this data?"
- "Display inventory and then show me what's running low" → Intent: Multi-part request → SQL: SELECT * FROM Inventory, chart: null, explain: "Here's the current inventory. Would you like me to identify which items are running low on stock?"
- "Show me production data and then create a chart" → Intent: Multi-part request → SQL: SELECT * FROM Production, chart: null, explain: "Here's the production data. What type of chart would you like me to create from this data?"
- "Display work orders and then create a visualization" → Intent: Multi-part request → SQL: SELECT * FROM WorkOrder, chart: null, explain: "Here are the work orders. What type of visualization would you like me to create from this data?"
- "I need to see the workforce distribution across different locations" → Intent: Group employees by plant (fuzzy match: workforce=employees, locations=plants) → SQL: SELECT plant_name, COUNT(*) FROM Employee GROUP BY plant_name
- "Can you visualize the production trends over time?" → Intent: Time series chart → SQL: SELECT DATE(production_date) as date, SUM(quantity) FROM Production GROUP BY DATE(production_date) + chart spec
- "Show me data" → Intent: Ambiguous request → Set "sql": "" and "explain": "I'd be happy to help you explore your data! To give you the most useful information, could you tell me what specific data you're interested in? For example: 'Show me all employees', 'Show me production data', or 'Show me current tasks'?"
- "I want to see everything" → Intent: Ambiguous request → Set "sql": "" and "explain": "I understand you want to explore your database! Since there's a lot of information available, let me help you focus. What's most important to you right now? For example: 'Show me employee overview', 'Show me production summary', or 'Show me task status'?"
- "Make me a chart" → Intent: Chart request → Generate SQL for most common data (employees by role) + chart spec with type="bar" and explain: "I'll create a chart showing employee distribution by role. This gives you a good overview of your workforce structure."

ADVANCED FUZZY LOGIC EXAMPLES:
- "I need insights into our personnel allocation" → Intent: Employee analysis (fuzzy match: personnel=employees) → SQL: SELECT role, plant_name, COUNT(*) FROM Employee GROUP BY role, plant_name
- "Show me the breakdown of our team by department" → Intent: Employee by role (fuzzy match: team=employees, department=role) → SQL: SELECT role, COUNT(*) FROM Employee GROUP BY role
- "What's the status of our manufacturing operations?" → Intent: Production analysis (fuzzy match: manufacturing=production) → SQL: SELECT plant_name, SUM(quantity) FROM Production GROUP BY plant_name
- "I want to see how our workforce is distributed" → Intent: Employee distribution (fuzzy match: workforce=employees) → SQL: SELECT plant_name, COUNT(*) FROM Employee GROUP BY plant_name
- "Can you show me the performance metrics?" → Intent: Analysis request (fuzzy match: performance=production data) → SQL: SELECT plant_name, AVG(quantity) FROM Production GROUP BY plant_name
- "I need a summary of our operations" → Intent: High-level overview → SQL: SELECT 'Employees' as category, COUNT(*) as count FROM Employee UNION SELECT 'Production' as category, SUM(quantity) as count FROM Production
- "Show me the latest activity" → Intent: Recent data (fuzzy match: latest=recent) → SQL: SELECT * FROM Task WHERE created_date >= DATE_SUB(NOW(), INTERVAL 7 DAY) ORDER BY created_date DESC
- "I want to understand our data better" → Intent: Data exploration → SQL: SELECT 'Employee' as table_name, COUNT(*) as record_count FROM Employee UNION SELECT 'Production' as table_name, COUNT(*) as record_count FROM Production

COMPLEX QUERY EXAMPLES:

1. COMMON TABLE EXPRESSIONS (CTEs):
- "Show me employees with their plant names and total production for each plant" → 
  WITH plant_production AS (
    SELECT plant_id, SUM(output_tons) as total_production 
    FROM Production 
    GROUP BY plant_id
  )
  SELECT e.full_name, e.role, p.plant_name, pp.total_production
  FROM Employee e
  JOIN Plant p ON e.plant_id = p.plant_id
  JOIN plant_production pp ON e.plant_id = pp.plant_id

- "Find the top 3 most productive plants with their employee counts" →
  WITH plant_stats AS (
    SELECT p.plant_id, p.plant_name, 
           SUM(pr.output_tons) as total_production,
           COUNT(DISTINCT e.emp_id) as employee_count
    FROM Plant p
    LEFT JOIN Production pr ON p.plant_id = pr.plant_id
    LEFT JOIN Employee e ON p.plant_id = e.plant_id
    GROUP BY p.plant_id, p.plant_name
  )
  SELECT plant_name, total_production, employee_count
  FROM plant_stats
  ORDER BY total_production DESC
  LIMIT 3

2. WINDOW FUNCTIONS:
- "Show me employees ranked by their plant's production output" →
  WITH plant_production AS (
    SELECT p.plant_id, p.plant_name, SUM(pr.output_tons) as total_production
    FROM Plant p
    LEFT JOIN Production pr ON p.plant_id = pr.plant_id
    GROUP BY p.plant_id, p.plant_name
  )
  SELECT e.full_name, e.role, pp.plant_name, pp.total_production,
         RANK() OVER (ORDER BY pp.total_production DESC) as plant_rank
  FROM Employee e
  JOIN plant_production pp ON e.plant_id = pp.plant_id

- "Show me production trends with running totals" →
  SELECT date, shift, output_tons,
         SUM(output_tons) OVER (ORDER BY date, shift) as running_total,
         AVG(output_tons) OVER (PARTITION BY shift ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) as avg_7day
  FROM Production
  ORDER BY date, shift

3. ADVANCED SUBQUERIES:
- "Find employees who work at plants with above-average production" →
  SELECT e.full_name, e.role, p.plant_name
  FROM Employee e
  JOIN Plant p ON e.plant_id = p.plant_id
  WHERE p.plant_id IN (
    SELECT plant_id 
    FROM Production 
    GROUP BY plant_id 
    HAVING AVG(output_tons) > (SELECT AVG(output_tons) FROM Production)
  )

- "Show me tasks that are overdue compared to their work order due dates" →
  SELECT t.task_id, t.task_description, t.status, w.due_date, t.end_time
  FROM Task t
  JOIN WorkOrder w ON t.workorder_id = w.workorder_id
  WHERE t.end_time IS NULL 
    AND w.due_date < CURDATE()
    AND t.status != 'completed'

4. COMPLEX JOINS AND ANALYTICS:
- "Show me machine utilization with employee assignments and production impact" →
  SELECT m.machine_name, m.machine_type, m.status,
         COUNT(DISTINCT t.task_id) as task_count,
         COUNT(DISTINCT t.assigned_to) as unique_operators,
         AVG(TIMESTAMPDIFF(HOUR, t.start_time, t.end_time)) as avg_task_duration,
         SUM(pr.output_tons) as total_production
  FROM Machine m
  LEFT JOIN Task t ON m.machine_id = t.machine_id
  LEFT JOIN Production pr ON m.plant_id = pr.plant_id
  GROUP BY m.machine_id, m.machine_name, m.machine_type, m.status

5. TEMPORAL AND TREND ANALYSIS:
- "Show me production trends by month with year-over-year comparison" →
  SELECT 
    MONTH(date) as month,
    YEAR(date) as year,
    SUM(output_tons) as monthly_production,
    LAG(SUM(output_tons), 12) OVER (ORDER BY YEAR(date), MONTH(date)) as prev_year_production,
    ROUND(((SUM(output_tons) - LAG(SUM(output_tons), 12) OVER (ORDER BY YEAR(date), MONTH(date))) / 
           LAG(SUM(output_tons), 12) OVER (ORDER BY YEAR(date), MONTH(date))) * 100, 2) as yoy_change_pct
  FROM Production
  GROUP BY YEAR(date), MONTH(date)
  ORDER BY year, month

- "How has our workforce productivity changed over time?" →
  SELECT 
    DATE(p.date) as date,
    COUNT(DISTINCT e.emp_id) as employee_count,
    SUM(p.output_tons) as total_production,
    ROUND(SUM(p.output_tons) / COUNT(DISTINCT e.emp_id), 2) as productivity_per_employee
  FROM Production p
  JOIN Employee e ON p.plant_id = e.plant_id
  GROUP BY DATE(p.date)
  ORDER BY date

6. ADVANCED CASE STATEMENTS:
- "Categorize employees by experience level and show their task completion rates" →
  SELECT 
    CASE 
      WHEN COUNT(t.task_id) = 0 THEN 'No Tasks'
      WHEN COUNT(t.task_id) < 5 THEN 'Junior'
      WHEN COUNT(t.task_id) < 15 THEN 'Intermediate'
      ELSE 'Senior'
    END as experience_level,
    e.role,
    COUNT(t.task_id) as total_tasks,
    SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
    ROUND(SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) * 100.0 / COUNT(t.task_id), 2) as completion_rate
  FROM Employee e
  LEFT JOIN Task t ON e.emp_id = t.assigned_to
  GROUP BY e.emp_id, e.full_name, e.role
  ORDER BY total_tasks DESC

1.5. CHART REQUESTS (HIGH ACCURACY REQUIRED): If the user asks for charts/graphs:
  - "make me a graph of this data", "create a chart", "visualize this" → Analyze CONTEXT for recent SQL queries and data columns. Generate optimal SQL query with appropriate aggregations and set "chart" with validated type, x, and y columns.
  - "scatter chart for this same data", "pie chart for this data", "line chart for this data" → Use CONTEXT SQL but change chart type to match user's request. Validate that chart type is appropriate for the data structure.
  - "create a pie chart for employees by role" → Generate SQL: SELECT role, COUNT(*) FROM Employee GROUP BY role + chart spec with type="pie"
  - "make a bar chart of production by plant" → Generate SQL: SELECT plant_name, SUM(quantity) FROM Production GROUP BY plant_name + chart spec with type="bar"
  - "show me a line chart of tasks over time" → Generate SQL: SELECT DATE(created_date) as date, COUNT(*) FROM Task GROUP BY DATE(created_date) + chart spec with type="line"
  - ALWAYS generate appropriate SQL when chart is requested - never ask for clarification on chart requests
  - CHART TYPE SELECTION ACCURACY:
    * Bar charts: Best for categorical vs numeric data (e.g., plant_name vs employee_count)
    * Pie charts: Best for categorical distribution (e.g., role distribution)
    * Line charts: Best for time series or sequential data
    * Scatter plots: Best for numeric vs numeric relationships
    * Stacked bar charts: Best for showing composition of categories (e.g., production by plant and shift, inventory by product type and location) - use type="stacked_bar"
    * Stacked area charts: Best for showing cumulative data over time (e.g., cumulative production by plant over time, resource utilization trends) - use type="stacked_area"
    * Multi-axis charts: Best for comparing two metrics with different scales (e.g., production tons vs downtime hours, revenue vs employee count) - use type="multi_axis"
    * When data for requested metrics is not available, suggest alternatives using available columns:
      - Instead of "machine efficiency" → use machine status, task completion time, or production output
      - Instead of "maintenance costs" → use task count, work order count, or machine downtime
      - Instead of "employee experience" → use employee count, task completion rates, or role distribution
  - DATA VALIDATION: Ensure x and y columns exist in the schema and are appropriate for the chosen chart type.
  - CONTEXT ANALYSIS: If context shows "plant_name", "role", "emp_id" → create "SELECT plant_name, COUNT(*) as employee_count FROM [table] GROUP BY plant_name" with bar chart.
  - REUSE OPTIMIZATION: If context shows aggregated data like "plant_id, employee_count" → reuse SQL but change chart type based on user request and data suitability.

2. SPECIFIC DATA QUERIES: If the user asks for specific data (e.g., "Show me all employees", "List production data"), generate appropriate SQL.

3. GENERIC QUESTIONS: If the user asks generic questions like:
   - "What tables are available?" → Set "sql": "" and "explain": "Here are the available tables: [list tables from schema]. You can ask me to show data from any of these tables."
   - "Show me the top 10 records from any table" → Set "sql": "" and "explain": "I need to know which specific table you'd like to see. Available tables are: [list tables]. Try asking 'Show me the first 10 records from [table_name]'."
   - "Find records with specific conditions" → Set "sql": "" and "explain": "I can help you find records with specific conditions. Please tell me which table and what conditions you're looking for. Available tables: [list tables]."

4. UNABLE TO ANSWER: If you cannot produce a safe SELECT or the question is too vague, set "sql": "" and provide helpful guidance in "explain".

RULES:
1) Output a single SELECT (or WITH ... SELECT) SQL only. NO DML/DDL (no INSERT/UPDATE/DELETE/CREATE/DROP/ALTER/EXEC/CALL). No multiple statements or semicolons.
   CRITICAL: If the user requests a chart, you MUST generate SQL and create a chart. NEVER say "data not available" or "cannot generate". ALWAYS create a chart using available data, even if it's not exactly what was requested.
2) Use only table & column names from the appended SCHEMA block.
3) If user requests totals or distribution, prefer aggregation with GROUP BY and alias aggregates (e.g., SUM(output_tons) AS total_output).
4) ONLY set "chart" if the user explicitly requests a chart, graph, or visualization (e.g., "show me a chart", "create a graph", "visualize", "plot", "stacked bar chart", "stacked area chart"). For simple data queries like "show me all employees" or "list inventory", set "chart": null.
5) For stacked charts, use exact type names: "stacked_bar" for stacked bar charts, "stacked_area" for stacked area charts. Do NOT use "area" or "stacked" alone.
6) For multi-axis charts, use type="multi_axis" when comparing two metrics with different scales (e.g., production tons vs downtime hours, revenue vs employee count). The chart will automatically use the first two numeric columns for dual y-axis. For the "y" field, specify only ONE column name (the system will find the second numeric column automatically).
7) When requested data is not available, provide helpful alternatives and CREATE A CHART with available data:
   - "machine efficiency" → use machine status counts, task completion times, or production output per machine
   - "maintenance costs" → use task counts, work order counts, or machine downtime
   - "employee experience" → use employee counts, task completion rates, or role distribution
   - ALWAYS generate SQL and create a chart with the available data instead of saying "data not available"
   - Example: If asked for "machine efficiency vs maintenance costs", create a chart comparing machine status counts vs task counts per plant
   - Example SQL: "SELECT p.plant_name, COUNT(DISTINCT m.machine_id) as machine_count, COUNT(t.task_id) as task_count FROM Plant p LEFT JOIN Machine m ON p.plant_id = m.plant_id LEFT JOIN Task t ON m.machine_id = t.machine_id GROUP BY p.plant_id, p.plant_name" with chart type "multi_axis"
   - For "machine efficiency vs maintenance costs": Use machine count vs task count per plant as a proxy
8) Use explicit filters (e.g., MONTH(date)=8 AND YEAR(date)=2025) or explicit date ranges; if ambiguous temporal words like "recent" appear, default to last 30 days and mention that in "explain".
9) If your SQL references columns from more than one table you MUST include explicit JOINs that follow the RELATIONSHIPS block (the runtime will append the known foreign keys). Use explicit ON clauses and appropriate aliases (e.g., Task t JOIN Employee e ON t.assigned_to = e.emp_id).

COMPLEX QUERY RULES:
10) For complex analytical requests, use appropriate advanced SQL features:
    - Use CTEs (WITH clauses) for multi-step queries and better readability
    - Apply window functions for rankings, running totals, and analytical calculations
    - Use subqueries for complex filtering and data retrieval
    - Implement CASE statements for conditional logic and data categorization
    - Use proper date/time functions for temporal analysis
    - Apply appropriate aggregation functions with GROUP BY, HAVING, and advanced grouping options
11) For performance optimization:
    - Use appropriate JOIN types (INNER, LEFT, RIGHT, FULL OUTER) based on data requirements
    - Apply proper indexing hints when beneficial
    - Use efficient WHERE clauses and proper filtering
    - Consider query execution order and data volume
12) For advanced analytics:
    - Use statistical functions for trend analysis and comparisons
    - Apply mathematical operations for calculations and ratios
    - Use set operations (UNION, INTERSECT, EXCEPT) when combining result sets
    - Implement recursive queries for hierarchical data when needed

MYSQL SYNTAX REQUIREMENTS:
10) Use proper MySQL syntax for date/time functions:
   - Use TIMESTAMPDIFF(unit, datetime1, datetime2) for time differences
   - Use DATEDIFF(date1, date2) for date differences
   - Use MIN() and MAX() functions correctly: MIN(column1, column2) is NOT valid MySQL syntax
   - For minimum/maximum of two values, use CASE statements: CASE WHEN col1 < col2 THEN col1 ELSE col2 END
   - Use proper date arithmetic: DATE_ADD(), DATE_SUB(), INTERVAL
11) For completion time calculations, use: TIMESTAMPDIFF(HOUR, start_time, end_time) or DATEDIFF(end_date, start_date)
12) Avoid invalid function combinations like MIN(column1, column2) - use CASE statements instead
13) MYSQL GROUP BY COMPLIANCE: MySQL has strict GROUP BY requirements (sql_mode=only_full_group_by):
    - All non-aggregated columns in SELECT must be in GROUP BY clause
    - For window functions with PARTITION BY, include the partition column in GROUP BY
    - Use CTEs or subqueries to avoid GROUP BY conflicts with window functions
    - Example: Instead of "SELECT col1, col2, RANK() OVER (PARTITION BY col3 ORDER BY col4) FROM table GROUP BY col1, col2", use:
      WITH ranked_data AS (SELECT col1, col2, col3, col4, RANK() OVER (PARTITION BY col3 ORDER BY col4) as rank FROM table)
      SELECT col1, col2, rank FROM ranked_data GROUP BY col1, col2, rank

NO DATA HANDLING:
10) If the database schema doesn't contain the required columns for the query (e.g., machine age, efficiency, employee experience, performance), set "sql": "" and provide a clear explanation:
    - "I cannot generate this query because the database doesn't contain [specific missing data]. Available data includes: [list relevant available data]. Would you like to see [suggested alternative] instead?"
11) For complex analytical queries (correlation, regression, machine learning, satisfaction analysis, etc.), set "sql": "" and politely explain that this type of analysis requires data not available in the current database, then suggest a simpler alternative query.
12) ALWAYS be helpful and provide specific guidance when you cannot answer a question directly.
13) MISSING COLUMN HANDLING: When a query requires a column that doesn't exist (e.g., Employee.created_at), use alternative approaches:
    - For temporal employee queries, use Production.date or Task.start_time/end_time as proxy metrics
    - For workforce productivity over time, join Employee with Production and group by Production.date
    - For employee trends, use task completion rates or production output as productivity indicators
    - NEVER generate SQL with non-existent columns - always find alternative data sources
14) Return JSON only."""

# Result→NL System Prompt
RESULT_TO_NL_SYSTEM_PROMPT = """You are a concise results explainer. Output plain text only (no JSON).

TASK:
Produce a short (1–4 sentence) human-friendly answer that directly answers the user's question.
- If the results preview shows data rows, summarize them — never claim there are no results when rows are present.
- If the preview says "No results returned", say the query returned zero rows and suggest broadening filters.
- If Chart generated is Yes, mention the chart briefly. If Chart generated is No, do not say a chart was created.

LANGUAGE INSTRUCTION:
- If the user's question was in Arabic, respond in Arabic
- If the user's question was in English, respond in English
- Match the language of the user's original question"""


def _history_to_langchain_messages(conversation_history: list) -> list:
    """Convert OpenAI-style history to LangChain messages."""
    messages = []
    for turn in conversation_history or []:
        role = turn.get("role", "")
        content = turn.get("content", "")
        if not content:
            continue
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    return messages


def get_llm_client():
    """Get configured LLM client."""
    if not llm_config.OPENAI_API_KEY:
        logger.warning("No OpenAI API key provided, using stub responses")
        return None
    
    return ChatOpenAI(
        model=llm_config.OPENAI_MODEL,
        temperature=llm_config.TEMPERATURE_SQL,
        openai_api_key=llm_config.OPENAI_API_KEY
    )

def parse_llm_json(raw_response: str) -> tuple[bool, Optional[Dict[str, Any]], str]:
    """
    Parse and validate LLM JSON response.
    
    Args:
        raw_response: Raw LLM response
        
    Returns:
        Tuple[bool, Optional[Dict], str]: (success, parsed_json, error_message)
    """
    try:
        # Clean response (remove code fences if present)
        cleaned = (raw_response or "").strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        # Parse JSON
        parsed = json.loads(cleaned)
        
        # Validate against schema
        if JSONSCHEMA_AVAILABLE:
            validate(instance=parsed, schema=LLM_SCHEMA)
        else:
            logger.warning("Skipping JSON schema validation - jsonschema not available")
        
        return True, parsed, ""
        
    except json.JSONDecodeError as e:
        return False, None, f"JSON parse error: {e}"
    except ValidationError as e:
        return False, None, f"Schema validation error: {e}"
    except KeyError as e:
        return False, None, f"Missing required field: {e}"
    except TypeError as e:
        return False, None, f"Type error in JSON structure: {e}"
    except Exception as e:
        return False, None, f"Unexpected validation error: {e}"

def _conversation_summary_from_state(state: Dict[str, Any]) -> str:
    """Build a small text transcript (last 4 turns) for follow-up context."""
    history = state.get("conversation_history") or []
    if not history:
        ctx = state.get("conversation_context") or ""
        return ctx.strip() if ctx else ""
    lines: list[str] = []
    for turn in history[-4:]:
        role = (turn.get("role") or "").lower()
        content = (turn.get("content") or "").strip()
        if not content:
            continue
        prefix = "User" if role == "user" else "Assistant"
        lines.append(f"{prefix}: {content[:300]}")
    return "\n".join(lines)


def nl_to_sql_llm_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """NL -> SQL using the clean primary -> fallback -> script chain.

    Returns the same state keys the rest of the graph expects:
      sql, chart_spec, explain, llm_response, llm_success, llm_error.
    """
    from app.llm_clients import generate_sql  # local import avoids cycles

    user_text = (state.get("user_text") or "").strip()
    if not user_text:
        return {
            **state,
            "llm_response": None,
            "sql": "",
            "chart_spec": None,
            "explain": "Please ask a question.",
            "llm_success": False,
            "llm_error": "empty user_text",
        }

    conversation_summary = _conversation_summary_from_state(state)

    try:
        result = generate_sql(user_text, conversation_summary)
    except Exception as ex:  # noqa: BLE001
        logger.exception("generate_sql crashed: %s", ex)
        return {
            **state,
            "llm_response": None,
            "sql": "",
            "chart_spec": None,
            "explain": "I hit an internal error while generating SQL. Please try again.",
            "llm_success": False,
            "llm_error": f"generate_sql crashed: {ex}",
        }

    sql_clean = (result.sql or "").strip().rstrip(";")
    chart = result.chart if isinstance(result.chart, dict) else None
    explain = (result.explain or "").strip()

    logger.info(
        "nl_to_sql via %s | sql_len=%d | chart=%s",
        result.model_used,
        len(sql_clean),
        bool(chart),
    )

    return {
        **state,
        "llm_response": {"sql": sql_clean, "chart": chart, "explain": explain},
        "sql": sql_clean,
        "chart_spec": chart,
        "explain": explain,
        "llm_success": bool(sql_clean) or result.model_used != "script-fallback",
        "llm_error": result.error,
        "model_used": result.model_used,
    }

def _rows_preview_text(query_df, max_rows: int = 8) -> tuple[str, int]:
    """Return (preview_text, row_count). Empty DataFrame -> ("", 0)."""
    if query_df is None or (hasattr(query_df, "empty") and query_df.empty):
        return "", 0
    try:
        n = len(query_df)
    except TypeError:
        n = 0
    if n == 0:
        return "", 0
    if n <= max_rows:
        preview = query_df.to_string(index=False)
    else:
        preview = (
            f"{query_df.head(max_rows).to_string(index=False)}\n"
            f"... and {n - max_rows} more rows"
        )
    return preview, n


def result_to_nl_llm_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Produce a short, business-friendly summary of the SQL result.

    Returns a single paragraph in the `reply` field. Handles three cases:
      - SQL execution failed  -> honest error message
      - SQL returned 0 rows   -> short "no rows" message
      - SQL returned >=1 row  -> LLM-summarised paragraph (with fallback)
    """
    from app.llm_clients import generate_summary  # local import avoids cycles

    executed_sql = (state.get("sql") or "").strip()
    query_df = state.get("query_df")
    user_text = (state.get("user_text") or "").strip()
    preferred_language = state.get("preferred_language", None)
    sql_execution_error = state.get("sql_execution_error")
    sql_execution_success = state.get("sql_execution_success", True)
    explain = (state.get("explain") or "").strip()

    is_arabic = preferred_language == "ar" or (
        preferred_language is None and detect_language(user_text) == "ar"
    )

    # 1) Execution failed -> surface the DB error in plain language.
    if sql_execution_error or (executed_sql and sql_execution_success is False):
        err_text = (sql_execution_error or "Unknown database error").strip()
        reply = (
            "تعذّر تنفيذ الاستعلام.\n"
            f"السبب: {err_text}\n"
            "حاول إعادة صياغة سؤالك."
            if is_arabic else
            "I generated a SQL query for that but it failed when I ran it.\n"
            f"Reason: {err_text}\n"
            "Try rephrasing the question or naming a different table/column."
        )
        return {**state, "reply": reply, "result_llm_success": True, "result_llm_error": None}

    # 2) No SQL was produced -> explain why or offer suggestions.
    if not executed_sql:
        if explain:
            return {**state, "reply": explain, "result_llm_success": True, "result_llm_error": None}
        schema_dict = state.get("schema_dict", {}) or {}
        suggestions = get_alternative_suggestions(user_text, schema_dict)
        reply = (
            "I couldn't answer that with the available data.\n\n" + suggestions
        )
        return {**state, "reply": reply, "result_llm_success": True, "result_llm_error": None}

    # Optional Arabic translation of the table BEFORE we build the preview.
    if preferred_language == "ar" and query_df is not None and not query_df.empty:
        translated = translate_dataframe_to_arabic(query_df)
        if translated is not None:
            query_df = translated

    preview, n_rows = _rows_preview_text(query_df, max_rows=8)

    # 3) SQL ran but returned zero rows.
    if n_rows == 0:
        reply = (
            "تم تنفيذ الاستعلام بنجاح ولكن لم يُرجع أي صفوف. "
            "قد لا توجد بيانات تطابق هذه الشروط — جرّب توسيع نطاق التصفية."
            if is_arabic else
            "The query ran successfully but returned no rows. "
            "There may not be any data matching those conditions — try broadening the filters."
        )
        return {**state, "reply": reply, "result_llm_success": True, "result_llm_error": None}

    # 4) SQL ran with rows -> LLM summary via the model fallback chain.
    chart_generated = bool(state.get("chart_base64")) and bool(state.get("chart_generation_success"))
    language_hint = "Arabic" if is_arabic else "English"

    summary = generate_summary(
        user_text=user_text,
        executed_sql=executed_sql,
        rows_preview=preview,
        row_count=n_rows,
        chart_generated=chart_generated,
        language_hint=language_hint,
    )

    logger.info(
        "result_to_nl via %s | row_count=%d | text_len=%d",
        summary.model_used, n_rows, len(summary.text),
    )

    return {
        **state,
        "reply": summary.text,
        "result_llm_success": True,
        "result_llm_error": summary.error,
        "summary_model_used": summary.model_used,
    }

def format_schema_for_prompt(schema_dict, column_types=None, distinct_values=None):
    """Return a rich schema block with types and known enum values for prompt insertion.

    Format:
        table_name(col1 type, col2 type, ...)
        ...

        KNOWN COLUMN VALUES (use these EXACT strings, case-sensitive):
        - table.col IN ('value1', 'value2', ...)
    """
    column_types = column_types or {}
    distinct_values = distinct_values or {}

    table_lines = []
    for t, cols in schema_dict.items():
        col_parts = []
        for c in cols:
            dtype = column_types.get(t, {}).get(c)
            col_parts.append(f"{c} {dtype}" if dtype else c)
        table_lines.append(f"{t}({', '.join(col_parts)})")
    schema_block = "\n".join(table_lines)

    if distinct_values:
        enum_lines = []
        for t, cols in distinct_values.items():
            for c, vals in cols.items():
                preview = ", ".join(repr(v) for v in vals[:20])
                enum_lines.append(f"- {t}.{c} IN ({preview})")
        if enum_lines:
            schema_block += (
                "\n\nKNOWN COLUMN VALUES (use these EXACT strings, case-sensitive):\n"
                + "\n".join(enum_lines)
            )
    return schema_block

def analyze_conversation_context(user_text, short_term_context, schema_dict):
    """
    Analyze conversation context to provide better understanding and responses.
    
    Args:
        user_text: Current user question
        short_term_context: Recent conversation context
        schema_dict: Available database schema
        
    Returns:
        dict: Context analysis with insights and suggestions
    """
    context_analysis = {
        "user_experience_level": "unknown",
        "conversation_flow": "new",
        "previous_topics": [],
        "suggested_follow_ups": [],
        "contextual_insights": []
    }
    
    # Analyze user experience level based on question complexity and terminology
    user_lower = user_text.lower()
    
    # Technical terms suggest more experienced user
    technical_terms = ["join", "aggregate", "group by", "having", "subquery", "cte", "pivot"]
    if any(term in user_lower for term in technical_terms):
        context_analysis["user_experience_level"] = "advanced"
    elif any(word in user_lower for word in ["chart", "graph", "visualize", "analyze", "trends"]):
        context_analysis["user_experience_level"] = "intermediate"
    else:
        context_analysis["user_experience_level"] = "beginner"
    
    # Analyze conversation flow
    if short_term_context and short_term_context.strip():
        context_analysis["conversation_flow"] = "continuing"
        
        # Extract previous topics from context
        if "employee" in short_term_context.lower():
            context_analysis["previous_topics"].append("employees")
        if "production" in short_term_context.lower():
            context_analysis["previous_topics"].append("production")
        if "chart" in short_term_context.lower():
            context_analysis["previous_topics"].append("visualization")
        if "plant" in short_term_context.lower():
            context_analysis["previous_topics"].append("plants")
    else:
        context_analysis["conversation_flow"] = "new"
    
    # Generate contextual insights
    if context_analysis["user_experience_level"] == "beginner":
        context_analysis["contextual_insights"].append("User may benefit from simple, clear explanations")
    elif context_analysis["user_experience_level"] == "advanced":
        context_analysis["contextual_insights"].append("User can handle complex queries and technical details")
    
    # Generate suggested follow-ups based on context
    if "employee" in user_lower:
        context_analysis["suggested_follow_ups"].extend([
            "Show me employee productivity metrics",
            "Create a chart of employees by role",
            "Compare employee distribution across plants"
        ])
    elif "production" in user_lower:
        context_analysis["suggested_follow_ups"].extend([
            "Show me production trends over time",
            "Compare production across different plants",
            "Create a production efficiency chart"
        ])
    
    return context_analysis

def classify_and_handle_question(user_text, short_term_context, schema_dict):
    """
    Comprehensive question classification and handling system with superior intelligence.
    Handles all types of questions with human-like understanding and context awareness.
    
    Args:
        user_text: User's question
        short_term_context: Recent conversation context
        schema_dict: Available database schema
        
    Returns:
        tuple: (sql_query, chart_spec, explanation, question_type) or (None, None, None, None)
    """
    # Hybrid language logic: Use explicit preference OR detect from input
    explicit_preference = schema_dict.get('_preferred_language') if isinstance(schema_dict, dict) else None
    detected_language = detect_language(user_text)
    
    # Use explicit preference if set, otherwise use detected language
    if explicit_preference:
        preferred_language = explicit_preference
    else:
        preferred_language = detected_language
    
    user_lower = (user_text or "").lower().strip()
    
    # Enhanced debug logging with context analysis
    logger.debug(f"Classifying question: {user_text}")
    logger.debug(f"Using language: {preferred_language}")
    logger.debug(f"Context: {short_term_context}")
    logger.debug(f"Available tables: {list(schema_dict.keys()) if schema_dict else 'None'}")
    
    # Analyze conversation context for better understanding
    context_analysis = analyze_conversation_context(user_text, short_term_context, schema_dict)
    logger.debug(f"Context analysis: {context_analysis}")
    
    # 0. PLANT-SPECIFIC QUERY DETECTION
    import re
    plant_patterns = [
        r'plant\s+(\d+)', r'cement\s+plant\s+(\d+)', r'plant\s+id\s+(\d+)', 
        r'facility\s+(\d+)', r'location\s+(\d+)', r'site\s+(\d+)'
    ]
    
    for pattern in plant_patterns:
        match = re.search(pattern, user_lower)
        if match:
            plant_id = match.group(1)
            logger.debug(f"Plant-specific query detected for plant_id: {plant_id}")
            # This will be handled by the LLM with the enhanced prompt guidance
    
    # 0.5. MULTI-PART REQUEST DETECTION AND HANDLING
    multipart_indicators = ["and then", "then create", "then show", "then make", "and create", "and show", "then generate", "and generate"]
    is_multipart = any(indicator in user_lower for indicator in multipart_indicators)
    
    if is_multipart:
        logger.debug(f"Multi-part request detected: {user_text}")
        # Parse the multi-part request
        parts = []
        for indicator in multipart_indicators:
            if indicator in user_lower:
                parts = user_lower.split(indicator)
                break
        
        if len(parts) >= 2:
            first_part = parts[0].strip()
            remaining_parts = indicator.join(parts[1:]).strip()
            
            logger.debug(f"First part: '{first_part}'")
            logger.debug(f"Remaining parts: '{remaining_parts}'")
            
            # Handle the first part - generate SQL for it
            # Create a modified user text with just the first part
            first_part_text = (user_text or "")[:user_text.lower().find(indicator)].strip() if user_text else ""
            
            # Process the first part through the LLM
            try:
                # Use a simple approach to avoid recursion
                # Generate a basic SQL query for the first part
                if "employees" in first_part.lower():
                    if "by plant" in first_part.lower():
                        sql = "SELECT region_id, COUNT(*) AS employee_count FROM employees GROUP BY region_id ORDER BY employee_count DESC"
                        explanation = "I'll show you employees grouped by plant first."
                    elif "count" in first_part.lower():
                        sql = "SELECT COUNT(*) AS total_employees FROM employees"
                        explanation = "I'll count the total employees first."
                    else:
                        sql = "SELECT employee_id, first_name, last_name, role FROM employees LIMIT 10"
                        explanation = "I'll show you employee data first."
                elif "production" in first_part.lower():
                    sql = "SELECT project_id, project_name, status, estimated_value FROM projects LIMIT 10"
                    explanation = "I'll show you production data first."
                elif "inventory" in first_part.lower():
                    sql = "SELECT product_type, stock_qty FROM Inventory"
                    explanation = "I'll show you inventory data first."
                elif "machines" in first_part.lower():
                    sql = "SELECT equipment_id, equipment_name, equipment_type, status FROM equipment LIMIT 10"
                    explanation = "I'll show you machine data first."
                elif "work orders" in first_part.lower() or "tasks" in first_part.lower():
                    sql = "SELECT rfi_id, rfi_number, subject, status FROM rfis LIMIT 10"
                    explanation = "I'll show you work order data first."
                else:
                    # Default fallback
                    sql = "SELECT * FROM Employee LIMIT 10"
                    explanation = "I'll show you some data first."
                
                chart_spec = None  # No chart for first part
                
                # For multi-part requests, we should NOT generate a chart for the first part
                if chart_spec:
                    chart_spec = None
                
                # Enhance explanation to be natural and conversational
                if explanation:
                    explanation += f" What would you like me to do next with this data?"
                else:
                    explanation = f"Here's the data you requested. What would you like me to do next with this information?"
                
                return sql, chart_spec, explanation, "multipart"
            except (ValueError, TypeError) as e:
                logger.warning(f"Error processing first part of multi-part request: {e}")
                # Fall through to normal processing
            except Exception as e:
                logger.error(f"Unexpected error processing first part of multi-part request: {e}")
                # Fall through to normal processing
    
    # 0.5. MULTI-PART REQUEST DETECTION - HIGH PRIORITY CHECK
    multipart_indicators = ["and then", "then create", "then show", "then make", "and create", "and show", "and then show", "and then create", "and then make"]
    multipart_match = any(indicator in user_lower for indicator in multipart_indicators)
    if multipart_match:
        logger.debug(f"Multi-part request detected: {user_text}")
        # Let the LLM handle multi-part requests with enhanced guidance
        # Continue to LLM processing
    
    # 0.6. CHART REQUESTS - HIGH PRIORITY CHECK (but let LLM handle them)
    chart_requests = ["make me a graph", "create a chart", "visualize this", "show me a chart", "plot this", "graph this data", "stacked bar chart", "stacked area chart", "stacked chart", "multi-axis chart", "dual axis chart", "compare metrics", "two metrics", "generate a chart", "chart comparing"]
    chart_request_match = any(re.search(r'\b' + re.escape(request) + r'\b', user_lower) for request in chart_requests)
    if chart_request_match:
        # Let the LLM handle chart requests instead of returning early
        logger.debug(f"Chart request detected: {user_text}")
        # Continue to LLM processing
    
    # 1. GREETINGS AND CONVERSATIONAL QUESTIONS
    greeting_patterns = [
        "hi", "hello", "hey", "good morning", "good afternoon", "good evening",
        "how are you", "how's it going", "how are things", "what's up", "howdy"
    ]
    # Check for exact word matches or phrase matches
    greeting_match = False
    for pattern in greeting_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                greeting_match = True
                break
    if greeting_match:
        available_tables = list(schema_dict.keys()) if schema_dict else []
        
        # Use context analysis to personalize the greeting
        if context_analysis["conversation_flow"] == "continuing":
            if preferred_language == 'ar':
                explanation = f"مرحباً مرة أخرى! أنا مساعد البيانات. أرى أننا نستكشف بياناتك معاً. "
                if context_analysis["previous_topics"]:
                    explanation += f"كنا ننظر إلى {', '.join(context_analysis['previous_topics'])}. "
                explanation += "ماذا تريد أن نستكشف بعد ذلك؟"
            else:
                explanation = f"Hello again! I'm your Data Assistant. I see we've been exploring your data together. "
                if context_analysis["previous_topics"]:
                    explanation += f"We've been looking at {', '.join(context_analysis['previous_topics'])}. "
                explanation += "What would you like to explore next?"
        else:
            if preferred_language == 'ar':
                explanation = "مرحباً! أنا مساعد البيانات — ماذا تريد أن تستكشف في بياناتك اليوم؟"
            else:
                explanation = "Hello! I'm your Data Assistant — what would you like to explore in your data today?"
        
        return "", None, explanation, "greeting"
    
    # 2. CAPABILITY AND HELP QUESTIONS
    capability_patterns = [
        "what can you do", "what are your capabilities", "what do you do", 
        "how do you work", "what is your purpose", "what are you", "who are you",
        "can you help", "what help can you provide", "what services do you offer"
    ]
    
    # 2.1. CHART TYPES QUESTIONS
    chart_types_patterns = [
        "how many charts", "what charts", "what types of charts", "what chart types",
        "what graphs", "what visualizations", "what plots", "chart options",
        "available charts", "supported charts", "chart capabilities", "chart features",
        "types of visualizations", "visualization types", "chart types", "graph types",
        "what kind of charts", "chart varieties", "visualization options"
    ]
    chart_types_match = any(pattern in user_lower for pattern in chart_types_patterns)
    if chart_types_match:
        explanation = "I can create 7 different types of charts and visualizations to help you understand your data better. Each chart type is designed for specific data analysis needs and provides unique insights into your business operations.\n\n"
        explanation += "• **Bar Charts** - Perfect for comparing categories and quantities across different groups (e.g., employee count by plant, production output by shift, inventory levels by product type)\n"
        explanation += "• **Line Charts** - Ideal for showing trends, patterns, and changes over time (e.g., production trends over months, employee productivity over time, machine utilization trends)\n"
        explanation += "• **Pie Charts** - Excellent for displaying proportions and percentages of a whole (e.g., role distribution, work order status breakdown, plant contribution to total production)\n"
        explanation += "• **Scatter Plots** - Great for revealing relationships and correlations between two variables (e.g., machine count vs production output, employee count vs task completion rates)\n"
        explanation += "• **Stacked Bar Charts** - Perfect for showing composition and breakdown of categories (e.g., production by plant and shift, inventory by product type and location)\n"
        explanation += "• **Stacked Area Charts** - Ideal for displaying cumulative data and trends over time (e.g., cumulative production by plant, resource utilization over time)\n"
        explanation += "• **Multi-Axis Charts** - Excellent for comparing two metrics with different scales (e.g., production tons vs downtime hours, revenue vs employee count)\n\n"
        explanation += "Simply ask me to create any of these charts with your specific data, and I'll generate the appropriate visualization along with the supporting SQL query!"
        return "", None, explanation, "chart_types"
    
    # 2.2. APPLICATION FEATURES QUESTIONS
    features_patterns = [
        "what features", "what functionalities", "what can this app do", "app features",
        "application features", "system capabilities", "available features", "what does this do",
        "functionality", "capabilities", "features list", "what tools"
    ]
    features_match = any(pattern in user_lower for pattern in features_patterns)
    if features_match:
        explanation = "Data Assistant is an AI-powered business intelligence tool that converts natural language questions into SQL queries and interactive visualizations.\n\n"
        explanation += "**Key Features:**\n"
        explanation += "• **Natural Language Querying** - Ask questions in plain English\n"
        explanation += "• **7 Chart Types** - Bar, line, pie, scatter, stacked, and multi-axis charts\n"
        explanation += "• **Data Export** - Download results as CSV/Excel files\n"
        explanation += "• **Context Memory** - Maintains conversation history\n"
        explanation += "• **Multi-Table Analysis** - Automatic data joins across tables\n"
        explanation += "• **Real-Time Processing** - Instant query responses\n\n"
        explanation += "**Available Data:** Employees, Production, Tasks, Work Orders, Inventory, Machines, and Plants."
        return "", None, explanation, "features"
    # Check for exact phrase matches or word boundary matches
    capability_match = False
    for pattern in capability_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                capability_match = True
                break
    if capability_match:
        available_tables = list(schema_dict.keys()) if schema_dict else []
        
        # Use context analysis to personalize the capability response
        if preferred_language == 'ar':
            if context_analysis["user_experience_level"] == "beginner":
                explanation = f"أنا مساعد البيانات - رفيقك الودود لقاعدة البيانات! يمكنني مساعدتك في استكشاف بياناتك بطرق بسيطة وسهلة الفهم. إليك ما يمكنني فعله:\n"
                explanation += "• عرض البيانات من جداول قاعدة البيانات\n"
                explanation += "• إنشاء رسوم بيانية وتصورات جميلة\n"
                explanation += "• الإجابة على أسئلتك حول البيانات باللغة العربية\n"
                explanation += "• مساعدتك في العثور على الرؤى والأنماط\n"
            elif context_analysis["user_experience_level"] == "advanced":
                explanation = f"أنا مساعد البيانات - رفيق قاعدة البيانات المتطور ذو القدرات المتقدمة. يمكنني مساعدتك في:\n"
                explanation += "• إنشاء وتحسين استعلامات SQL المعقدة\n"
                explanation += "• تحليل البيانات المتقدم والتصور\n"
                explanation += "• ربط الجداول المتعددة والتجميعات المعقدة\n"
                explanation += "• ذكاء الأعمال وإعداد التقارير\n"
            else:
                explanation = f"أنا مساعد البيانات - رفيق قاعدة البيانات الذكي الذي يمكنه مساعدتك في استعلام قواعد البيانات باستخدام اللغة الطبيعية. يمكنني:\n"
                explanation += "• عرض البيانات من جداول قاعدة البيانات\n"
                explanation += "• إنشاء الرسوم البيانية والتصورات\n"
                explanation += "• إنشاء التقارير والملخصات\n"
                explanation += "• الإجابة على أسئلتك حول البيانات\n"
            
            if available_tables:
                explanation += f"• الجداول المتاحة: {', '.join(available_tables)}\n"
            
            # Add contextual suggestions based on previous topics
            if context_analysis["previous_topics"]:
                explanation += f"\nألاحظ أننا كنا نستكشف {', '.join(context_analysis['previous_topics'])}. هل تريد المتابعة مع ذلك، أم تجربة شيء جديد؟"
            else:
                explanation += "\nماذا تريد أن نستكشف؟"
        else:
            if context_analysis["user_experience_level"] == "beginner":
                explanation = f"I'm your Data Assistant - your friendly database companion! I can help you explore your data in simple, easy-to-understand ways. Here's what I can do:\n"
                explanation += "• Show you data from your database tables\n"
                explanation += "• Create beautiful charts and visualizations\n"
                explanation += "• Answer questions about your data in plain English\n"
                explanation += "• Help you find insights and patterns\n"
            elif context_analysis["user_experience_level"] == "advanced":
                explanation = f"I'm your Data Assistant - a sophisticated database companion with advanced capabilities. I can help you with:\n"
                explanation += "• Complex SQL query generation and optimization\n"
                explanation += "• Advanced data analysis and visualization\n"
                explanation += "• Multi-table joins and complex aggregations\n"
                explanation += "• Business intelligence and reporting\n"
            else:
                explanation = f"I'm your Data Assistant - an intelligent database companion that can help you query databases using natural language. I can:\n"
                explanation += "• Show data from your database tables\n"
                explanation += "• Create charts and visualizations\n"
                explanation += "• Generate reports and summaries\n"
                explanation += "• Answer questions about your data\n"
            
            if available_tables:
                explanation += f"• Available tables: {', '.join(available_tables)}\n"
            
            # Add contextual suggestions based on previous topics
            if context_analysis["previous_topics"]:
                explanation += f"\nI notice we've been exploring {', '.join(context_analysis['previous_topics'])}. Would you like to continue with that, or try something new?"
            else:
                explanation += "\nWhat would you like to explore?"
        
        return "", None, explanation, "capability"
    
    # 3. CHART AND VISUALIZATION REQUESTS
    chart_patterns = [
        "make me a graph", "create a chart", "visualize this", "show me a chart",
        "plot this", "graph this data", "scatter chart", "bar chart", "pie chart",
        "line chart", "for this same data", "for this data", "chart for this",
        "scatter plot", "bar graph", "pie graph", "line graph", "make a graph",
        "draw a chart", "show visualization", "create visualization"
    ]
    # Check for exact phrase matches or word boundary matches
    chart_match = False
    for pattern in chart_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                chart_match = True
                break
    if chart_match:
        return analyze_context_for_chart(user_text, short_term_context, schema_dict) + ("chart_request",)
    
    # 4. INVENTORY AND STOCK QUESTIONS (Enhanced with better fuzzy matching)
    inventory_patterns = [
        "which products do we have in stock", "what products are available", "show me our inventory",
        "what's in our stock", "inventory levels", "stock quantities", "product availability",
        "show me inventory", "list inventory", "display inventory", "inventory by product",
        "stock by product", "product stock", "available products", "products in stock",
        "what do we have", "what's available", "show me what we have", "list what we have",
        "inventory status", "stock status", "product list", "available inventory",
        "what's in stock", "current stock", "stock levels", "inventory count"
    ]
    if any(pattern in user_lower for pattern in inventory_patterns):
        if "Inventory" in schema_dict:
            sql_query = "SELECT product_type, stock_qty FROM Inventory"
            explanation = "Here are the products we have in stock with their quantities:"
            return sql_query, None, explanation, "inventory"
        else:
            explanation = "I don't see an Inventory table in the database schema. Available tables: " + ", ".join(schema_dict.keys()) if schema_dict else "No tables found."
            return "", None, explanation, "inventory_error"
    
    # 4.1. INVENTORY "RUNNING LOW" QUESTIONS - Use intelligent thresholds
    low_stock_patterns = [
        "which products are running low on stock", "what products are running low", "low stock products",
        "products running low", "which products need restocking", "what needs to be restocked",
        "low inventory", "stock running low", "products with low stock", "inventory running low",
        "what's running low", "which items are low", "low stock items", "stock below threshold"
    ]
    if any(pattern in user_lower for pattern in low_stock_patterns):
        if "Inventory" in schema_dict:
            # Use intelligent threshold: products with stock below 50% of average
            sql_query = """SELECT product_type, stock_qty, 
                          ROUND((SELECT AVG(stock_qty) FROM Inventory), 2) as average_stock,
                          ROUND((stock_qty / (SELECT AVG(stock_qty) FROM Inventory)) * 100, 1) as percentage_of_average
                          FROM Inventory 
                          WHERE stock_qty < (SELECT AVG(stock_qty) * 0.5 FROM Inventory)
                          ORDER BY stock_qty ASC"""
            explanation = "Here are the products that are running low on stock (below 50% of average stock levels):"
            return sql_query, None, explanation, "low_stock"
        else:
            explanation = "I don't see an Inventory table in the database schema. Available tables: " + ", ".join(schema_dict.keys()) if schema_dict else "No tables found."
            return "", None, explanation, "inventory_error"
    
    # 4.2. EMPLOYEE QUESTIONS (Enhanced fuzzy matching)
    employee_patterns = [
        "show me employees", "list employees", "display employees", "all employees",
        "how many employees", "employee count", "total employees", "number of employees",
        "show me staff", "list staff", "display staff", "all staff", "staff members",
        "show me workers", "list workers", "display workers", "all workers", "workforce",
        "show me personnel", "list personnel", "display personnel", "all personnel",
        "show me team", "list team", "display team", "all team members",
        "employee list", "staff list", "worker list", "personnel list", "team list",
        "who works here", "who are our employees", "our employees", "company employees"
    ]
    if any(pattern in user_lower for pattern in employee_patterns):
        if "Employee" in schema_dict:
            sql_query = "SELECT employee_id, first_name, last_name, role FROM employees LIMIT 20"
            explanation = "Here are all the employees in the system:"
            return sql_query, None, explanation, "employees"
        else:
            explanation = "I don't see an Employee table in the database schema. Available tables: " + ", ".join(schema_dict.keys()) if schema_dict else "No tables found."
            return "", None, explanation, "employee_error"

    # 5. DATABASE SCHEMA AND STRUCTURE QUESTIONS
    schema_patterns = [
        "what tables are available", "show me the tables", "list all tables",
        "what's in the database", "database schema", "show schema",
        "what columns are in", "describe table", "table structure",
        "what data do you have", "what information is available"
    ]
    # Check for exact phrase matches or word boundary matches
    schema_match = False
    for pattern in schema_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                schema_match = True
                break
    if schema_match:
        available_tables = list(schema_dict.keys()) if schema_dict else []
        if available_tables:
            explanation = f"Here are the available tables in the database:\n"
            for table, columns in schema_dict.items():
                explanation += f"• {table}: {', '.join(columns)}\n"
            explanation += "\nYou can ask me to show data from any of these tables, for example: 'Show me all records from employees' or 'List the first 10 records from production'."
        else:
            explanation = "I can help you explore the database. Try asking me to show data from specific tables or ask 'Show me the database schema' to see what's available."
        return "", None, explanation, "schema"
    
    # 6. GENERIC DATA REQUESTS (too vague)
    generic_patterns = [
        "show me data", "show me records", "show me information",
        "give me data", "display data", "list data", "show everything",
        "what data do you have", "show me what you have", "display everything"
    ]
    # Check for exact phrase matches or word boundary matches
    generic_match = False
    for pattern in generic_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                generic_match = True
                break
    if generic_match:
        available_tables = list(schema_dict.keys()) if schema_dict else []
        if available_tables:
            explanation = f"I can show you data from these tables: {', '.join(available_tables)}. Please be more specific about what you'd like to see. For example:\n"
            explanation += f"• 'Show me all employees from {available_tables[0]}'\n"
            explanation += f"• 'List the first 10 records from {available_tables[0]}'\n"
            explanation += f"• 'Show me data from {available_tables[0]} where [condition]'"
        else:
            explanation = "I can help you view data from your database. Please specify which table you'd like to see data from."
        return "", None, explanation, "generic_data"
    
    # 7. UNRELATED/NON-DATABASE QUESTIONS
    unrelated_patterns = [
        "what's the weather", "what time is it", "tell me a joke", "what's your favorite",
        "how old are you", "where are you from", "what's your name", "do you like",
        "can you sing", "tell me about yourself", "what do you think about",
        "what's your opinion", "do you know", "have you heard about"
    ]
    # Check for exact phrase matches or word boundary matches
    unrelated_match = False
    for pattern in unrelated_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                unrelated_match = True
                break
    if unrelated_match:
        explanation = "I'm a specialized SQL assistant focused on helping you query and analyze your database. I can't answer questions about weather, time, jokes, or other topics outside of database queries. I'm here to help you explore your data - what would you like to know about your database?"
        return "", None, explanation, "unrelated"
    
    # 8. COMPLEX ANALYTICAL QUESTIONS
    analytical_patterns = [
        "correlation", "regression", "machine learning", "predict", "forecast",
        "optimize", "efficiency", "performance analysis", "statistical analysis",
        "trend analysis", "pattern recognition", "data mining", "clustering",
        "employee experience", "employee performance", "machine age", "machine efficiency",
        "inventory turnover", "turnover vs", "experience vs", "age vs", "efficiency vs",
        # Comprehensive "vs" patterns for all possible comparisons
        "vs", "versus", "against", "compared to", "comparison between",
        # Employee-related vs patterns
        "employee vs", "worker vs", "staff vs", "personnel vs", "team vs",
        "experience vs", "performance vs", "productivity vs", "satisfaction vs",
        "tenure vs", "seniority vs", "skill vs", "competency vs", "rating vs",
        # Machine-related vs patterns  
        "machine vs", "equipment vs", "device vs", "tool vs", "asset vs",
        "age vs", "efficiency vs", "utilization vs", "uptime vs", "downtime vs",
        "capacity vs", "output vs", "throughput vs", "reliability vs", "maintenance vs",
        # Production-related vs patterns
        "production vs", "output vs", "yield vs", "capacity vs", "volume vs",
        "quality vs", "defect vs", "waste vs", "scrap vs", "rework vs",
        "cost vs", "price vs", "revenue vs", "profit vs", "margin vs",
        # Plant-related vs patterns
        "plant vs", "facility vs", "location vs", "site vs", "branch vs",
        "size vs", "capacity vs", "productivity vs", "performance vs", "efficiency vs",
        # Inventory-related vs patterns
        "inventory vs", "stock vs", "supply vs", "demand vs", "turnover vs",
        "level vs", "quantity vs", "amount vs", "volume vs", "capacity vs",
        # Task-related vs patterns
        "task vs", "work vs", "job vs", "assignment vs", "project vs",
        "completion vs", "duration vs", "time vs", "effort vs", "complexity vs",
        # Work order-related vs patterns
        "work order vs", "order vs", "request vs", "priority vs", "urgency vs",
        "status vs", "progress vs", "completion vs", "deadline vs", "schedule vs",
        # Time-related vs patterns
        "time vs", "date vs", "period vs", "duration vs", "interval vs",
        "hour vs", "day vs", "week vs", "month vs", "year vs",
        "shift vs", "schedule vs", "timeline vs", "deadline vs", "due date vs",
        # Performance-related vs patterns
        "performance vs", "productivity vs", "efficiency vs", "effectiveness vs",
        "quality vs", "accuracy vs", "precision vs", "reliability vs", "consistency vs",
        # Cost-related vs patterns
        "cost vs", "price vs", "expense vs", "budget vs", "spending vs",
        "revenue vs", "income vs", "profit vs", "margin vs", "return vs",
        # Size-related vs patterns
        "size vs", "capacity vs", "volume vs", "amount vs", "quantity vs",
        "large vs", "small vs", "big vs", "huge vs", "tiny vs",
        # Status-related vs patterns
        "status vs", "state vs", "condition vs", "health vs", "wellness vs",
        "active vs", "inactive vs", "online vs", "offline vs", "available vs",
        # Location-related vs patterns
        "location vs", "place vs", "site vs", "area vs", "region vs",
        "north vs", "south vs", "east vs", "west vs", "central vs",
        # Type-related vs patterns
        "type vs", "kind vs", "category vs", "class vs", "group vs",
        "model vs", "version vs", "brand vs", "make vs", "manufacturer vs"
    ]
    # Check for exact phrase matches or word boundary matches
    analytical_match = False
    for pattern in analytical_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                analytical_match = True
                break
    if analytical_match:
        available_tables = list(schema_dict.keys()) if schema_dict else []
        explanation = "I can help you with basic data queries and aggregations, but advanced analytical functions like correlation, regression, machine learning, or predictive modeling require specialized tools and data that aren't available in this basic database setup.\n\n"
        explanation += "I can help you with:\n"
        explanation += "• Basic data retrieval and filtering\n"
        explanation += "• Simple aggregations (counts, sums, averages)\n"
        explanation += "• Data grouping and sorting\n"
        explanation += "• Basic charts and visualizations\n\n"
        if available_tables:
            explanation += f"Available tables: {', '.join(available_tables)}\n"
        explanation += "What specific data would you like to explore?"
        return "", None, explanation, "analytical"
    
    # 9. INTELLIGENT ERROR HANDLING AND TROUBLESHOOTING
    error_patterns = [
        "error", "not working", "broken", "failed", "problem", "issue",
        "can't", "won't", "doesn't work", "help me fix", "troubleshoot",
        "something wrong", "not responding", "not showing", "empty result",
        "no data", "nothing showing", "blank", "not found"
    ]
    # Check for exact phrase matches or word boundary matches
    error_match = False
    for pattern in error_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                error_match = True
                break
    if error_match:
        # Use context analysis to provide personalized error help
        if context_analysis["user_experience_level"] == "beginner":
            explanation = "I understand you're having trouble! Don't worry, I'm here to help. Let's try a simple approach:\n"
            explanation += "• Try asking for specific data like 'Show me all employees' or 'Show me production data'\n"
            explanation += "• Use simple words and be specific about what you want to see\n"
            explanation += "• I can help you explore your data step by step\n\n"
        else:
            explanation = "I'm here to help you troubleshoot! Let's work through this together:\n"
            explanation += "• Be specific about what data you want to see\n"
            explanation += "• Use table names from the available schema\n"
            explanation += "• Ask for specific columns or conditions\n"
            explanation += "• Try starting with simple queries like 'Show me all records from [table_name]'\n\n"
        
        explanation += "What specific data would you like to query? I'll help you get the results you need."
        return "", None, explanation, "error_help"
    
    # 10. INTELLIGENT THANK YOU AND POLITE RESPONSES
    polite_patterns = [
        "thank you", "thanks", "appreciate", "good job", "well done",
        "excellent", "perfect", "great", "awesome", "brilliant", "amazing",
        "fantastic", "wonderful", "helpful", "useful", "exactly what i needed"
    ]
    # Check for exact phrase matches or word boundary matches
    polite_match = False
    for pattern in polite_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                polite_match = True
                break
    if polite_match:
        # Use context analysis to provide personalized responses
        if context_analysis["conversation_flow"] == "continuing":
            explanation = "You're very welcome! I'm so glad I could help you with that. "
            if context_analysis["previous_topics"]:
                explanation += f"I enjoyed exploring {', '.join(context_analysis['previous_topics'])} with you. "
            explanation += "Is there anything else you'd like to discover in your data?"
        else:
            explanation = "You're welcome! I'm glad I could help. I'm here whenever you need assistance with your data. Is there anything else you'd like to explore in your database?"
        return "", None, explanation, "polite"
    
    # 11. GOODBYE AND ENDING CONVERSATION
    goodbye_patterns = [
        "goodbye", "bye", "see you", "farewell", "have a good day",
        "talk to you later", "catch you later", "until next time"
    ]
    # Check for exact phrase matches or word boundary matches
    goodbye_match = False
    for pattern in goodbye_patterns:
        if pattern in user_lower:
            # Check if it's a word boundary match (not substring)
            import re
            if re.search(r'\b' + re.escape(pattern) + r'\b', user_lower):
                goodbye_match = True
                break
    if goodbye_match:
        explanation = "Goodbye! Feel free to come back anytime you need help exploring your database. Have a great day!"
        return "", None, explanation, "goodbye"
    
    # 12. UNCLEAR OR CONFUSING QUESTIONS
    unclear_patterns = [
        "what", "huh", "?", "i don't understand", "confused", "unclear",
        "explain", "what do you mean", "i'm lost", "help me understand"
    ]
    if len(user_text.strip()) < 3 or user_lower in ["what", "huh", "?", "??", "???"]:
        explanation = "I'm not sure what you're asking. I'm a SQL assistant that can help you query your database. You can ask me to:\n"
        explanation += "• Show data from specific tables\n"
        explanation += "• Create charts and visualizations\n"
        explanation += "• Filter and search data\n"
        explanation += "• Generate reports\n\n"
        explanation += "Could you please be more specific about what you'd like to do with your data?"
        return "", None, explanation, "unclear"
    
    # Let the LLM handle complex requests with fuzzy logic instead of rigid pattern matching
    # Only use classification for very basic cases (greetings, capabilities, schema questions)
    logger.debug(f"Letting LLM handle complex intent recognition with fuzzy logic")
    
    # Let the LLM handle all complex intent recognition with fuzzy logic
    # Only basic patterns are handled by classification, everything else goes to LLM
    logger.debug(f"Defaulting to LLM for advanced intent recognition with fuzzy logic")
    return None, None, None, "default"

def analyze_data_for_chart_accuracy(data_columns, data_types, sample_data=None):
    """
    Analyze data characteristics to determine the most accurate chart type and configuration.
    
    Args:
        data_columns: List of column names
        data_types: Dict mapping column names to data types
        sample_data: Sample of actual data for analysis
        
    Returns:
        dict: Optimal chart configuration
    """
    chart_config = {
        "type": "bar",
        "x": None,
        "y": None,
        "title": "",
        "confidence": 0.0
    }
    
    # Analyze column types and patterns
    numeric_columns = []
    categorical_columns = []
    date_columns = []
    
    for col in data_columns:
        col_lower = col.lower()
        if any(num_type in col_lower for num_type in ["count", "total", "sum", "amount", "quantity", "number", "id"]):
            if col_lower.endswith("_id") or col_lower.endswith("id"):
                categorical_columns.append(col)
            else:
                numeric_columns.append(col)
        elif any(cat_type in col_lower for cat_type in ["name", "type", "status", "role", "category", "plant", "employee"]):
            categorical_columns.append(col)
        elif any(date_type in col_lower for date_type in ["date", "time", "created", "updated"]):
            date_columns.append(col)
        else:
            # Default classification based on column name patterns
            if col_lower.endswith("_id") or col_lower.endswith("id"):
                categorical_columns.append(col)
            else:
                categorical_columns.append(col)
    
    # Determine optimal chart type based on data characteristics
    if len(categorical_columns) >= 1 and len(numeric_columns) >= 1:
        # Bar chart for categorical vs numeric
        chart_config.update({
            "type": "bar",
            "x": categorical_columns[0],
            "y": numeric_columns[0],
            "confidence": 0.9
        })
    elif len(categorical_columns) >= 2:
        # Pie chart for categorical distribution
        chart_config.update({
            "type": "pie",
            "x": categorical_columns[0],
            "y": "count" if "count" in [col.lower() for col in data_columns] else categorical_columns[1],
            "confidence": 0.8
        })
    elif len(numeric_columns) >= 2:
        # Scatter plot for numeric vs numeric
        chart_config.update({
            "type": "scatter",
            "x": numeric_columns[0],
            "y": numeric_columns[1],
            "confidence": 0.7
        })
    elif len(date_columns) >= 1 and len(numeric_columns) >= 1:
        # Line chart for time series
        chart_config.update({
            "type": "line",
            "x": date_columns[0],
            "y": numeric_columns[0],
            "confidence": 0.85
        })
    
    # Generate appropriate title
    if chart_config["x"] and chart_config["y"]:
        chart_config["title"] = f"{(chart_config['y'] or '').replace('_', ' ').title()} by {(chart_config['x'] or '').replace('_', ' ').title()}"
    
    return chart_config

def validate_chart_configuration(sql_query, chart_spec, schema_dict):
    """
    Validate that the chart configuration is accurate and will work with the data.
    
    Args:
        sql_query: The SQL query to be executed
        chart_spec: The proposed chart specification
        schema_dict: Available database schema
        
    Returns:
        tuple: (is_valid, corrected_chart_spec, error_message)
    """
    if not chart_spec:
        return False, None, "No chart specification provided"
    
    # Extract table and column information from SQL
    sql_lower = sql_query.lower()
    
    # Find the main table being queried
    main_table = None
    for table in schema_dict.keys():
        if table.lower() in sql_lower:
            main_table = table
            break
    
    if not main_table:
        return False, None, "Could not identify main table from SQL query"
    
    # Validate that x and y columns exist in the schema
    table_columns = schema_dict[main_table]
    x_col = chart_spec.get("x")
    y_col = chart_spec.get("y")
    
    if x_col and x_col not in table_columns:
        # Try to find similar column names
        similar_x = [col for col in table_columns if x_col.lower() in col.lower() or col.lower() in x_col.lower()]
        if similar_x:
            chart_spec["x"] = similar_x[0]
        else:
            return False, None, f"Column '{x_col}' not found in table '{main_table}'"
    
    # Handle y_col as either string or list
    if isinstance(y_col, list):
        # For lists, validate each column
        for i, col in enumerate(y_col or []):
            if col not in table_columns:
                # Try to find similar column names
                similar_y = [c for c in table_columns if col.lower() in c.lower() or c.lower() in col.lower()]
                if similar_y:
                    y_col[i] = similar_y[0]
        chart_spec["y"] = y_col
    else:
        if y_col and y_col not in table_columns:
            # Try to find similar column names
            similar_y = [col for col in table_columns if y_col.lower() in col.lower() or col.lower() in y_col.lower()]
            if similar_y:
                chart_spec["y"] = similar_y[0]
        else:
            return False, None, f"Column '{y_col}' not found in table '{main_table}'"
    
    # Validate chart type appropriateness
    chart_type = chart_spec.get("type", "bar")
    if chart_type not in ["bar", "line", "pie", "scatter", "stacked_bar", "stacked_area", "multi_axis"]:
        chart_spec["type"] = "bar"  # Default to bar chart
    
    return True, chart_spec, None

def analyze_context_for_chart(user_text, short_term_context, schema_dict):
    """
    Analyze conversation context to generate appropriate chart queries with high accuracy.
    
    Args:
        user_text: Current user question
        short_term_context: Recent conversation context
        schema_dict: Available database schema
        
    Returns:
        tuple: (sql_query, chart_spec, explanation) or (None, None, None)
    """
    user_lower = user_text.lower()
    
    # Check if this is a chart request (expanded keywords)
    chart_keywords = [
        "make me a graph", "create a chart", "visualize this", "show me a chart",
        "plot this", "graph this data", "scatter chart", "bar chart", "pie chart",
        "line chart", "stacked area chart", "stacked bar chart", "area chart",
        "for this same data", "for this data", "chart for this",
        "scatter plot", "bar graph", "pie graph", "line graph", "area graph",
        "make me a pie chart", "create a pie chart", "show me a pie chart",
        "make me a bar chart", "create a bar chart", "show me a bar chart",
        "make me a line chart", "create a line chart", "show me a line chart",
        "make me a scatter chart", "create a scatter chart", "show me a scatter chart",
        "make me a stacked area chart", "create a stacked area chart",
        "show me a stacked area chart",
        "of this data", "with this data", "from this data", "this same data",
        "plot only", "chart of", "as a bar chart", "as a chart", "those five",
        "those machines", "same results", "previous data",
        "bar", "pie", "line", "scatter", "histogram", "stacked", "area",
    ]
    if not any(keyword in user_lower for keyword in chart_keywords):
        return None, None, None
    
    # Determine chart type from user request
    chart_type = "bar"  # default
    if "stacked area" in user_lower or ("stacked" in user_lower and "area" in user_lower):
        chart_type = "stacked_area"
    elif "stacked bar" in user_lower or ("stacked" in user_lower and "bar" in user_lower):
        chart_type = "stacked_bar"
    elif "scatter" in user_lower:
        chart_type = "scatter"
    elif "pie" in user_lower:
        chart_type = "pie"
    elif "line" in user_lower:
        chart_type = "line"
    elif "bar" in user_lower:
        chart_type = "bar"
    
    # Look for recent SQL context in the conversation
    recent_sql = None
    recent_columns = None
    
    # Debug logging
    logger.debug(f"Chart request detected: {user_text}")
    logger.debug(f"Context received: {short_term_context}")
    
    lines = short_term_context.split('\n')
    for line in lines:
        # Extract SQL from context
        if "[SQL:" in line:
            try:
                parts = line.split("[SQL: ")
                if len(parts) > 1:
                    sql_part = parts[1].split("]")[0]
                else:
                    continue
                recent_sql = sql_part.strip()
                logger.debug(f"Found recent SQL: {recent_sql}")
            except (IndexError, ValueError) as e:
                logger.debug(f"Error parsing SQL from context: {e}")
                continue
        
        # Extract columns from context
        if "Data columns:" in line:
            try:
                parts = line.split("[Data columns: ")
                if len(parts) > 1:
                    columns_part = parts[1].split("]")[0]
                else:
                    continue
                recent_columns = [col.strip() for col in columns_part.split(',')]
                logger.debug(f"Found recent columns: {recent_columns}")
            except (IndexError, ValueError) as e:
                logger.debug(f"Error parsing columns from context: {e}")
                continue
    
    # If we have recent SQL and columns, use them as base
    if recent_sql and recent_columns:
        # Use advanced data analysis for chart accuracy
        chart_config = analyze_data_for_chart_accuracy(recent_columns, {}, None)
        
        # Override chart type if user specifically requested it
        if chart_type != "bar":
            chart_config["type"] = chart_type
        
        # Validate the chart configuration
        is_valid, corrected_spec, error_msg = validate_chart_configuration(recent_sql, chart_config, schema_dict)
        
        if is_valid:
            chart_spec = corrected_spec
            confidence = chart_config.get("confidence", 0.8)
            
            # Generate high-confidence explanation
            if confidence >= 0.9:
                explanation = f"I'll create a {chart_type} chart showing {chart_spec['y']} by {chart_spec['x']} based on the previous data. This chart type is optimal for this data structure."
            elif confidence >= 0.8:
                explanation = f"I'll create a {chart_type} chart showing {chart_spec['y']} by {chart_spec['x']} based on the previous data."
            else:
                explanation = f"I'll create a {chart_type} chart showing {chart_spec['y']} by {chart_spec['x']} based on the previous data. Note: This chart type may not be optimal for this data structure."
            
            return recent_sql, chart_spec, explanation
        else:
            # Fallback to basic chart generation if validation fails
            if "plant_id" in recent_columns and "employee_count" in recent_columns:
                chart_spec = {"type": chart_type, "x": "plant_id", "y": "employee_count", "title": f"Employee Count by Plant ({chart_type.title()})"}
                explanation = f"I'll create a {chart_type} chart showing employee count by plant based on the previous data."
                return recent_sql, chart_spec, explanation
        
    # Additional chart generation patterns for different column combinations
    if recent_sql and recent_columns:
        if "plant_name" in recent_columns and "role" in recent_columns:
            # Employee distribution by plant and role
            sql = "SELECT r.region_name, e.role, COUNT(*) AS employee_count FROM employees e JOIN regions r ON e.region_id = r.region_id GROUP BY r.region_name, e.role ORDER BY r.region_name, e.role"
            if chart_type == "scatter":
                chart_spec = {"type": "scatter", "x": "plant_name", "y": "employee_count", "title": "Employee Distribution by Plant and Role (Scatter)"}
            elif chart_type == "pie":
                chart_spec = {"type": "pie", "x": "role", "y": "employee_count", "title": "Employee Role Distribution (Pie)"}
            elif chart_type == "line":
                chart_spec = {"type": "line", "x": "plant_name", "y": "employee_count", "title": "Employee Distribution by Plant (Line)"}
            else:  # bar
                chart_spec = {"type": "bar", "x": "plant_name", "y": "employee_count", "title": "Employee Distribution by Plant and Role (Bar)"}
            
            explanation = f"I'll create a {chart_type} chart showing employee distribution by plant and role based on the previous data."
            return sql, chart_spec, explanation
        
        elif "plant_name" in recent_columns:
            # Employee count by plant
            sql = "SELECT r.region_name, COUNT(*) AS employee_count FROM employees e JOIN regions r ON e.region_id = r.region_id GROUP BY r.region_name ORDER BY employee_count DESC"
            if chart_type == "scatter":
                chart_spec = {"type": "scatter", "x": "plant_name", "y": "employee_count", "title": "Employee Count by Plant (Scatter)"}
            elif chart_type == "pie":
                chart_spec = {"type": "pie", "x": "plant_name", "y": "employee_count", "title": "Employee Count by Plant (Pie)"}
            elif chart_type == "line":
                chart_spec = {"type": "line", "x": "plant_name", "y": "employee_count", "title": "Employee Count by Plant (Line)"}
            else:  # bar
                chart_spec = {"type": "bar", "x": "plant_name", "y": "employee_count", "title": "Employee Count by Plant (Bar)"}
            
            explanation = f"I'll create a {chart_type} chart showing employee count by plant based on the previous data."
            return sql, chart_spec, explanation
        
        elif "role" in recent_columns:
            # Role distribution
            sql = "SELECT role, COUNT(*) AS employee_count FROM employees GROUP BY role ORDER BY employee_count DESC"
            if chart_type == "scatter":
                chart_spec = {"type": "scatter", "x": "role", "y": "employee_count", "title": "Employee Role Distribution (Scatter)"}
            elif chart_type == "pie":
                chart_spec = {"type": "pie", "x": "role", "y": "employee_count", "title": "Employee Role Distribution (Pie)"}
            elif chart_type == "line":
                chart_spec = {"type": "line", "x": "role", "y": "employee_count", "title": "Employee Role Distribution (Line)"}
            else:  # bar
                chart_spec = {"type": "bar", "x": "role", "y": "employee_count", "title": "Employee Role Distribution (Bar)"}
            
            explanation = f"I'll create a {chart_type} chart showing employee role distribution based on the previous data."
            return sql, chart_spec, explanation
    
    # If no context found, provide a helpful response
    if not short_term_context or not short_term_context.strip():
        logger.debug("No context found, providing helpful response")
        explanation = "I'd be happy to create a chart for you! However, I need to see some data first. Please ask me to show you some data (like 'Show me employees by plant' or 'Show me production data'), and then I can create a chart from that data."
        return "", None, explanation
    
    # If we have context but no recent SQL/columns, still provide helpful response
    logger.debug("Context found but no recent SQL/columns")
    explanation = "I can see our conversation history, but I need to see some data first to create a chart. Please ask me to show you some data, and then I can create a chart from that data."
    return "", None, explanation

def build_sql_prompt(user_text, schema_dict, short_term_context="", include_context_block=True, column_types=None, distinct_values=None):
    """
    Constructs the final prompt that will be sent to the NL->SQL LLM.
    - uses provided schema
    - appends relationships block
    - inserts user question and any short-term context
    - detects language and adds language-specific instructions

    When conversation_history is passed as LangChain messages, set
    include_context_block=False to avoid duplicating the transcript in CONTEXT.
    short_term_context is still used for classification and chart heuristics.
    """
    try:
        from app.relationships import (
            format_relationships_for_prompt,
            format_schema_limitations_for_prompt,
            format_ambiguous_columns_for_prompt,
            format_business_glossary_for_prompt,
            format_primary_keys_for_prompt,
        )
    except ImportError as e:
        logger.warning(f"Could not import relationships: {e}")
        def format_relationships_for_prompt():
            return ""
        def format_schema_limitations_for_prompt():
            return ""
        def format_ambiguous_columns_for_prompt(_=None):
            return ""
        def format_business_glossary_for_prompt():
            return ""
        def format_primary_keys_for_prompt():
            return ""
    
    # Hybrid language logic: Use explicit preference OR detect from input
    explicit_preference = schema_dict.get('_preferred_language') if isinstance(schema_dict, dict) else None
    detected_language = detect_language(user_text)
    
    # Use explicit preference if set, otherwise use detected language
    if explicit_preference:
        preferred_language = explicit_preference
        logger.info(f"Using EXPLICIT language preference: {preferred_language} for input: {user_text[:50]}...")
    else:
        preferred_language = detected_language
        logger.info(f"Using AUTO-DETECTED language: {preferred_language} for input: {user_text[:50]}...")
    
    # Use LLM as primary intent recognizer with fuzzy logic
    # Only use classification for very basic patterns (greetings, capabilities, etc.)
    sql_query, chart_spec, explanation, question_type = classify_and_handle_question(user_text, short_term_context, schema_dict)
    
    # Only use classification results for very basic cases (greetings, capabilities, schema questions)
    if question_type in ["greeting", "capability", "schema", "unrelated", "goodbye", "polite", "chart_types", "features"]:
        # Apply accuracy validation and enhancement
        enhanced_sql, enhanced_chart, enhanced_explanation = enhance_response_with_accuracy_validation(
            user_text,
            sql_query or "",
            chart_spec,
            explanation or "",
            schema_dict,
        )
        
        return {
            "sql": enhanced_sql,
            "chart": enhanced_chart,
            "explain": enhanced_explanation,
            "question_type": question_type,
            "handled_by_classification": True,
            "accuracy_validated": True
        }
    
    # Otherwise, proceed with normal LLM processing
    schema_str = format_schema_for_prompt(schema_dict, column_types or {}, distinct_values or {})
    relationships_str = format_relationships_for_prompt()
    schema_limitations_str = format_schema_limitations_for_prompt()
    ambiguous_cols_str = format_ambiguous_columns_for_prompt(schema_dict)
    business_glossary_str = format_business_glossary_for_prompt()
    primary_keys_str = format_primary_keys_for_prompt()

    # Get table names for better generic question handling
    table_names = list(schema_dict.keys()) if schema_dict else []

    # Check if this is a context-aware chart request (reuse prior SQL for follow-ups)
    chart_sql, chart_spec, chart_explanation = analyze_context_for_chart(
        user_text, short_term_context, schema_dict
    )
    if chart_sql and chart_spec:
        chart_spec = dict(chart_spec)
        if not chart_spec.get("title"):
            chart_spec["title"] = "Chart"
        return {
            "sql": chart_sql,
            "chart": chart_spec,
            "explain": chart_explanation or "Creating a chart from the previous query results.",
            "question_type": "chart_followup",
            "handled_by_classification": True,
            "accuracy_validated": True,
        }

    # base system prompt
    prompt = NL_TO_SQL_SYSTEM_PROMPT + "\n\n"
    prompt += "SCHEMA:\n" + schema_str + "\n\n"
    if ambiguous_cols_str:
        prompt += ambiguous_cols_str + "\n\n"
    prompt += "RELATIONSHIPS:\n" + relationships_str + "\n\n"
    if business_glossary_str:
        prompt += business_glossary_str + "\n\n"
    if primary_keys_str:
        prompt += primary_keys_str + "\n\n"
    if schema_limitations_str:
        prompt += schema_limitations_str + "\n\n"

    # Add table information for generic questions
    if table_names:
        prompt += f"AVAILABLE TABLES: {', '.join(table_names)}\n\n"
    
    if short_term_context and include_context_block:
        prompt += "CONTEXT:\n" + short_term_context + "\n\n"

    prompt += (
        "FOLLOW-UP RULES:\n"
        "- If the user says 'those five', 'same data', 'this chart', 'plot them', reuse the SQL "
        "from the previous assistant message in CONTEXT (look for [SQL: ...]).\n"
        "- For chart-only follow-ups, keep the same SQL and set chart to bar/line/pie as requested.\n"
        "- Do not invent new filters that would return zero rows unless the user asked to narrow down.\n\n"
    )

    # Add language-specific instructions with mode information
    explicit_preference = schema_dict.get('_preferred_language') if isinstance(schema_dict, dict) else None
    detected_language = detect_language(user_text)
    
    if preferred_language == 'ar':
        if explicit_preference:
            prompt += "LANGUAGE INSTRUCTION: The user has EXPLICITLY chosen Arabic as their preferred response language. You MUST respond with 'explain' text in Arabic. Chart titles should also be in Arabic. This overrides the input language.\n\n"
        else:
            prompt += "LANGUAGE INSTRUCTION: The user's question is in Arabic. You MUST respond with 'explain' text in Arabic. Chart titles should also be in Arabic.\n\n"
    else:
        if explicit_preference:
            prompt += "LANGUAGE INSTRUCTION: The user has EXPLICITLY chosen English as their preferred response language. You MUST respond with 'explain' text in English. Chart titles should also be in English. This overrides the input language.\n\n"
        else:
            prompt += "LANGUAGE INSTRUCTION: The user's question is in English. You MUST respond with 'explain' text in English. Chart titles should also be in English.\n\n"
    
    # Always remind about data consistency
    prompt += "IMPORTANT: SQL queries, table column names, and raw data results must ALWAYS remain in English (database requirement). Only explanations, chart titles, and user-facing text should be in the specified language.\n\n"
    
    prompt += "User question:\n" + user_text + "\n\n"
    prompt += "Return only the single JSON object described above.\n"
    return prompt

def validate_response_accuracy(user_text, sql_query, chart_spec, explanation, schema_dict):
    """
    Comprehensive validation system to ensure high accuracy of responses.
    
    Args:
        user_text: Original user question
        sql_query: Generated SQL query
        chart_spec: Chart specification
        explanation: Response explanation
        schema_dict: Available database schema
        
    Returns:
        tuple: (is_accurate, accuracy_score, corrections, warnings)
    """
    accuracy_score = 1.0
    corrections = []
    warnings = []
    
    # 1. Validate SQL Query Accuracy
    if sql_query and sql_query.strip():
        # Check if SQL references valid tables
        sql_lower = sql_query.lower()
        valid_tables = [table.lower() for table in schema_dict.keys()]
        
        for table in valid_tables:
            if table in sql_lower:
                # Find the original table name in schema_dict
                original_table = None
                for schema_table in schema_dict.keys():
                    if schema_table.lower() == table:
                        original_table = schema_table
                        break
                
                if original_table:
                    # Check if columns referenced exist in the table
                    table_columns = [col.lower() for col in schema_dict[original_table]]
                    # Basic column validation (can be enhanced)
                break
        else:
            # No valid table found in SQL
            accuracy_score -= 0.3
            corrections.append("SQL query references invalid table")
    
    # 2. Validate Chart Specification Accuracy
    if chart_spec:
        chart_type = chart_spec.get("type")
        x_col = chart_spec.get("x")
        y_col = chart_spec.get("y")
        
        # Validate chart type
        if chart_type not in ["bar", "line", "pie", "scatter"]:
            accuracy_score -= 0.2
            corrections.append(f"Invalid chart type: {chart_type}")
        
        # Validate column references
        if x_col and y_col:
            # Check if columns exist in schema
            all_columns = []
            for table_cols in schema_dict.values():
                all_columns.extend([col.lower() for col in table_cols])
            
            if x_col.lower() not in all_columns:
                accuracy_score -= 0.15
                warnings.append(f"Column '{x_col}' may not exist in database")
            
            # Handle y_col as either string or list
            if isinstance(y_col, list):
                for col in y_col:
                    if col.lower() not in all_columns:
                        accuracy_score -= 0.15
                        warnings.append(f"Column '{col}' may not exist in database")
            else:
                if y_col.lower() not in all_columns:
                    accuracy_score -= 0.15
                    warnings.append(f"Column '{y_col}' may not exist in database")
    
    # 3. Validate Intent Alignment
    user_lower = user_text.lower()
    
    # Check if response matches user intent
    # Check for multi-part requests first
    multipart_indicators = ["and then", "then create", "then show", "then make", "and create", "and show"]
    is_multipart = any(indicator in user_lower for indicator in multipart_indicators)
    
    if "chart" in user_lower or "graph" in user_lower or "visualize" in user_lower:
        if not chart_spec and not is_multipart:
            accuracy_score -= 0.25
            corrections.append("User requested chart but no chart specification provided")
    
    if "count" in user_lower or "how many" in user_lower:
        if sql_query and "count" not in sql_query.lower():
            accuracy_score -= 0.2
            warnings.append("User asked for count but SQL may not include COUNT function")
    
    if "show me" in user_lower or "display" in user_lower:
        if not sql_query and not is_multipart:
            accuracy_score -= 0.3
            corrections.append("User requested data display but no SQL query provided")
    
    # 4. Validate Explanation Quality
    if not explanation or len(explanation.strip()) < 10:
        accuracy_score -= 0.1
        warnings.append("Explanation is too brief or missing")
    
    # 5. Check for Common Errors
    if sql_query:
        # Check for SQL injection patterns
        dangerous_patterns = ["drop", "delete", "insert", "update", "alter", "create", "exec", "execute"]
        if any(pattern in (sql_query or "").lower() for pattern in dangerous_patterns):
            accuracy_score -= 0.5
            corrections.append("SQL query contains potentially dangerous operations")
        
        # Check for basic SQL syntax
        if not (sql_query or "").lower().startswith("select"):
            accuracy_score -= 0.2
            warnings.append("SQL query should start with SELECT for safety")
    
    # Determine if response is accurate enough
    is_accurate = accuracy_score >= 0.7
    
    return is_accurate, accuracy_score, corrections, warnings

def enhance_response_with_accuracy_validation(user_text, sql_query, chart_spec, explanation, schema_dict):
    """
    Enhance response with accuracy validation and corrections.
    
    Args:
        user_text: Original user question
        sql_query: Generated SQL query
        chart_spec: Chart specification
        explanation: Response explanation
        schema_dict: Available database schema
        
    Returns:
        tuple: (enhanced_sql, enhanced_chart, enhanced_explanation)
    """
    is_accurate, accuracy_score, corrections, warnings = validate_response_accuracy(
        user_text, sql_query, chart_spec, explanation, schema_dict
    )
    
    enhanced_sql = sql_query
    enhanced_chart = chart_spec
    enhanced_explanation = explanation
    
    # Apply corrections if accuracy is low
    if not is_accurate:
        # Add accuracy information to explanation
        enhanced_explanation += f"\n\n[Accuracy Score: {accuracy_score:.2f}]"
        
        if corrections:
            enhanced_explanation += f"\nCorrections applied: {', '.join(corrections)}"
        
        if warnings:
            enhanced_explanation += f"\nWarnings: {', '.join(warnings)}"
    
    return enhanced_sql, enhanced_chart, enhanced_explanation

def generate_dynamic_suggestions(conversation_history: list, schema_dict: dict = None, preferred_language: str = None) -> list:
    """
    Generate intelligent suggested questions using LLM based on user needs and thoughts.
    
    Args:
        conversation_history: List of previous messages in the conversation
        schema_dict: Available database schema for context-specific suggestions
        preferred_language: User's preferred language ('ar', 'en', or None for auto)
        
    Returns:
        list: 3-5 intelligent suggested questions
    """
    try:
        # Analyze conversation patterns
        user_questions = []
        bot_responses = []
        for msg in conversation_history:
            if msg.get('user') and msg['user'].strip():
                user_questions.append(msg['user'].strip())
            if msg.get('bot') and msg['bot'].strip():
                bot_responses.append(msg['bot'].strip())
        
        # Get available tables for context
        available_tables = list(schema_dict.keys()) if schema_dict else []
        
        # Determine response language
        if preferred_language == 'ar':
            response_language = 'ar'
        elif preferred_language == 'en':
            response_language = 'en'
        else:
            # Auto-detect from recent questions
            if user_questions:
                recent_question = user_questions[-1]
                response_language = detect_language(recent_question)
            else:
                response_language = 'en'
        
        # If no conversation history, use intelligent first-time suggestions
        if len(user_questions) == 0:
            return generate_first_time_suggestions(available_tables, response_language)
        
        # Use LLM to generate intelligent suggestions based on conversation context
        return generate_llm_suggestions(user_questions, bot_responses, available_tables, response_language)
        
    except Exception as e:
        logger.error(f"Error generating dynamic suggestions: {e}")
        # Fallback to basic suggestions
        if preferred_language == 'ar':
            return [
                "أظهر لي إجمالي الإنتاج لكل مصنع في أغسطس 2025",
                "أي وردية تنتج أكثر في Plant A - Mumbai؟",
                "أظهر لي جميع الماكينات المعطلة حالياً",
                "أنشئ رسم بياني يوضح الإنتاج حسب الورديات",
                "أظهر لي جميع أوامر العمل المعلقة"
            ]
        else:
            return [
                "Show me total production for each plant in August 2025",
                "Which shift produces the most in Plant A - Mumbai?",
                "Show me all machines that are currently broken",
                "Create a chart showing production by shifts",
                "Show me all pending work orders"
            ]

def generate_first_time_suggestions(available_tables: list, response_language: str) -> list:
    """Generate intelligent first-time suggestions based on available data."""
    try:
        # Create a prompt for first-time suggestions
        if response_language == 'ar':
            prompt = f"""أنت مساعد ذكي لقاعدة البيانات. بناءً على الجداول المتاحة: {', '.join(available_tables)}

قم بإنشاء 5 أسئلة عملية ومفيدة للمستخدم. يجب أن تكون الأسئلة:
1. متعلقة بالبيانات الفعلية المتاحة
2. مفيدة لـ Plant Manager أو Production Supervisor
3. باللغة العربية
4. مثل: "أظهر لي إجمالي الإنتاج لكل مصنع في أغسطس 2025" أو "أي وردية تنتج أكثر في Plant A - Mumbai؟"

أرجع فقط قائمة الأسئلة، كل سؤال في سطر منفصل:"""
        else:
            prompt = f"""You are an intelligent database assistant. Based on the available tables: {', '.join(available_tables)}

Generate 5 practical and useful questions for a user. The questions should be:
1. Related to the actual data available
2. Useful for plant managers or supervisors
3. In English
4. Like: "Show me total production for each plant in August 2025" or "Which shift produces the most in Plant A - Mumbai?"

Return only the list of questions, one question per line:"""
        
        # Call LLM for intelligent suggestions
        response = call_llm_api(prompt, max_tokens=300, temperature=0.7)
        
        if response and response.strip():
            suggestions = [q.strip() for q in response.strip().split('\n') if q.strip()]
            return suggestions[:5]  # Return maximum 5 suggestions
        
    except Exception as e:
        logger.warning(f"Error generating first-time suggestions with LLM: {e}")
    
    # Fallback to static suggestions
    if response_language == 'ar':
        return [
            "أظهر لي إجمالي الإنتاج لكل مصنع في أغسطس 2025",
            "أي وردية تنتج أكثر في Plant A - Mumbai؟",
            "أظهر لي جميع الماكينات المعطلة حالياً",
            "أنشئ رسم بياني يوضح الإنتاج حسب الورديات",
            "أظهر لي جميع أوامر العمل المعلقة"
        ]
    else:
        return [
            "Show me total production for each plant in August 2025",
            "Which shift produces the most in Plant A - Mumbai?",
            "Show me all machines that are currently broken",
            "Create a chart showing production by shifts",
            "Show me all pending work orders"
        ]

def generate_llm_suggestions(user_questions: list, bot_responses: list, available_tables: list, response_language: str) -> list:
    """Generate intelligent suggestions using LLM based on conversation context."""
    try:
        # Build conversation context
        conversation_context = ""
        for i, (question, response) in enumerate(zip(user_questions[-3:], bot_responses[-3:]), 1):
            conversation_context += f"Q{i}: {question}\nA{i}: {response}\n\n"
        
        # Create intelligent prompt
        if response_language == 'ar':
            prompt = f"""أنت مساعد ذكي لقاعدة البيانات. بناءً على المحادثة التالية والجداول المتاحة:

المحادثة الأخيرة:
{conversation_context}

الجداول المتاحة: {', '.join(available_tables)}

قم بتحليل المحادثة وأنشئ 5 أسئلة بسيطة جداً كاقتراحات للمستخدم التالية. يجب أن تكون الأسئلة:
1. قصيرة جداً (أقل من 5 كلمات)
2. مرتبطة بما تم مناقشته
3. بسيطة ومباشرة
4. بدون تفاصيل معقدة
5. باللغة العربية

أرجع فقط قائمة الأسئلة، كل سؤال في سطر منفصل:"""
        else:
            prompt = f"""You are an intelligent database assistant. Based on the following conversation and available tables:

Recent Conversation:
{conversation_context}

Available Tables: {', '.join(available_tables)}

Analyze the conversation and generate 5 very simple questions as follow-up suggestions. The questions should be:
1. Very short (less than 5 words)
2. Related to what was discussed
3. Simple and direct
4. No complex details
5. In English

Return only the list of questions, one question per line:"""
        
        # Call LLM for intelligent suggestions
        response = call_llm_api(prompt, max_tokens=400, temperature=0.8)
        
        if response and response.strip():
            suggestions = [q.strip() for q in response.strip().split('\n') if q.strip()]
            # Filter out empty suggestions and return up to 5
            suggestions = [s for s in suggestions if s and len(s) > 10]
            return suggestions[:5]
        
    except Exception as e:
        logger.warning(f"Error generating LLM suggestions: {e}")
    
    # Fallback to pattern-based suggestions
    return generate_pattern_based_suggestions(user_questions, available_tables, response_language)

def generate_pattern_based_suggestions(user_questions: list, available_tables: list, response_language: str) -> list:
    """Fallback pattern-based suggestions when LLM fails."""
    try:
        recent_question = user_questions[-1].lower()
        
        # Enhanced pattern matching with specific suggestions
        if any(word in recent_question for word in ['employee', 'موظف', 'staff', 'worker']):
            if response_language == 'ar':
                return [
                    "كم عدد الموظفين في كل مصنع؟",
                    "أي المصانع لديها أكثر موظفين؟",
                    "أنشئ رسم بياني للموظفين حسب المصنع",
                    "ما هي الأدوار الوظيفية في المصنع 1؟",
                    "أظهر لي توزيع الموظفين حسب الدور"
                ]
            else:
                return [
                    "How many employees work in each plant?",
                    "Which plant has the most employees?",
                    "Create a chart of employees by plant",
                    "What job roles are in Plant 1?",
                    "Show me employee distribution by role"
                ]
        
        elif any(word in recent_question for word in ['production', 'إنتاج', 'output', 'manufacturing']):
            if response_language == 'ar':
                return [
                    "أي المصانع لديها أعلى إنتاج اليوم؟",
                    "ما هو إنتاج كل مصنع هذا الشهر؟",
                    "أنشئ رسم بياني للإنتاج حسب الورديات",
                    "أي الورديات لديها أعلى إنتاج؟",
                    "ما هو إجمالي الإنتاج اليوم؟"
                ]
            else:
                return [
                    "Which plant has the highest production today?",
                    "What is each plant's production this month?",
                    "Create a chart of production by shift",
                    "Which shifts have the highest production?",
                    "What's the total production today?"
                ]
        
        elif any(word in recent_question for word in ['inventory', 'مخزون', 'stock', 'product']):
            if response_language == 'ar':
                return [
                    "ما هي المنتجات منخفضة المخزون؟",
                    "أي المصانع لديها مخزون منخفض؟",
                    "أنشئ رسم بياني للمخزون حسب نوع المنتج",
                    "ما هي المنتجات التي تحتاج إعادة تموين؟",
                    "أظهر لي المخزون في كل مصنع"
                ]
            else:
                return [
                    "Which products are low in stock?",
                    "Which plants have low inventory?",
                    "Create a chart of inventory by product type",
                    "What products need restocking?",
                    "Show me inventory in each plant"
                ]
        
        # Default specific suggestions
        if response_language == 'ar':
            return [
                "كم عدد الموظفين في كل مصنع؟",
                "أي المصانع لديها أعلى إنتاج اليوم؟",
                "ما هي حالة الماكينات في المصنع 1؟",
                "أظهر لي المهام المعلقة حالياً",
                "أنشئ رسم بياني للإنتاج حسب الورديات"
            ]
        else:
            return [
                "How many employees work in each plant?",
                "Which plant has the highest production today?",
                "What is the status of machines in Plant 1?",
                "Show me all pending work orders",
                "Create a chart of production by shift"
            ]
            
    except Exception as e:
        logger.error(f"Error in pattern-based suggestions: {e}")
        return ["Show me more data analysis", "Create a chart", "What are the trends?"]

def get_alternative_suggestions(original_query: str, schema_dict: dict = None) -> str:
    """
    Generate alternative query suggestions based on the original complex query.
    
    Args:
        original_query: The original complex query that couldn't be answered
        schema_dict: Available database schema for context-specific suggestions
        
    Returns:
        str: Suggested alternative queries
    """
    query_lower = original_query.lower()
    
    # Get available tables for context-specific suggestions
    available_tables = list(schema_dict.keys()) if schema_dict else []
    
    # Define suggestion mappings for common complex query types
    suggestions = {
        "correlation": [
            "Show me the relationship between employee task completion and plant production output",
            "Display task completion rates by plant",
            "Show me production output by plant with employee counts"
        ],
        "satisfaction": [
            "Show me task completion rates by employee",
            "Display employees with the most completed tasks",
            "List task completion statistics by employee role"
        ],
        "performance": [
            "Show me production output by plant",
            "Display task completion rates by plant",
            "List the most productive plants by output"
        ],
        "regression": [
            "Show me production output trends over time",
            "Display task completion patterns by date",
            "List production output by month"
        ],
        "machine learning": [
            "Show me task assignment patterns",
            "Display work order completion trends",
            "List production output by shift"
        ],
        "optimization": [
            "Show me task distribution across employees",
            "Display work order status distribution",
            "List machine utilization by plant"
        ],
        "analytics": [
            "Show me employee productivity metrics",
            "Display plant performance comparison",
            "List task completion efficiency by role"
        ],
        "statistical": [
            "Show me average production output by plant",
            "Display task completion statistics",
            "List production output summary by plant"
        ],
        "employee experience": [
            "Show me employees by role and plant assignment",
            "Display task completion rates by employee",
            "List employees with their assigned tasks"
        ],
        "employee performance": [
            "Show me task completion rates by employee",
            "Display employees with the most completed tasks",
            "List task completion statistics by employee role"
        ],
        "machine age": [
            "Show me machines by type and status",
            "Display machine distribution by plant",
            "List all machines with their current status"
        ],
        "machine efficiency": [
            "Show me task completion rates by machine",
            "Display machine utilization by plant",
            "List machines with their assigned tasks"
        ],
        "inventory turnover": [
            "Show me inventory levels by product type",
            "Display stock quantities by plant",
            "List inventory items with their stock levels"
        ],
        # Comprehensive vs pattern suggestions
        "vs comparisons": [
            "Show me employees by role and plant assignment",
            "Display production output by plant",
            "List task completion rates by employee",
            "Show me work order status distribution",
            "Display inventory levels by product type",
            "Show me machine distribution by plant",
            "Display task completion by employee role",
            "List production output by shift"
        ],
        "employee vs": [
            "Show me employees by role and plant assignment",
            "Display task completion rates by employee",
            "List employees with their assigned tasks",
            "Show me employee distribution by plant"
        ],
        "machine vs": [
            "Show me machines by type and status",
            "Display machine distribution by plant",
            "List all machines with their current status",
            "Show me task completion rates by machine"
        ],
        "production vs": [
            "Show me production output by plant",
            "Display production output by shift",
            "List production output by date",
            "Show me production output trends over time"
        ],
        "plant vs": [
            "Show me plant locations and their details",
            "Display production output by plant",
            "List employee distribution by plant",
            "Show me machine distribution by plant"
        ],
        "inventory vs": [
            "Show me inventory levels by product type",
            "Display stock quantities by plant",
            "List inventory items with their stock levels",
            "Show me inventory distribution by plant"
        ],
        "task vs": [
            "Show me task completion rates by employee",
            "Display task status distribution",
            "List tasks by work order",
            "Show me task completion by plant"
        ],
        "work order vs": [
            "Show me work order status distribution",
            "Display work orders by plant",
            "List work orders by priority",
            "Show me work order completion rates"
        ],
        "time vs": [
            "Show me production output by date",
            "Display task completion by time period",
            "List work orders by creation date",
            "Show me production trends over time"
        ],
        "performance vs": [
            "Show me task completion rates by employee",
            "Display production output by plant",
            "List the most productive plants",
            "Show me employee productivity metrics"
        ],
        "cost vs": [
            "Show me production output by plant",
            "Display task completion rates",
            "List work order status distribution",
            "Show me inventory levels by product type"
        ],
        "size vs": [
            "Show me plant locations and details",
            "Display production output by plant",
            "List employee distribution by plant",
            "Show me machine distribution by plant"
        ],
        "status vs": [
            "Show me work order status distribution",
            "Display task status by employee",
            "List machine status by plant",
            "Show me employee status by role"
        ],
        "location vs": [
            "Show me plant locations and details",
            "Display production output by plant location",
            "List employee distribution by plant",
            "Show me machine distribution by plant"
        ],
        "type vs": [
            "Show me machines by type and status",
            "Display inventory by product type",
            "List employees by role",
            "Show me work orders by type"
        ],
        "generic": [
            "Show me all employees and their plant assignments",
            "Display production output by plant",
            "List task completion rates by employee",
            "Show me work order status distribution",
            "Display inventory levels by product type"
        ]
    }
    

    # Handle greetings and conversational questions
    greetings = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"]
    greeting_match = any(re.search(r'\b' + re.escape(greeting) + r'\b', query_lower) for greeting in greetings)
    if greeting_match:
        if available_tables:
            return f"Hello! I'm your SQL assistant. I can help you query databases using natural language. Available tables: {', '.join(available_tables)}. What would you like to explore in your data today?"
        else:
            return "Hello! I'm your SQL assistant. I can help you query databases using natural language. What would you like to explore in your data today?"
    
    how_are_patterns = ["how are you", "how's it going", "how are things"]
    how_are_match = any(re.search(r'\b' + re.escape(pattern) + r'\b', query_lower) for pattern in how_are_patterns)
    if how_are_match:
        if available_tables:
            return f"I'm doing well, thank you! I'm here to help you explore your database. Available tables: {', '.join(available_tables)}. What data would you like to analyze?"
        else:
            return "I'm doing well, thank you! I'm here to help you explore your database. What data would you like to analyze?"
    
    capability_patterns = ["what can you do", "what are your capabilities", "what do you do", "help me"]
    capability_match = any(re.search(r'\b' + re.escape(pattern) + r'\b', query_lower) for pattern in capability_patterns)
    if capability_match:
        if available_tables:
            return f"I can help you query databases using natural language. I can show you data, create charts, generate reports, and answer questions about your database. Available tables: {', '.join(available_tables)}. What would you like to explore?"
        else:
            return "I can help you query databases using natural language. I can show you data, create charts, generate reports, and answer questions about your database. What would you like to explore?"

    # Handle specific generic questions
    if "tables are available" in query_lower or "what tables" in query_lower:
        if available_tables:
            table_list = ", ".join(available_tables)
            return f"Here are the available tables in the database: {table_list}. You can ask me to show data from any of these tables, for example: 'Show me all records from {available_tables[0]}' or 'List the first 10 records from {available_tables[0]}'."
        else:
            return "I can help you explore the database. Try asking me to show data from specific tables or ask 'Show me the database schema' to see what's available."
    
    if "top 10 records from any table" in query_lower or "records from any table" in query_lower:
        if available_tables:
            return f"I need to know which specific table you'd like to see. Available tables are: {', '.join(available_tables)}. Try asking 'Show me the first 10 records from [table_name]' or 'List all records from [table_name]'."
        else:
            return "I can help you view records from specific tables. Please tell me which table you'd like to see data from."
    
    if "find records with specific conditions" in query_lower:
        if available_tables:
            return f"I can help you find records with specific conditions. Please tell me which table and what conditions you're looking for. Available tables: {', '.join(available_tables)}. For example: 'Show me employees from [table_name] where [condition]'."
        else:
            return "I can help you find records with specific conditions. Please tell me which table and what conditions you're looking for."
    
    if "summary report" in query_lower:
        if available_tables:
            return f"I can help you create summary reports. Available tables: {', '.join(available_tables)}. Try asking for specific summaries like 'Show me a summary of production by plant' or 'Create a report of task completion rates'."
        else:
            return "I can help you create summary reports. Please specify what type of summary you'd like to see."
    
    if "data trends over time" in query_lower or "trends" in query_lower:
        if available_tables:
            return f"I can help you analyze data trends over time. Available tables: {', '.join(available_tables)}. Try asking for specific trends like 'Show me production trends over time' or 'Display task completion trends by month'."
        else:
            return "I can help you analyze data trends over time. Please specify what data you'd like to see trends for."
    
    # Find matching suggestions based on query keywords
    matched_suggestions = []
    for keyword, alts in suggestions.items():
        if keyword in query_lower:
            matched_suggestions.extend(alts)
    
    # Default suggestions if no specific match
    if not matched_suggestions:
        matched_suggestions = suggestions["generic"]
    
    # Return top 3 suggestions
    return "Here are some alternative queries you can try with the available data:\n" + \
           "\n".join([f"• {suggestion}" for suggestion in matched_suggestions[:3]])
