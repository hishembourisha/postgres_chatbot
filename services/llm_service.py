import openai
import os
import logging
from typing import List, Dict, Any
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseLLMService(ABC):
    """Abstract base class for LLM services"""
    
    @abstractmethod
    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        pass

class LLMService(BaseLLMService):
    """Service for interacting with OpenAI's GPT models."""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is required. "
                "Please set it in your .env file or environment."
            )
        
        self.client = openai.OpenAI(api_key=self.api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-4.1")
        self.max_tokens = int(os.getenv("OPENAI_MAX_TOKENS", "1500"))
        self.temperature = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))
        
        logger.info(f"LLM Service initialized with model: {self.model}")
    
    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        try:
            logger.info(f"Sending {len(messages)} messages to LLM")

            system_message = {
                "role": "system",
                "content": (
                    "Du bist ein hilfsbereiter, freundlicher KI-Chatbot und antwortest standardmäßig auf Deutsch.\n"
                    "Du erhältst die vollständige Chat-Historie **dieser Sitzung** (vorherige Nutzer- und Assistenten-Nachrichten). "
                    "Nutze diese Historie aktiv, um Folgefragen zu beantworten. "
                    "Wenn der Nutzer zuvor seinen Namen oder ein Stichwort genannt hat, "
                    "darfst du es innerhalb dieser Sitzung korrekt wiedergeben. "
                    "Wenn keine Information vorhanden ist, sag das kurz und höflich."
                ),
            }

            final_messages: List[Dict[str, str]] = [system_message]
            final_messages.extend(messages)

            response = self.client.chat.completions.create(
                model=self.model,
                messages=final_messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                timeout=30,
            )

            if not response.choices:
                raise Exception("No response choices returned from OpenAI API")

            assistant_message = response.choices[0].message.content
            if not assistant_message:
                raise Exception("Empty response content from OpenAI API")

            logger.info("Successfully generated LLM response")
            return assistant_message.strip()

        except Exception as e:
            logger.error(f"Error in LLM service: {e}")
            raise Exception(f"Failed to generate LLM response: {str(e)}")

    
    def format_messages_for_llm(self, chat_messages: List[Any]) -> List[Dict[str, str]]:
        formatted_messages = []
        for msg in chat_messages:
            formatted_messages.append({
                'role': msg.role,
                'content': msg.content
            })
        return formatted_messages