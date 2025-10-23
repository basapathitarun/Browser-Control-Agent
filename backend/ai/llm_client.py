"""
LLM Client - Interfaces with language models
"""
import os
from typing import Optional, List, Dict, Any
from openai import AsyncOpenAI
import anthropic

import logging


class LLMClient:
    """
    Abstraction layer for LLM providers
    Supports OpenAI and Anthropic (Claude)
    """
    
    def __init__(self, provider: str = "openai"):
        self.provider = provider.lower()
        
        if self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable not set")
            self.client = AsyncOpenAI(api_key=api_key)
            self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            
        elif self.provider == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY environment variable not set")
            self.client = anthropic.AsyncAnthropic(api_key=api_key)
            self.model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    async def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None
    ) -> str:
        """Generate text completion"""
        try:
            if self.provider == "openai":
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})
                
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
                
            elif self.provider == "anthropic":
                kwargs = {"model": self.model, "max_tokens": max_tokens, "temperature": temperature}
                if system_prompt:
                    kwargs["system"] = system_prompt
                    
                response = await self.client.messages.create(
                    messages=[{"role": "user", "content": prompt}],
                    **kwargs
                )
                return response.content[0].text
                
        except Exception as e:
            logging.error(f"Error generating text: {e}")
            raise
    
    async def generate_with_history(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate with conversation history"""
        try:
            if self.provider == "openai":
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
                
            elif self.provider == "anthropic":
                # Convert messages format for Anthropic
                anthropic_messages = []
                system_prompt = None
                
                for msg in messages:
                    if msg["role"] == "system":
                        system_prompt = msg["content"]
                    else:
                        anthropic_messages.append({
                            "role": msg["role"],
                            "content": msg["content"]
                        })
                
                kwargs = {
                    "model": self.model,
                    "max_tokens": max_tokens,
                    "messages": anthropic_messages,
                    "temperature": temperature
                }
                if system_prompt:
                    kwargs["system"] = system_prompt
                
                response = await self.client.messages.create(**kwargs)
                return response.content[0].text
                
        except Exception as e:
            logging.error(f"Error generating with history: {e}")
            raise

