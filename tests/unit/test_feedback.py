import pytest
from unittest.mock import AsyncMock, patch
from core.feedback import analyze_feedback


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.requires_openai
class TestAnalyzeFeedback:
    """Unit tests for analyze_feedback function."""
    
    async def test_analyze_positive_feedback(self, mock_openai_response):
        """Test analyzing positive feedback."""
        with patch('core.feedback.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '{"sentiment": "positive", "confidence": 0.95, "summary": "Positive feedback"}'
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_feedback("Отличное мероприятие!")
            
            assert result["sentiment"] == "positive"
            assert result["confidence"] == 0.95
            assert "summary" in result
    
    async def test_analyze_negative_feedback(self, mock_openai_response):
        """Test analyzing negative feedback."""
        with patch('core.feedback.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '{"sentiment": "negative", "confidence": 0.89, "summary": "Negative feedback"}'
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_feedback("Разочарован мероприятием")
            
            assert result["sentiment"] == "negative"
            assert result["confidence"] == 0.89
    
    async def test_analyze_neutral_feedback(self, mock_openai_response):
        """Test analyzing neutral feedback."""
        with patch('core.feedback.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '{"sentiment": "neutral", "confidence": 0.75, "summary": "Neutral feedback"}'
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_feedback("Было нормально")
            
            assert result["sentiment"] == "neutral"
    
    async def test_handles_api_error(self):
        """Test handling OpenAI API error."""
        with patch('core.feedback.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.side_effect = Exception("API Error")
            
            result = await analyze_feedback("Test feedback")
            
            assert result["sentiment"] == "neutral"
            assert result["confidence"] == 0.0
            assert result["summary"] == "Ошибка анализа"
    
    async def test_handles_invalid_json(self, mock_openai_response):
        """Test handling invalid JSON response."""
        with patch('core.feedback.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("invalid json")
            
            result = await analyze_feedback("Test")
            
            assert result["sentiment"] == "neutral"
            assert result["confidence"] == 0.0
