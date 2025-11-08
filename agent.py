"""
Agentic Planner/Controller - Implements Part 2: Agentic Planning
Decides next action (ask, call tool, or finish) based on intent and context
"""

from typing import Dict, List, Any, Optional
from enum import Enum
import re
import logging

logger = logging.getLogger(__name__)


class Intent(Enum):
    """Possible user intents"""
    OUTLET_QUERY = "outlet_query"
    PRODUCT_QUERY = "product_query"
    CALCULATION = "calculation"
    GREETING = "greeting"
    CLARIFICATION = "clarification"
    UNKNOWN = "unknown"


class Action(Enum):
    """Possible agent actions"""
    ASK_CLARIFICATION = "ask_clarification"
    CALL_OUTLET_API = "call_outlet_api"
    CALL_PRODUCT_API = "call_product_api"
    CALL_CALCULATOR = "call_calculator"
    RESPOND = "respond"
    ERROR = "error"


class AgentController:
    """
    Main agent controller implementing the planner/controller loop:
    1. Parse intent and missing information
    2. Choose an action (ask, invoke tool, finish)
    3. Execute action and return result
    """
    
    def __init__(self, calculator, product_retriever, outlet_sql):
        self.calculator = calculator
        self.product_retriever = product_retriever
        self.outlet_sql = outlet_sql
    
    async def process(self, user_input: str, state) -> Dict[str, Any]:
        """
        Main processing loop for agent
        Returns response with actions taken
        """
        actions_taken = []
        
        try:
            # Step 1: Parse intent
            intent = self._parse_intent(user_input, state)
            state.set_intent(intent.value)
            actions_taken.append({
                "type": "intent_detection",
                "intent": intent.value,
                "confidence": "high"
            })
            
            # Step 2: Extract entities and check for missing info
            entities = self._extract_entities(user_input, state)
            missing_info = self._check_missing_info(intent, entities, state)
            
            # Step 3: Decide action based on intent and missing info
            action = self._decide_action(intent, missing_info, state)
            state.set_action(action.value)
            actions_taken.append({
                "type": "action_selection",
                "action": action.value,
                "reason": self._get_action_reason(intent, missing_info)
            })
            
            # Step 4: Execute action
            response = await self._execute_action(
                action, intent, entities, user_input, state, actions_taken
            )
            
            return {
                "response": response,
                "actions": actions_taken,
                "metadata": {
                    "intent": intent.value,
                    "action": action.value,
                    "entities": entities
                }
            }
            
        except Exception as e:
            logger.error(f"Error in agent processing: {str(e)}", exc_info=True)
            return {
                "response": "I apologize, but I encountered an error processing your request. Could you please try again?",
                "actions": actions_taken + [{"type": "error", "message": str(e)}],
                "metadata": {"error": str(e)}
            }
    
    def _parse_intent(self, user_input: str, state) -> Intent:
        """Parse user intent from input"""
        text_lower = user_input.lower()
        
        # Check for greetings
        greetings = ["hello", "hi", "hey", "good morning", "good afternoon"]
        if any(g in text_lower for g in greetings) and len(user_input.split()) < 5:
            return Intent.GREETING
        
        # Check for calculation intent
        calc_patterns = [
            r'\d+\s*[\+\-\*\/]\s*\d+',
            r'calculate|compute|what is|solve'
        ]
        if any(re.search(pattern, text_lower) for pattern in calc_patterns):
            return Intent.CALCULATION
        
        # Check for product query
        product_keywords = ["tumbler", "bottle", "mug", "cup", "drinkware", "product"]
        if any(keyword in text_lower for keyword in product_keywords):
            return Intent.PRODUCT_QUERY
        
        # Check for outlet query
        outlet_keywords = ["outlet", "store", "branch", "location", "address", "opening", "hours"]
        if any(keyword in text_lower for keyword in outlet_keywords):
            return Intent.OUTLET_QUERY
        
        # Check if this is a clarification based on context
        if state.last_intent and len(user_input.split()) < 10:
            # Short response likely answering a clarification question
            return Intent.CLARIFICATION
        
        return Intent.UNKNOWN
    
    def _extract_entities(self, user_input: str, state) -> Dict[str, Any]:
        """Extract entities from user input"""
        entities = {}
        text_lower = user_input.lower()
        
        # Extract location
        locations = [
            "petaling jaya", "pj", "ss 2", "ss2", "ss2 pj", "ss 2 pj",
            "kuala lumpur", "kl", "subang", "damansara", "cheras",
            "ampang", "bangsar", "mid valley", "pavilion", "klcc"
        ]
        
        for loc in locations:
            if loc in text_lower:
                entities["location"] = loc
                state.update_slot("location", loc)
                break
        
        # Extract arithmetic expression
        calc_match = re.search(r'(\d+\.?\d*)\s*([+\-*/])\s*(\d+\.?\d*)', user_input)
        if calc_match:
            entities["expression"] = f"{calc_match.group(1)} {calc_match.group(2)} {calc_match.group(3)}"
        
        # Extract time-related queries
        time_keywords = ["opening time", "open", "close", "hours"]
        if any(keyword in text_lower for keyword in time_keywords):
            entities["query_type"] = "opening_hours"
        
        return entities
    
    def _check_missing_info(self, intent: Intent, entities: Dict, state) -> List[str]:
        """Check what information is missing for the intent"""
        missing = []
        
        if intent == Intent.OUTLET_QUERY:
            # Check if we have location from current input or previous context
            if "location" not in entities and not state.get_slot("location"):
                missing.append("location")
        
        elif intent == Intent.CALCULATION:
            if "expression" not in entities:
                missing.append("expression")
        
        return missing
    
    def _decide_action(self, intent: Intent, missing_info: List[str], state) -> Action:
        """Decide what action to take based on intent and missing info"""
        
        # If critical info is missing, ask for clarification
        if missing_info:
            return Action.ASK_CLARIFICATION
        
        # Route to appropriate tool based on intent
        if intent == Intent.GREETING:
            return Action.RESPOND
        
        elif intent == Intent.OUTLET_QUERY:
            return Action.CALL_OUTLET_API
        
        elif intent == Intent.PRODUCT_QUERY:
            return Action.CALL_PRODUCT_API
        
        elif intent == Intent.CALCULATION:
            return Action.CALL_CALCULATOR
        
        elif intent == Intent.CLARIFICATION:
            # Handle clarification based on previous intent
            if state.last_intent == Intent.OUTLET_QUERY.value:
                return Action.CALL_OUTLET_API
            elif state.last_intent == Intent.PRODUCT_QUERY.value:
                return Action.CALL_PRODUCT_API
            return Action.RESPOND
        
        else:
            return Action.RESPOND
    
    def _get_action_reason(self, intent: Intent, missing_info: List[str]) -> str:
        """Get human-readable reason for action selection"""
        if missing_info:
            return f"Missing information: {', '.join(missing_info)}"
        return f"Intent detected: {intent.value}"
    
    async def _execute_action(
        self, action: Action, intent: Intent, entities: Dict,
        user_input: str, state, actions_taken: List
    ) -> str:
        """Execute the selected action"""
        
        if action == Action.ASK_CLARIFICATION:
            return self._ask_clarification(intent, state)
        
        elif action == Action.CALL_OUTLET_API:
            return await self._call_outlet_api(user_input, entities, state, actions_taken)
        
        elif action == Action.CALL_PRODUCT_API:
            return await self._call_product_api(user_input, state, actions_taken)
        
        elif action == Action.CALL_CALCULATOR:
            return await self._call_calculator(entities, user_input, state, actions_taken)
        
        elif action == Action.RESPOND:
            return self._generate_response(intent, user_input, state)
        
        else:
            return "I'm not sure how to help with that. Could you please rephrase?"
    
    def _ask_clarification(self, intent: Intent, state) -> str:
        """Generate clarification questions"""
        if intent == Intent.OUTLET_QUERY:
            return "Sure! Which area or outlet are you asking about? For example, you can mention Petaling Jaya, Subang, or a specific location."
        
        elif intent == Intent.CALCULATION:
            return "I can help you calculate that! Could you please provide the numbers and operation? For example: '25 + 17' or 'calculate 100 / 4'"
        
        return "Could you provide more details about what you're looking for?"
    
    async def _call_outlet_api(self, query: str, entities: Dict, state, actions: List) -> str:
        """Call the outlet SQL API"""
        try:
            # Use location from entities or state
            location = entities.get("location") or state.get_slot("location")
            
            # Build query with context
            if location and location not in query.lower():
                query = f"{query} {location}"
            
            actions.append({"type": "tool_call", "tool": "outlet_sql", "query": query})
            
            result = await self.outlet_sql.query(query)
            actions.append({"type": "tool_response", "tool": "outlet_sql", "success": True})
            
            return result.get("response", "I found some information about outlets.")
            
        except Exception as e:
            logger.error(f"Error calling outlet API: {str(e)}")
            actions.append({"type": "tool_response", "tool": "outlet_sql", "success": False, "error": str(e)})
            return f"I'm sorry, I couldn't retrieve outlet information at the moment. Please try again later."
    
    async def _call_product_api(self, query: str, state, actions: List) -> str:
        """Call the product retrieval API"""
        try:
            actions.append({"type": "tool_call", "tool": "product_retriever", "query": query})
            
            result = await self.product_retriever.retrieve(query)
            actions.append({"type": "tool_response", "tool": "product_retriever", "success": True})
            
            return result.get("summary", "I found some product information.")
            
        except Exception as e:
            logger.error(f"Error calling product API: {str(e)}")
            actions.append({"type": "tool_response", "tool": "product_retriever", "success": False, "error": str(e)})
            return f"I'm sorry, I couldn't retrieve product information at the moment. Please try again later."
    
    async def _call_calculator(self, entities: Dict, user_input: str, state, actions: List) -> str:
        """Call the calculator tool"""
        try:
            expression = entities.get("expression") or self._extract_simple_calc(user_input)
            
            if not expression:
                return "I couldn't find a calculation in your message. Please provide it like: '5 + 3' or 'calculate 10 * 4'"
            
            actions.append({"type": "tool_call", "tool": "calculator", "expression": expression})
            
            result = self.calculator.calculate(expression)
            actions.append({"type": "tool_response", "tool": "calculator", "success": True, "result": result})
            
            return f"The result of {expression} is {result}"
            
        except ValueError as e:
            actions.append({"type": "tool_response", "tool": "calculator", "success": False, "error": str(e)})
            return f"I couldn't calculate that: {str(e)}. Please provide a valid arithmetic expression."
        except Exception as e:
            logger.error(f"Error calling calculator: {str(e)}")
            actions.append({"type": "tool_response", "tool": "calculator", "success": False, "error": str(e)})
            return f"I'm sorry, the calculator encountered an error. Please try again."
    
    def _extract_simple_calc(self, text: str) -> Optional[str]:
        """Extract simple calculation from text"""
        match = re.search(r'(\d+\.?\d*)\s*([+\-*/])\s*(\d+\.?\d*)', text)
        if match:
            return f"{match.group(1)} {match.group(2)} {match.group(3)}"
        return None
    
    def _generate_response(self, intent: Intent, user_input: str, state) -> str:
        """Generate response for simple intents"""
        if intent == Intent.GREETING:
            return "Hello! I'm the ZUS Coffee assistant. I can help you with:\n- Finding outlet locations and hours\n- Information about our drinkware products\n- Simple calculations\n\nWhat can I help you with today?"
        
        elif intent == Intent.UNKNOWN:
            return "I'm not sure I understand. I can help you find ZUS outlets, answer questions about our products, or do simple calculations. What would you like to know?"
        
        return "How can I assist you today?"
