from openai import AsyncOpenAI
from core.config import settings

client = AsyncOpenAI(api_key=settings.openai_api_key)

async def analyze_feedback(feedback_text: str) -> dict:
    """
    Анализирует отзыв и определяет sentiment.
    
    Returns:
        {
            "sentiment": "positive" | "negative" | "neutral",
            "confidence": 0.95,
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
                        "Проанализируй отзыв о мероприятии. "
                        "Определи тональность: positive, negative или neutral. "
                        "Верни JSON с ключами: sentiment, confidence (от 0 до 1), summary (краткое описание на русском)."
                    )
                },
                {
                    "role": "user",
                    "content": feedback_text
                }
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content)
        return result
    
    except Exception as e:
        print(f"Error analyzing feedback: {e}")
        return {
            "sentiment": "neutral",
            "confidence": 0.0,
            "summary": "Ошибка анализа"
        }
