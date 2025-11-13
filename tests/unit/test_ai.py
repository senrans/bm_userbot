import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from core.ai import detect_intent, analyze_message


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.requires_openai
class TestDetectIntent:
    """Unit tests for detect_intent function."""
    
    async def test_detect_signup_event_intent(self, mock_openai_response):
        """Test detecting signup_event intent."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("signup_event")
            
            result = await detect_intent("Хочу пойти на мероприятие")
            assert result == "signup_event"
    
    async def test_detect_feedback_intent(self, mock_openai_response):
        """Test detecting feedback intent."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("feedback")
            
            result = await detect_intent("Отличное мероприятие!")
            assert result == "feedback"
    
    async def test_detect_request_help_intent(self, mock_openai_response):
        """Test detecting request_help intent."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("request_help")
            
            result = await detect_intent("Помогите мне, пожалуйста")
            assert result == "request_help"
    
    async def test_detect_other_intent(self, mock_openai_response):
        """Test detecting other intent."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("other")
            
            result = await detect_intent("Привет")
            assert result == "other"
    
    async def test_handles_api_error(self):
        """Test handling OpenAI API error."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.side_effect = Exception("API Error")
            
            result = await detect_intent("Test message")
            assert result == "other"
    
    async def test_handles_invalid_response(self, mock_openai_response):
        """Test handling invalid OpenAI response."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("invalid_intent")
            
            result = await detect_intent("Test message")
            assert result == "other"


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.requires_openai  
class TestAnalyzeMessage:
    """Unit tests for analyze_message function."""
    
    async def test_analyze_message_returns_dict(self, mock_openai_response):
        """Test that analyze_message returns proper dict."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response('{"intent": "signup_event", "confidence": 0.95}')
            
            result = await analyze_message("Хочу записаться")
            assert isinstance(result, dict)
            assert "intent" in result
            assert "confidence" in result
    
    async def test_handles_json_parse_error(self, mock_openai_response):
        """Test handling JSON parse errors."""
        with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("not a json")
            
            result = await analyze_message("Test")
            assert result["intent"] == "другое"
            assert result["confidence"] == 0.0
