"""
Agent Orchestrator - Main coordination logic
"""
import asyncio
import json
from typing import AsyncGenerator, Dict, Any, List
from datetime import datetime
import logging

from backend.agent.planner import IntentPlanner
from backend.agent.conversation import ConversationManager
from backend.browser.controller import BrowserController
from backend.ai.llm_client import LLMClient

import logging


class AgentOrchestrator:
    """
    Orchestrates the agent's behavior:
    1. Receives user message
    2. Plans actions using LLM
    3. Executes browser actions
    4. Streams progress updates
    """
    
    def __init__(
        self,
        conversation_manager: ConversationManager,
        browser_controller: BrowserController
    ):
        self.conversation = conversation_manager
        self.browser = browser_controller
        self.planner = IntentPlanner()
        self.llm = LLMClient()
        
    async def process_message(self, user_message: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process a user message and yield events as they happen
        """
        try:
            # Add to conversation history
            self.conversation.add_message("user", user_message)
            
            # Step 1: Understand intent
            yield {
                "type": "status",
                "status": "analyzing",
                "content": "Understanding your request...",
                "timestamp": datetime.now().isoformat()
            }
            
            intent = await self.planner.analyze_intent(
                user_message,
                self.conversation.get_context()
            )
            
            logging.info(f"Parsed intent: {intent}")
            
            # Step 2: Plan actions
            yield {
                "type": "status",
                "status": "planning",
                "content": f"Planning to {intent.get('task', 'execute task')}...",
                "timestamp": datetime.now().isoformat()
            }
            
            plan = await self.planner.create_plan(intent)
            
            logging.info(f"Created plan with {len(plan)} steps")
            
            # Step 3: Execute plan
            results = []
            for step_idx, step in enumerate(plan):
                try:
                    # Stream step start
                    yield {
                        "type": "action",
                        "action": step["action"],
                        "target": step.get("target", ""),
                        "value": step.get("value"),
                        "status": "in_progress",
                        "step": step_idx + 1,
                        "total_steps": len(plan),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Execute step
                    result = await self._execute_step(step)
                    results.append(result)
                    
                    # Stream step completion
                    yield {
                        "type": "action",
                        "action": step["action"],
                        "target": step.get("target", ""),
                        "value": step.get("value"),
                        "status": "completed",
                        "result": result,
                        "step": step_idx + 1,
                        "total_steps": len(plan),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Small delay for readability
                    await asyncio.sleep(0.3)
                    
                except Exception as e:
                    logging.error(f"Error executing step {step}: {e}")
                    yield {
                        "type": "action",
                        "action": step["action"],
                        "target": step.get("target", ""),
                        "status": "failed",
                        "error": str(e),
                        "step": step_idx + 1,
                        "total_steps": len(plan),
                        "timestamp": datetime.now().isoformat()
                    }
                    break
            
            # Step 4: Generate final response
            final_response = await self._generate_response(intent, results)
            
            self.conversation.add_message("assistant", final_response)
            
            yield {
                "type": "agent",
                "content": final_response,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error in orchestrator: {e}", exc_info=True)
            yield {
                "type": "error",
                "content": f"I encountered an error: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    async def _execute_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single plan step"""
        action = step["action"]
        
        if action == "navigate":
            url = step["target"]
            await self.browser.navigate(url)
            return {"url": url, "title": await self.browser.get_title()}
        
        elif action == "wait_for":
            condition = step["target"]
            await self.browser.wait_for(condition)
            return {"condition": condition}
        
        elif action == "type":
            selector = step["target"]
            value = step["value"]
            await self.browser.type_text(selector, value)
            return {"selector": selector, "value": value}
        
        elif action == "click":
            selector = step["target"]
            await self.browser.click(selector)
            return {"selector": selector}
        
        elif action == "extract":
            selector = step.get("target", "body")
            data_type = step.get("data_type", "text")
            extracted = await self.browser.extract_data(selector, data_type)
            return extracted
        
        elif action == "apply_filter":
            filter_type = step.get("filter_type")
            value = step.get("value")
            await self.browser.apply_filter(filter_type, value)
            return {"filter_type": filter_type, "value": value}
        
        elif action == "scroll":
            direction = step.get("direction", "down")
            await self.browser.scroll(direction)
            return {"direction": direction}
        
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _generate_response(
        self,
        intent: Dict[str, Any],
        results: List[Dict[str, Any]]
    ) -> str:
        """Generate natural language response from results"""
        
        # Extract key information
        task = intent.get("task", "task")
        
        # Find extracted data in results
        extracted_data = None
        for result in results:
            if "items" in result or "count" in result:
                extracted_data = result
                break
        
        if extracted_data:
            # Use LLM to generate nice response
            prompt = f"""
Given this task: {task}

And these results: {json.dumps(extracted_data, indent=2)}

Generate a concise, helpful response to the user. Include key details but keep it brief.
Also ask if they'd like any follow-up actions.
"""
            response = await self.llm.generate(prompt, max_tokens=200)
            return response
        else:
            return f"I've completed the {task}. What would you like to do next?"
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            await self.browser.close()
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")