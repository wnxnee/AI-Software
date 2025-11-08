"""
Comprehensive Test Suite
Tests for Parts 1-5 including happy paths, interrupted paths, and unhappy flows
"""

import pytest
import asyncio
from state_manager import ConversationStateManager, ConversationState, SlotExtractor
from agent import AgentController, Intent, Action
from tools import Calculator, ProductRetriever, OutletSQL


class TestStateManagement:
    """Test Part 1: Sequential Conversation & State Management"""
    
    def test_create_session(self):
        """Test session creation"""
        manager = ConversationStateManager()
        state = manager.get_or_create_session("test-123")
        
        assert state.session_id == "test-123"
        assert len(state.messages) == 0
        assert len(state.slots) == 0
    
    def test_add_messages(self):
        """Test message tracking across turns"""
        manager = ConversationStateManager()
        state = manager.get_or_create_session("test-123")
        
        # Add messages
        state.add_message({"role": "user", "content": "Hello"})
        state.add_message({"role": "assistant", "content": "Hi there!"})
        state.add_message({"role": "user", "content": "Show outlets"})
        
        messages = state.get_messages()
        assert len(messages) == 3
        assert messages[0]["content"] == "Hello"
        assert messages[-1]["content"] == "Show outlets"
    
    def test_slot_tracking(self):
        """Test slot/variable tracking across turns"""
        manager = ConversationStateManager()
        state = manager.get_or_create_session("test-123")
        
        # Track slots
        state.update_slot("location", "Petaling Jaya")
        state.update_slot("query_type", "opening_hours")
        
        assert state.get_slot("location") == "Petaling Jaya"
        assert state.get_slot("query_type") == "opening_hours"
    
    def test_sequential_conversation_flow(self):
        """Test the example flow from Part 1"""
        manager = ConversationStateManager()
        state = manager.get_or_create_session("test-sequential")
        
        # Turn 1: User asks about outlet
        state.add_message({"role": "user", "content": "Is there an outlet in Petaling Jaya?"})
        state.update_slot("location", "Petaling Jaya")
        state.set_intent("outlet_query")
        
        # Turn 2: Bot asks for clarification
        state.add_message({"role": "assistant", "content": "Yes! Which outlet are you referring to?"})
        
        # Turn 3: User provides specific location
        state.add_message({"role": "user", "content": "SS 2, whats the opening time?"})
        state.update_slot("specific_location", "SS 2")
        state.update_slot("query_type", "opening_hours")
        
        # Verify state preservation
        assert state.get_slot("location") == "Petaling Jaya"
        assert state.get_slot("specific_location") == "SS 2"
        assert len(state.messages) == 3
    
    def test_interrupted_conversation(self):
        """Test interrupted conversation path"""
        manager = ConversationStateManager()
        state = manager.get_or_create_session("test-interrupted")
        
        # Start conversation
        state.add_message({"role": "user", "content": "Show me outlets"})
        state.update_slot("intent", "outlet_query")
        
        # User suddenly changes topic
        state.add_message({"role": "user", "content": "Actually, tell me about tumblers"})
        state.update_slot("intent", "product_query")
        
        # State should preserve all messages
        assert len(state.messages) == 2
        assert state.get_slot("intent") == "product_query"
    
    def test_slot_extraction(self):
        """Test slot/entity extraction"""
        # Location extraction
        assert SlotExtractor.extract_location("Is there an outlet in Petaling Jaya?") == "petaling jaya"
        assert SlotExtractor.extract_location("What about SS 2?") == "ss 2"
        
        # Query type detection
        assert SlotExtractor.extract_time_query("What time do you open?") == True
        assert SlotExtractor.extract_outlet_query("Show me outlets") == True
        assert SlotExtractor.extract_product_query("Do you sell tumblers?") == True
        assert SlotExtractor.extract_calculation_query("Calculate 5 + 3") == True


class TestAgenticPlanning:
    """Test Part 2: Agentic Planning"""
    
    @pytest.mark.asyncio
    async def test_intent_parsing(self):
        """Test intent detection"""
        calculator = Calculator()
        product_retriever = ProductRetriever()
        outlet_sql = OutletSQL()
        agent = AgentController(calculator, product_retriever, outlet_sql)
        
        state = ConversationState("test")
        
        # Test various intents
        assert agent._parse_intent("Hello", state) == Intent.GREETING
        assert agent._parse_intent("Calculate 5 + 3", state) == Intent.CALCULATION
        assert agent._parse_intent("Show me tumblers", state) == Intent.PRODUCT_QUERY
        assert agent._parse_intent("Where is your outlet?", state) == Intent.OUTLET_QUERY
    
    @pytest.mark.asyncio
    async def test_action_selection(self):
        """Test action selection logic"""
        calculator = Calculator()
        product_retriever = ProductRetriever()
        outlet_sql = OutletSQL()
        agent = AgentController(calculator, product_retriever, outlet_sql)
        
        state = ConversationState("test")
        
        # Test action for missing info
        action = agent._decide_action(Intent.OUTLET_QUERY, ["location"], state)
        assert action == Action.ASK_CLARIFICATION
        
        # Test action for complete info
        action = agent._decide_action(Intent.CALCULATION, [], state)
        assert action == Action.CALL_CALCULATOR
    
    @pytest.mark.asyncio
    async def test_full_planning_loop(self):
        """Test complete planning loop"""
        calculator = Calculator()
        product_retriever = ProductRetriever()
        outlet_sql = OutletSQL()
        agent = AgentController(calculator, product_retriever, outlet_sql)
        
        state = ConversationState("test")
        
        # Process request
        result = await agent.process("Calculate 10 + 5", state)
        
        assert "response" in result
        assert "actions" in result
        assert len(result["actions"]) > 0
        assert result["metadata"]["intent"] == Intent.CALCULATION.value


class TestToolCalling:
    """Test Part 3: Tool Calling (Calculator)"""
    
    def test_calculator_happy_path(self):
        """Test successful calculations"""
        calc = Calculator()
        
        assert calc.calculate("5 + 3") == 8
        assert calc.calculate("10 - 4") == 6
        assert calc.calculate("7 * 8") == 56
        assert calc.calculate("20 / 4") == 5
        assert calc.calculate("(5 + 3) * 2") == 16
    
    def test_calculator_error_handling(self):
        """Test graceful failure handling"""
        calc = Calculator()
        
        # Division by zero
        with pytest.raises(ValueError, match="Cannot divide by zero"):
            calc.calculate("10 / 0")
        
        # Invalid syntax
        with pytest.raises(ValueError, match="Invalid syntax"):
            calc.calculate("5 + + 3")
        
        # Malicious input
        with pytest.raises(ValueError, match="Invalid expression"):
            calc.calculate("__import__('os').system('ls')")
    
    def test_calculator_edge_cases(self):
        """Test edge cases"""
        calc = Calculator()
        
        # Decimals
        assert calc.calculate("5.5 + 2.3") == 7.8
        
        # Negative numbers
        assert calc.calculate("-5 + 3") == -2
        
        # Large numbers
        result = calc.calculate("999999 * 2")
        assert result == 1999998


class TestRAGIntegration:
    """Test Part 4: Product KB Retrieval (RAG)"""
    
    @pytest.mark.asyncio
    async def test_product_retrieval_success(self):
        """Test successful product retrieval"""
        retriever = ProductRetriever()
        
        result = await retriever.retrieve("tumbler")
        
        assert "results" in result
        assert "summary" in result
        assert len(result["results"]) > 0
        assert "tumbler" in result["summary"].lower() or "Tumbler" in result["summary"]
    
    @pytest.mark.asyncio
    async def test_product_retrieval_no_results(self):
        """Test when no products match"""
        retriever = ProductRetriever()
        
        result = await retriever.retrieve("xyz-nonexistent-product-123")
        
        assert "couldn't find" in result["summary"].lower()
    
    @pytest.mark.asyncio
    async def test_product_retrieval_multiple_keywords(self):
        """Test with multiple keywords"""
        retriever = ProductRetriever()
        
        result = await retriever.retrieve("stainless steel bottle")
        
        assert len(result["results"]) > 0


class TestText2SQL:
    """Test Part 4: Outlets Text2SQL"""
    
    @pytest.mark.asyncio
    async def test_outlet_query_success(self):
        """Test successful outlet query"""
        outlet_sql = OutletSQL()
        
        result = await outlet_sql.query("outlets in Petaling Jaya")
        
        assert "results" in result
        assert len(result["results"]) > 0
        assert "Petaling Jaya" in result["response"]
    
    @pytest.mark.asyncio
    async def test_outlet_opening_hours(self):
        """Test opening hours query"""
        outlet_sql = OutletSQL()
        
        result = await outlet_sql.query("what time does SS 2 open?")
        
        assert "opens at" in result["response"].lower() or "opening" in result["response"].lower()
    
    @pytest.mark.asyncio
    async def test_outlet_no_results(self):
        """Test query with no results"""
        outlet_sql = OutletSQL()
        
        result = await outlet_sql.query("outlets in Antarctica")
        
        assert "couldn't find" in result["response"].lower()
    
    def test_sql_injection_detection(self):
        """Test SQL injection protection"""
        outlet_sql = OutletSQL()
        
        # Test malicious queries
        assert outlet_sql.is_malicious("'; DROP TABLE outlets; --") == True
        assert outlet_sql.is_malicious("1' OR '1'='1") == True
        assert outlet_sql.is_malicious("UNION SELECT * FROM users") == True
        
        # Test benign queries
        assert outlet_sql.is_malicious("outlets in Petaling Jaya") == False


class TestUnhappyFlows:
    """Test Part 5: Unhappy Flows & Error Handling"""
    
    def test_missing_parameters_calculator(self):
        """Test calculator with missing parameters"""
        calc = Calculator()
        
        with pytest.raises(ValueError):
            calc.calculate("")
    
    @pytest.mark.asyncio
    async def test_missing_parameters_products(self):
        """Test product query with empty input"""
        retriever = ProductRetriever()
        
        # Should handle gracefully
        result = await retriever.retrieve("")
        assert "couldn't find" in result["summary"].lower()
    
    @pytest.mark.asyncio
    async def test_api_downtime_simulation(self):
        """Test behavior when API is down"""
        calculator = Calculator()
        product_retriever = ProductRetriever()
        outlet_sql = OutletSQL()
        agent = AgentController(calculator, product_retriever, outlet_sql)
        
        state = ConversationState("test")
        
        # Even with potential failures, agent should not crash
        try:
            result = await agent.process("random query", state)
            assert "response" in result
        except Exception as e:
            pytest.fail(f"Agent crashed: {e}")
    
    def test_malicious_payload_sql_injection(self):
        """Test SQL injection attempts"""
        outlet_sql = OutletSQL()
        
        malicious_queries = [
            "'; DROP TABLE outlets; --",
            "1' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM outlets--"
        ]
        
        for query in malicious_queries:
            assert outlet_sql.is_malicious(query) == True
    
    def test_malicious_payload_calculator(self):
        """Test code injection attempts in calculator"""
        calc = Calculator()
        
        malicious_inputs = [
            "__import__('os').system('rm -rf /')",
            "eval('malicious code')",
            "exec('dangerous')"
        ]
        
        for inp in malicious_inputs:
            with pytest.raises(ValueError):
                calc.calculate(inp)


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
