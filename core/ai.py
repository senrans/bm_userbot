from openai import AsyncOpenAI
from core.config import settings


client = AsyncOpenAI(api_key=settings.openai_api_key)


async def detect_intent(user_message: str) -> str:
    """
    Определяет намерение пользователя через OpenAI GPT-4o-mini.
    
    Args:
        user_message: Сообщение пользователя
    
    Returns:
        Одно из: "signup_event", "feedback", "request_help", "other"
    """
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты анализируешь намерения пользователя. "
                        "Определи намерение из списка:\n"
                        "- signup_event: пользователь хочет записаться на событие, мероприятие, встречу\n"
                        "- feedback: пользователь даёт обратную связь, отзыв, мнение\n"
                        "- request_help: пользователь просит помощь, задаёт вопрос, требует поддержку\n"
                        "- other: любое другое намерение\n\n"
                        "Ответь ТОЛЬКО одним словом из списка: signup_event, feedback, request_help, other"
                    )
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            temperature=0.2,
            max_tokens=10
        )
        
        intent = response.choices[0].message.content.strip().lower()
        
        valid_intents = ["signup_event", "feedback", "request_help", "other"]
        
        for valid_intent in valid_intents:
            if valid_intent in intent:
                return valid_intent
        
        return "other"
    
    except Exception as e:
        print(f"Error in detect_intent: {e}")
        return "other"


async def analyze_message(user_message: str) -> dict:
    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты анализируешь сообщения пользователей о событиях. "
                        "Определи намерение: записаться, отказаться, узнать детали, другое. "
                        "Верни JSON с ключами: intent (строка) и confidence (число от 0 до 1)."
                    )
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content)
        return result
    
    except Exception as e:
        print(f"Error in analyze_message: {e}")
        return {"intent": "другое", "confidence": 0.0}
