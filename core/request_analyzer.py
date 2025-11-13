from openai import AsyncOpenAI
from core.config import settings
from typing import List

client = AsyncOpenAI(api_key=settings.openai_api_key)

async def analyze_request(request_text: str) -> dict:
    """
    Анализирует запрос резидента.
    
    Returns:
        {
            "category": "полиграфия",
            "tags": ["печать", "дизайн"],
            "competencies": ["дизайн", "полиграфия"],
            "summary": "Краткое описание"
        }
    """
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Проанализируй запрос от резидента бизнес-клуба. "
                        "Определи:\n"
                        "1. category - основная категория (одно слово: полиграфия, партнёр, консультация, сервис и т.д.)\n"
                        "2. tags - ключевые слова из запроса (массив)\n"
                        "3. competencies - какие компетенции нужны для помощи (массив)\n"
                        "4. summary - краткое описание запроса на русском\n\n"
                        "Верни JSON с этими ключами."
                    )
                },
                {
                    "role": "user",
                    "content": request_text
                }
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content)
        return result
    
    except Exception as e:
        print(f"Error analyzing request: {e}")
        return {
            "category": "другое",
            "tags": [],
            "competencies": [],
            "summary": request_text[:100]
        }
