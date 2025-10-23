"""
Intent Planner - Analyzes user intent and creates action plans
"""
import json
from typing import Dict, Any, List, Optional
import re

from backend.ai.llm_client import LLMClient
import logging



class IntentPlanner:
    """
    Responsible for:
    1. Analyzing user intent
    2. Extracting parameters and constraints
    3. Creating step-by-step execution plans
    """
    
    def __init__(self):
        self.llm = LLMClient()
        
    async def analyze_intent(
        self,
        user_message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze user message and extract structured intent
        """
        prompt = f"""
Analyze this user request and extract structured information:

User Request: "{user_message}"

{f"Previous Context: {json.dumps(context, indent=2)}" if context else ""}

Extract and return JSON with:
{{
    "task": "primary task (search_products | fill_form | find_places | compare_items | navigate | custom)",
    "target": "target website or page",
    "query": "search query or main subject",
    "filters": {{
        "price_max": optional number,
        "price_min": optional number,
        "rating_min": optional number,
        "location": optional string,
        "category": optional string
    }},
    "parameters": {{
        // task-specific parameters
    }},
    "constraints": [
        "list of constraints or requirements"
    ],
    "expected_output": "what user wants as result"
}}

Return ONLY valid JSON, no other text.
"""
        
        response = await self.llm.generate(prompt, max_tokens=500)
        
        # Parse JSON from response
        try:
            # Try to extract JSON from markdown code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
            if json_match:
                intent = json.loads(json_match.group(1))
            else:
                # Try direct parsing
                intent = json.loads(response)
        except json.JSONDecodeError as e:
            logging.error(f"Failed to parse intent JSON: {e}")
            # Fallback to simple extraction
            intent = self._fallback_intent_extraction(user_message)
        
        return intent
    
    def _fallback_intent_extraction(self, message: str) -> Dict[str, Any]:
        """Simple rule-based fallback for intent extraction"""
        message_lower = message.lower()
        
        intent = {
            "task": "custom",
            "query": message,
            "parameters": {},
            "filters": {},
            "constraints": []
        }
        
        # Detect task type
        if any(word in message_lower for word in ["search", "find", "show", "list"]):
            if any(word in message_lower for word in ["product", "laptop", "phone", "item"]):
                intent["task"] = "search_products"
            elif any(word in message_lower for word in ["place", "restaurant", "cafe", "hotel"]):
                intent["task"] = "find_places"
        elif any(word in message_lower for word in ["fill", "form", "register", "signup"]):
            intent["task"] = "fill_form"
        elif "compare" in message_lower:
            intent["task"] = "compare_items"
        
        # Extract price constraints
        price_match = re.search(r'under\s+₹?(\d+(?:,\d+)*)', message_lower)
        if price_match:
            price = int(price_match.group(1).replace(',', ''))
            intent["filters"]["price_max"] = price
        
        # Extract rating constraints
        rating_match = re.search(r'(\d+(?:\.\d+)?)[+★\*]\s*rating', message_lower)
        if rating_match:
            intent["filters"]["rating_min"] = float(rating_match.group(1))
        
        return intent
    
    async def create_plan(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Create a step-by-step execution plan based on intent
        """
        task = intent.get("task", "custom")
        
        if task == "search_products":
            return await self._plan_product_search(intent)
        elif task == "fill_form":
            return await self._plan_form_fill(intent)
        elif task == "find_places":
            return await self._plan_place_search(intent)
        elif task == "compare_items":
            return await self._plan_comparison(intent)
        else:
            return await self._plan_custom_task(intent)
    
    async def _plan_product_search(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan for product search task"""
        query = intent.get("query", "")
        filters = intent.get("filters", {})
        target = intent.get("target", "flipkart")
        
        # Determine website
        if "amazon" in target.lower():
            base_url = "https://www.amazon.in"
            search_selector = "input[name='field-keywords']"
        elif "flipkart" in target.lower():
            base_url = "https://www.flipkart.com"
            search_selector = "input[name='q']"
        else:
            base_url = "https://www.flipkart.com"
            search_selector = "input[name='q']"
        
        plan = [
            {
                "action": "navigate",
                "target": base_url,
                "description": f"Navigate to {target}"
            },
            {
                "action": "wait_for",
                "target": "networkIdle",
                "description": "Wait for page to load"
            },
            {
                "action": "type",
                "target": search_selector,
                "value": query,
                "description": f"Search for '{query}'"
            },
            {
                "action": "click",
                "target": "button[type='submit']",
                "description": "Submit search"
            },
            {
                "action": "wait_for",
                "target": "networkIdle",
                "description": "Wait for results"
            }
        ]
        
        # Add filter steps
        if filters.get("price_max"):
            plan.append({
                "action": "apply_filter",
                "filter_type": "price",
                "value": f"≤ ₹{filters['price_max']:,}",
                "description": f"Filter by price ≤ ₹{filters['price_max']:,}"
            })
        
        if filters.get("rating_min"):
            plan.append({
                "action": "apply_filter",
                "filter_type": "rating",
                "value": f"≥ {filters['rating_min']}★",
                "description": f"Filter by rating ≥ {filters['rating_min']}★"
            })
        
        # Extract results
        plan.append({
            "action": "extract",
            "target": "product listings",
            "data_type": "products",
            "count": 3,
            "description": "Extract top 3 results"
        })
        
        return plan
    
    async def _plan_form_fill(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan for form filling task"""
        target_url = intent.get("target", "")
        
        plan = [
            {
                "action": "navigate",
                "target": target_url,
                "description": f"Navigate to form"
            },
            {
                "action": "wait_for",
                "target": "networkIdle",
                "description": "Wait for form to load"
            },
            {
                "action": "extract",
                "target": "form",
                "data_type": "form_fields",
                "description": "Analyze form fields"
            }
        ]
        
        # LLM will generate field values dynamically during execution
        return plan
    
    async def _plan_place_search(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan for finding places"""
        query = intent.get("query", "")
        location = intent.get("filters", {}).get("location", "")
        
        plan = [
            {
                "action": "navigate",
                "target": "https://www.google.com/maps",
                "description": "Navigate to Google Maps"
            },
            {
                "action": "wait_for",
                "target": "networkIdle",
                "description": "Wait for page load"
            },
            {
                "action": "type",
                "target": "input[name='q']",
                "value": f"{query} {location}",
                "description": f"Search for '{query} {location}'"
            },
            {
                "action": "click",
                "target": "button[type='submit']",
                "description": "Submit search"
            },
            {
                "action": "wait_for",
                "target": "networkIdle",
                "description": "Wait for results"
            },
            {
                "action": "extract",
                "target": "place listings",
                "data_type": "places",
                "count": 3,
                "description": "Extract top 3 places"
            }
        ]
        
        return plan
    
    async def _plan_comparison(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan for comparing items"""
        # This would involve multiple searches and aggregation
        query = intent.get("query", "")
        
        plan = [
            {
                "action": "navigate",
                "target": "https://www.flipkart.com",
                "description": "Navigate to comparison site"
            },
            {
                "action": "type",
                "target": "input[name='q']",
                "value": query,
                "description": f"Search for '{query}'"
            },
            {
                "action": "extract",
                "target": "product listings",
                "data_type": "products",
                "count": 3,
                "description": "Extract items to compare"
            }
        ]
        
        return plan
    
    async def _plan_custom_task(self, intent: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan for custom/unrecognized tasks using LLM"""
        prompt = f"""
Given this user intent:
{json.dumps(intent, indent=2)}

Create a step-by-step browser automation plan. Return JSON array of steps:
[
  {{
    "action": "navigate|wait_for|type|click|extract|apply_filter|scroll",
    "target": "URL or CSS selector",
    "value": "optional value for type actions",
    "description": "human readable step description"
  }}
]

Keep it simple and practical. Return ONLY valid JSON array.
"""
        
        response = await self.llm.generate(prompt, max_tokens=800)
        
        try:
            json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group(1))
            else:
                plan = json.loads(response)
        except:
            # Fallback: create simple navigation plan
            plan = [
                {
                    "action": "navigate",
                    "target": "https://www.google.com",
                    "description": "Navigate to Google"
                }
            ]
        
        return plan