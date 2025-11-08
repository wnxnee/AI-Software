"""
Tools Module - Implements Part 3 (Calculator) and Part 4 (RAG & Text2SQL)
"""

import re
import sqlite3
from typing import Dict, List, Any, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import logging

logger = logging.getLogger(__name__)


class Calculator:
    """
    Calculator tool for arithmetic operations
    Implements Part 3: Tool Calling
    """
    
    def calculate(self, expression: str) -> float:
        """
        Safely evaluate arithmetic expressions
        Handles errors gracefully without crashing
        """
        try:
            # Clean expression
            expression = expression.strip()
            
            # Validate expression (only allow numbers, spaces, and operators)
            if not re.match(r'^[\d\s\+\-\*\/\.\(\)]+$', expression):
                raise ValueError("Invalid expression. Only numbers and operators (+, -, *, /) are allowed")
            
            # Check for potentially dangerous patterns
            dangerous_patterns = ['__', 'import', 'eval', 'exec', 'open', 'file']
            if any(pattern in expression.lower() for pattern in dangerous_patterns):
                raise ValueError("Invalid expression detected")
            
            # Safely evaluate
            result = eval(expression, {"__builtins__": {}}, {})
            
            # Validate result
            if not isinstance(result, (int, float)):
                raise ValueError("Result is not a number")
            
            return round(result, 2)
            
        except ZeroDivisionError:
            raise ValueError("Cannot divide by zero")
        except SyntaxError:
            raise ValueError("Invalid syntax in expression")
        except Exception as e:
            raise ValueError(f"Error calculating expression: {str(e)}")


class ProductRetriever:
    """
    Product Knowledge Base with RAG
    Implements Part 4: Custom API & RAG Integration
    """
    
    def __init__(self, index_path: Optional[str] = None):
        # Initialize sentence transformer for embeddings
        try:
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            logger.warning(f"Could not load sentence transformer: {e}")
            self.model = None
        
        # Product database (simulated - in production, scrape from website)
        self.products = [
            {
                "id": "1",
                "name": "ZUS Stainless Steel Tumbler 500ml",
                "description": "Premium stainless steel tumbler with double-wall insulation. Keeps drinks hot for 6 hours, cold for 12 hours.",
                "price": "RM 45.00",
                "category": "Drinkware"
            },
            {
                "id": "2",
                "name": "ZUS Glass Tumbler with Bamboo Lid",
                "description": "Eco-friendly glass tumbler with sustainable bamboo lid. Perfect for cold beverages. 450ml capacity.",
                "price": "RM 35.00",
                "category": "Drinkware"
            },
            {
                "id": "3",
                "name": "ZUS Travel Mug 400ml",
                "description": "Leak-proof travel mug with ergonomic design. Features one-hand operation and fits most car cup holders.",
                "price": "RM 40.00",
                "category": "Drinkware"
            },
            {
                "id": "4",
                "name": "ZUS Ceramic Coffee Mug",
                "description": "Classic ceramic mug with ZUS branding. Microwave and dishwasher safe. 350ml capacity.",
                "price": "RM 25.00",
                "category": "Drinkware"
            },
            {
                "id": "5",
                "name": "ZUS Water Bottle 1L",
                "description": "Large capacity water bottle with time markers. BPA-free plastic with leak-proof cap.",
                "price": "RM 30.00",
                "category": "Drinkware"
            }
        ]
        
        # Build index
        self.index = None
        self.product_texts = []
        self._build_index()
    
    def _build_index(self):
        """Build FAISS index from product descriptions"""
        if not self.model:
            logger.warning("No model available, using simple keyword search")
            return
        
        try:
            # Create text representations
            self.product_texts = [
                f"{p['name']} - {p['description']} Price: {p['price']}"
                for p in self.products
            ]
            
            # Generate embeddings
            embeddings = self.model.encode(self.product_texts)
            
            # Create FAISS index
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(embeddings.astype('float32'))
            
            logger.info(f"Built FAISS index with {len(self.products)} products")
        except Exception as e:
            logger.error(f"Error building index: {e}")
    
    async def retrieve(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        """
        Retrieve relevant products and generate summary
        """
        try:
            if self.index and self.model:
                # Vector search
                query_embedding = self.model.encode([query])
                distances, indices = self.index.search(query_embedding.astype('float32'), top_k)
                
                # Get top products
                results = [self.products[i] for i in indices[0]]
            else:
                # Fallback to keyword search
                results = self._keyword_search(query, top_k)
            
            # Generate summary
            summary = self._generate_summary(query, results)
            
            return {
                "query": query,
                "results": results,
                "summary": summary,
                "count": len(results)
            }
            
        except Exception as e:
            logger.error(f"Error in product retrieval: {e}")
            raise
    
    def _keyword_search(self, query: str, top_k: int) -> List[Dict]:
        """Simple keyword-based search fallback"""
        query_lower = query.lower()
        scored_products = []
        
        for product in self.products:
            score = 0
            text = f"{product['name']} {product['description']}".lower()
            
            # Score based on keyword matches
            for word in query_lower.split():
                if word in text:
                    score += 1
            
            if score > 0:
                scored_products.append((score, product))
        
        # Sort by score and return top k
        scored_products.sort(reverse=True, key=lambda x: x[0])
        return [p for _, p in scored_products[:top_k]]
    
    def _generate_summary(self, query: str, products: List[Dict]) -> str:
        """Generate AI summary of retrieved products"""
        if not products:
            return "I couldn't find any products matching your query. Please try different keywords."
        
        summary = f"I found {len(products)} product(s) related to your query:\n\n"
        
        for i, product in enumerate(products, 1):
            summary += f"{i}. **{product['name']}** ({product['price']})\n"
            summary += f"   {product['description']}\n\n"
        
        summary += "Would you like more details about any of these products?"
        
        return summary


class OutletSQL:
    """
    Text-to-SQL for outlet information
    Implements Part 4: Custom API & RAG Integration
    """
    
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database with outlet data"""
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = self.conn.cursor()
            
            # Create outlets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS outlets (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    area TEXT NOT NULL,
                    address TEXT NOT NULL,
                    opening_time TEXT,
                    closing_time TEXT,
                    phone TEXT,
                    services TEXT
                )
            """)
            
            # Insert sample data (in production, scrape from website)
            sample_outlets = [
                (1, "ZUS Coffee SS 2", "Petaling Jaya", "47, Jalan SS 2/72, SS 2, 47300 Petaling Jaya", "09:00", "22:00", "03-1234-5678", "Dine-in, Takeaway, Delivery"),
                (2, "ZUS Coffee Sunway Pyramid", "Subang Jaya", "LG2, Sunway Pyramid, 3, Jalan PJS 11/15", "10:00", "22:00", "03-2345-6789", "Dine-in, Takeaway"),
                (3, "ZUS Coffee Pavilion KL", "Kuala Lumpur", "Level 6, Pavilion KL, 168, Jalan Bukit Bintang", "10:00", "22:00", "03-3456-7890", "Dine-in, Takeaway, Delivery"),
                (4, "ZUS Coffee Mid Valley", "Kuala Lumpur", "G-074, Ground Floor, Mid Valley Megamall", "10:00", "22:00", "03-4567-8901", "Dine-in, Takeaway"),
                (5, "ZUS Coffee Damansara Uptown", "Petaling Jaya", "G-15, Damansara Uptown, Jalan SS 21/39", "08:00", "20:00", "03-5678-9012", "Dine-in, Takeaway, Delivery"),
            ]
            
            cursor.executemany(
                "INSERT OR IGNORE INTO outlets VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                sample_outlets
            )
            
            self.conn.commit()
            logger.info("Outlet database initialized")
            
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def is_malicious(self, query: str) -> bool:
        """
        Check for SQL injection attempts
        Implements Part 5: Unhappy Flows security
        """
        malicious_patterns = [
            r";\s*DROP",
            r";\s*DELETE",
            r";\s*UPDATE",
            r";\s*INSERT",
            r"--",
            r"/\*",
            r"\*/",
            r"UNION\s+SELECT",
            r"OR\s+1\s*=\s*1",
            r"'\s*OR\s*'",
            r"XOR",
            r"EXEC",
            r"EXECUTE"
        ]
        
        query_upper = query.upper()
        return any(re.search(pattern, query_upper, re.IGNORECASE) for pattern in malicious_patterns)
    
    async def query(self, natural_language_query: str) -> Dict[str, Any]:
        """
        Convert natural language to SQL and execute
        """
        try:
            # Parse query intent and generate SQL
            sql_query = self._generate_sql(natural_language_query)
            
            # Execute query
            cursor = self.conn.cursor()
            cursor.execute(sql_query)
            results = cursor.fetchall()
            
            # Format response
            response = self._format_response(natural_language_query, results)
            
            return {
                "query": natural_language_query,
                "sql": sql_query,
                "results": results,
                "response": response,
                "count": len(results)
            }
            
        except sqlite3.Error as e:
            logger.error(f"SQL error: {e}")
            raise ValueError(f"Database query failed: {str(e)}")
        except Exception as e:
            logger.error(f"Error in outlet query: {e}")
            raise
    
    def _generate_sql(self, query: str) -> str:
        """
        Generate SQL from natural language query
        Simple rule-based Text2SQL (in production, use LLM)
        """
        query_lower = query.lower()
        
        # Base query
        sql = "SELECT * FROM outlets WHERE 1=1"
        
        # Location filters
        locations = ["petaling jaya", "pj", "ss 2", "ss2", "subang", "kuala lumpur", "kl", "damansara"]
        for loc in locations:
            if loc in query_lower:
                if loc in ["pj", "petaling jaya", "ss 2", "ss2"]:
                    sql += " AND area LIKE '%Petaling Jaya%'"
                elif loc in ["kl", "kuala lumpur"]:
                    sql += " AND area LIKE '%Kuala Lumpur%'"
                elif "subang" in loc:
                    sql += " AND area LIKE '%Subang%'"
                elif "damansara" in loc:
                    sql += " AND name LIKE '%Damansara%'"
                break
        
        # Opening hours query
        if any(keyword in query_lower for keyword in ["opening", "open", "hours", "time"]):
            sql = "SELECT name, area, opening_time, closing_time FROM outlets WHERE 1=1"
            # Re-apply location filter if present
            for loc in locations:
                if loc in query_lower:
                    if loc in ["pj", "petaling jaya", "ss 2", "ss2"]:
                        sql += " AND area LIKE '%Petaling Jaya%'"
                    break
        
        return sql
    
    def _format_response(self, query: str, results: List[tuple]) -> str:
        """Format SQL results into natural language response"""
        if not results:
            return "I couldn't find any outlets matching your query. Please try a different location."
        
        query_lower = query.lower()
        
        # Check if asking about opening hours
        if any(keyword in query_lower for keyword in ["opening", "open", "hours", "time"]):
            if len(results) == 1:
                name, area, opening, closing = results[0]
                return f"The {name} in {area} opens at {opening} and closes at {closing}."
            else:
                response = "Here are the opening hours:\n\n"
                for name, area, opening, closing in results:
                    response += f"• {name} ({area}): {opening} - {closing}\n"
                return response
        
        # General outlet information
        if len(results) == 1:
            outlet = results[0]
            return f"Yes! We have {outlet[1]} located at {outlet[3]}. " \
                   f"Opening hours: {outlet[4]} - {outlet[5]}. " \
                   f"Services: {outlet[7]}."
        else:
            response = f"I found {len(results)} outlet(s):\n\n"
            for outlet in results:
                response += f"• {outlet[1]} - {outlet[3]}\n"
                response += f"  Hours: {outlet[4]} - {outlet[5]}\n\n"
            return response
    
    def __del__(self):
        """Clean up database connection"""
        if self.conn:
            self.conn.close()
