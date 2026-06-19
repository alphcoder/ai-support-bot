import aiohttp
from openai import AsyncOpenAI


class AIEngine:
    def __init__(self, api_key: str, system_prompt: str, model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.system_prompt = system_prompt
        self.model = model

    async def get_response(self, user_message: str, history: list[dict]) -> str:
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
        )
        return response.choices[0].message.content

    async def notify_n8n(
        self, webhook_url: str, user_id: int, username: str, question: str, answer: str
    ):
        payload = {
            "user_id": user_id,
            "username": username,
            "question": question,
            "answer": answer,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload, timeout=aiohttp.ClientTimeout(total=5)):
                    pass
        except Exception:
            pass
