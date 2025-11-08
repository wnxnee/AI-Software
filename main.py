"""
Mindhive AI Software Engineer Assessment - Main FastAPI Application
Backend server with state management, agentic planning, and tool integration
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime
import logging

# Import our modules (to be created)
from agent import AgentController
from tools import Calculator, ProductRetriever, OutletSQL
from state_manager import ConversationStateManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Mindhive Chatbot API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
state_manager = ConversationStateManager()
calculator = Calculator()
product_retriever = ProductRetriever()
outlet_sql = OutletSQL()
agent_controller = AgentController(
    calculator=calculator,
    product_retriever=product_retriever,
    outlet_sql=outlet_sql
)

# Request/Response Models
class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    session_id: str
    response: str
    messages: List[ChatMessage]
    agent_actions: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None

class ProductQuery(BaseModel):
    query: str

class OutletQuery(BaseModel):
    query: str

# Health check
@app.get("/")
async def root():
    return {
        "status": "healthy",
        "service": "Mindhive Chatbot API",
        "endpoints": ["/chat", "/products", "/outlets", "/calculator"]
    }

# Main chat endpoint
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main conversational endpoint with agentic planning and state management
    """
    try:
        # Get or create session
        session_id = request.session_id or str(uuid.uuid4())
        
        # Get conversation state
        state = state_manager.get_or_create_session(session_id)
        
        # Add user message to history
        user_message = ChatMessage(
            role="user",
            content=request.message,
            timestamp=datetime.now().isoformat()
        )
        state.add_message(user_message.dict())
        
        # Process through agent controller
        agent_response = await agent_controller.process(
            user_input=request.message,
            state=state
        )
        
        # Add assistant message to history
        assistant_message = ChatMessage(
            role="assistant",
            content=agent_response["response"],
            timestamp=datetime.now().isoformat(),
            metadata=agent_response.get("metadata")
        )
        state.add_message(assistant_message.dict())
        
        # Save state
        state_manager.save_session(session_id, state)
        
        return ChatResponse(
            session_id=session_id,
            response=agent_response["response"],
            messages=state.get_messages(),
            agent_actions=agent_response.get("actions", []),
            metadata=agent_response.get("metadata")
        )
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# Product KB endpoint (RAG)
@app.get("/products")
async def get_products(query: str):
    """
    Retrieval-Augmented Generation endpoint for ZUS product knowledge
    Returns top-k relevant products with AI-generated summary
    """
    try:
        if not query or len(query.strip()) == 0:
            raise HTTPException(
                status_code=400,
                detail="Query parameter cannot be empty"
            )
        
        result = await product_retriever.retrieve(query)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in products endpoint: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Product retrieval failed: {str(e)}")

# Outlets Text2SQL endpoint
@app.get("/outlets")
async def get_outlets(query: str):
    """
    Text-to-SQL endpoint for ZUS outlet information
    Translates natural language to SQL and returns results
    """
    try:
        if not query or len(query.strip()) == 0:
            raise HTTPException(
                status_code=400,
                detail="Query parameter cannot be empty"
            )
        
        # Check for potential SQL injection
        if outlet_sql.is_malicious(query):
            logger.warning(f"Potential malicious query detected: {query}")
            raise HTTPException(
                status_code=400,
                detail="Invalid query detected. Please rephrase your question."
            )
        
        result = await outlet_sql.query(query)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in outlets endpoint: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Outlet query failed: {str(e)}")

# Calculator endpoint
@app.post("/calculator")
async def calculate(expression: str):
    """
    Calculator tool for arithmetic operations
    """
    try:
        if not expression or len(expression.strip()) == 0:
            raise HTTPException(
                status_code=400,
                detail="Expression cannot be empty"
            )
        
        result = calculator.calculate(expression)
        return {
            "expression": expression,
            "result": result,
            "success": True
        }
        
    except ValueError as e:
        return {
            "expression": expression,
            "error": str(e),
            "success": False
        }
    except Exception as e:
        logger.error(f"Error in calculator endpoint: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

# Reset session endpoint
@app.delete("/session/{session_id}")
async def reset_session(session_id: str):
    """
    Reset a conversation session
    """
    try:
        state_manager.delete_session(session_id)
        return {"status": "success", "message": "Session reset successfully"}
    except Exception as e:
        logger.error(f"Error resetting session: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to reset session: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
