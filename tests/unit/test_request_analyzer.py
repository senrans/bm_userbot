import pytest
from unittest.mock import AsyncMock, patch
from core.request_analyzer import analyze_request


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.requires_openai
class TestAnalyzeRequest:
    """Unit tests for analyze_request function."""
    
    async def test_analyze_request_returns_complete_data(self, mock_openai_response):
        """Test that analyze_request returns all required fields."""
        with patch('core.request_analyzer.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '''{
                "category": "полиграфия",
                "tags": ["визитки", "печать"],
                "competencies": ["дизайн", "полиграфия"],
                "summary": "Нужна помощь с печатью визиток"
            }'''
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_request("Нужна помощь с полиграфией")
            
            assert result["category"] == "полиграфия"
            assert isinstance(result["tags"], list)
            assert isinstance(result["competencies"], list)
            assert "summary" in result
    
    async def test_analyze_partner_request(self, mock_openai_response):
        """Test analyzing partner search request."""
        with patch('core.request_analyzer.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '''{
                "category": "партнёр",
                "tags": ["бизнес", "инвестиции"],
                "competencies": ["бизнес", "финансы"],
                "summary": "Ищет партнёра для бизнеса"
            }'''
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_request("Ищу партнёра для открытия филиала")
            
            assert result["category"] == "партнёр"
    
    async def test_analyze_consultation_request(self, mock_openai_response):
        """Test analyzing consultation request."""
        with patch('core.request_analyzer.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            response_data = '''{
                "category": "консультация",
                "tags": ["юриспруденция", "договор"],
                "competencies": ["юриспруденция"],
                "summary": "Нужна юридическая консультация"
            }'''
            mock_create.return_value = mock_openai_response(response_data)
            
            result = await analyze_request("Нужна юридическая консультация")
            
            assert result["category"] == "консультация"
            assert "юриспруденция" in result["competencies"]
    
    async def test_handles_api_error(self):
        """Test handling OpenAI API error."""
        with patch('core.request_analyzer.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.side_effect = Exception("API Error")
            
            result = await analyze_request("Test request")
            
            assert result["category"] == "другое"
            assert result["tags"] == []
            assert result["competencies"] == []
            assert len(result["summary"]) <= 100
    
    async def test_handles_invalid_json(self, mock_openai_response):
        """Test handling invalid JSON response."""
        with patch('core.request_analyzer.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_openai_response("not json")
            
            result = await analyze_request("Test")
            
            assert result["category"] == "другое"
            assert result["tags"] == []
