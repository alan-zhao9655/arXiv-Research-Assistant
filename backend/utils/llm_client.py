"""
LLM Client - OpenAI API wrapper for agents.
"""

import os
import json
import re
from openai import OpenAI
import dotenv
dotenv.load_dotenv()


class LLMClient:
    """OpenAI API wrapper with JSON parsing support."""
    
    def __init__(self, model: str = "gpt-5-mini"):
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")
        
        self.client = OpenAI(api_key=api_key)
        self.model = model
    
    def complete(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 2048,
    ) -> str:
        """Send completion request and return text response."""
        response = self.client.chat.completions.create(
            model=self.model,
            max_completion_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
        )
        return response.choices[0].message.content
    
    def complete_json(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 2048,
    ) -> dict:
        """Send completion request and parse JSON response."""
        json_prompt = system_prompt + "\n\nRespond with valid JSON only. No markdown, no explanation."
        
        text = self.complete(json_prompt, user_message, max_tokens)
        return self._parse_json(text)
    
    def _parse_json(self, text: str) -> dict:
        """Parse JSON from response text."""
        # Remove markdown code blocks
        text = re.sub(r'^```json\s*', '', text.strip())
        text = re.sub(r'^```\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            # Try to extract JSON object
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
            return {"error": "JSON parse failed", "raw": text[:500]}
    
    def stream(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 4096,
    ):
        """Stream completion response."""
        stream = self.client.chat.completions.create(
            model=self.model,
            max_completion_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            stream=True
        )
        
        for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


# Singleton
_client = None

def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
