"""
Tests for weather_agent_pro.py tools.
Uses mock data as replacements for OpenWeatherMap API and email.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import weather_agent_pro as agent


class TestGetTampereTemperature:
    """Tests for get_tampere_temperature function"""
    
    @patch('weather_agent_pro.requests.get')
    def test_returns_current_temperature(self, mock_get):
        """Tests that function returns correct temperature"""
        # Mock API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "main": {"temp": -8.19}
        }
        mock_get.return_value = mock_response
        
        result = agent.get_tampere_temperature()
        
        assert result == -8.19
        mock_get.assert_called_once()
    
    @patch('weather_agent_pro.requests.get')
    def test_positive_temperature(self, mock_get):
        """Tests handling of positive temperature"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "main": {"temp": 15.5}
        }
        mock_get.return_value = mock_response
        
        result = agent.get_tampere_temperature()
        
        assert result == 15.5


class TestGetTampereForecast:
    """Tests for get_tampere_forecast function"""
    
    @patch('weather_agent_pro.requests.get')
    def test_returns_formatted_forecast(self, mock_get):
        """Tests that forecast is formatted correctly"""
        # Mock API response for 5-day forecast
        mock_response = Mock()
        mock_response.json.return_value = {
            "list": [
                {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -8.2}},
                {"dt_txt": "2026-02-17 15:00:00", "main": {"temp": -10.2}},
                {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": -16.5}},
                {"dt_txt": "2026-02-18 18:00:00", "main": {"temp": -6.3}},
                {"dt_txt": "2026-02-19 12:00:00", "main": {"temp": -14.1}},
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        result = agent.get_tampere_forecast()
        
        assert "Tampere weather forecast:" in result
        assert "2026-02-17" in result
        assert "2026-02-18" in result
        # Check that min/max temperatures are shown
        assert "-10.2°C" in result or "-8.2°C" in result
    
    @patch('weather_agent_pro.requests.get')
    def test_calculates_min_max_correctly(self, mock_get):
        """Tests that daily min/max are calculated correctly"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "list": [
                {"dt_txt": "2026-02-17 00:00:00", "main": {"temp": -5.0}},
                {"dt_txt": "2026-02-17 06:00:00", "main": {"temp": -10.0}},
                {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -2.0}},
                {"dt_txt": "2026-02-17 18:00:00", "main": {"temp": -7.0}},
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        result = agent.get_tampere_forecast()
        
        # Daily min should be -10.0 and max -2.0
        assert "-10.0°C" in result
        assert "-2.0°C" in result


class TestSendWeatherAlertEmail:
    """Tests for send_weather_alert_email function"""
    
    @patch('weather_agent_pro.smtplib.SMTP_SSL')
    def test_sends_email_successfully(self, mock_smtp):
        """Tests that email is sent successfully"""
        # Mock SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        result = agent.send_weather_alert_email(
            subject="Test Subject",
            message="Test Message"
        )
        
        assert "Email sent" in result
        assert agent.RECIPIENT_EMAIL in result
        mock_server.login.assert_called_once()
        mock_server.send_message.assert_called_once()


class TestCheckAndAlertIfExtremeCold:
    """Tests for check_and_alert_if_extreme_cold function"""
    
    @patch('weather_agent_pro.requests.get')
    def test_no_alert_when_temperature_above_threshold(self, mock_get):
        """Tests that alert is NOT sent when all temperatures are above threshold"""
        def mock_api_call(url, params=None):
            response = Mock()
            if "forecast" in url:
                # Forecast - all temps above threshold
                response.json.return_value = {
                    "list": [
                        {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -10.2}},
                        {"dt_txt": "2026-02-17 15:00:00", "main": {"temp": -12.5}},  # Above threshold
                        {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": -8.2}},
                    ]
                }
            else:
                # Current temperature above threshold
                response.json.return_value = {"main": {"temp": -8.19}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        assert "No alert" in result
        assert "Current temperature" in result
        assert "📧" not in result  # No email icon
    
    @patch('weather_agent_pro.smtplib.SMTP_SSL')
    @patch('weather_agent_pro.requests.get')
    def test_alert_when_current_temperature_below_threshold(self, mock_get, mock_smtp):
        """Tests that alert is sent when current temperature is below threshold"""
        # Mock SMTP
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        def mock_api_call(url, params=None):
            response = Mock()
            if "forecast" in url:
                # Forecast
                response.json.return_value = {
                    "list": [
                        {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -15.0}},
                        {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": -18.0}},
                    ]
                }
            else:
                # Current temperature below threshold
                response.json.return_value = {"main": {"temp": -25.5}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        assert "📧" in result or "Email alert" in result
        assert "-25.5" in result
        assert "BELOW" in result  # Highlight in text
    
    @patch('weather_agent_pro.smtplib.SMTP_SSL')
    @patch('weather_agent_pro.requests.get')
    def test_alert_when_forecast_below_threshold(self, mock_get, mock_smtp):
        """Tests that alert is sent when forecast is below threshold"""
        # Mock SMTP
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        def mock_api_call(url, params=None):
            response = Mock()
            if "forecast" in url:
                # Forecast contains temp below threshold
                response.json.return_value = {
                    "list": [
                        {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -10.0}},
                        {"dt_txt": "2026-02-17 18:00:00", "main": {"temp": -25.0}},  # Below threshold!
                        {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": agent.COLD_ALERT_THRESHOLD}},
                    ]
                }
            else:
                # Current temperature OK
                response.json.return_value = {"main": {"temp": -8.0}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        assert "📧" in result or "Email alert" in result
        assert "-25.0" in result
        assert "BELOW" in result  # Highlight in text
    
    @patch('weather_agent_pro.requests.get')
    def test_edge_case_exactly_at_threshold(self, mock_get):
        """Tests that exactly at threshold does NOT trigger alert (requires < threshold)"""
        def mock_api_call(url, params=None):
            response = Mock()
            threshold = agent.COLD_ALERT_THRESHOLD
            if "forecast" in url:
                response.json.return_value = {
                    "list": [{"dt_txt": "2026-02-17 12:00:00", "main": {"temp": threshold}}]
                }
            else:
                response.json.return_value = {"main": {"temp": threshold}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        # Exactly at threshold should not trigger alert (requires < threshold)
        assert "No alert" in result
        assert "📧" not in result  # No email
    
    @patch('weather_agent_pro.requests.get')
    def test_daily_breakdown_shown(self, mock_get):
        """Tests that report shows daily temperatures"""
        def mock_api_call(url, params=None):
            response = Mock()
            if "forecast" in url:
                response.json.return_value = {
                    "list": [
                        {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -8.2}},
                        {"dt_txt": "2026-02-17 18:00:00", "main": {"temp": -10.2}},
                        {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": -16.5}},
                        {"dt_txt": "2026-02-18 15:00:00", "main": {"temp": -6.3}},
                    ]
                }
            else:
                response.json.return_value = {"main": {"temp": -8.19}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        # Check that dates are shown
        assert "2026-02-17" in result
        assert "2026-02-18" in result
        # Check that temperatures are shown
        assert "-10.2" in result or "-8.2" in result
        assert "Forecast for next days" in result or "Forecast" in result
    
    @patch('weather_agent_pro.requests.get')
    def test_cold_days_are_highlighted(self, mock_get):
        """Tests that cold days are highlighted in report"""
        def mock_api_call(url, params=None):
            response = Mock()
            if "forecast" in url:
                response.json.return_value = {
                    "list": [
                        {"dt_txt": "2026-02-17 12:00:00", "main": {"temp": -8.0}},
                        {"dt_txt": "2026-02-18 09:00:00", "main": {"temp": -25.0}},  # Cold!
                    ]
                }
            else:
                response.json.return_value = {"main": {"temp": -10.0}}
            return response
        
        mock_get.side_effect = mock_api_call
        
        result = agent.check_and_alert_if_extreme_cold()
        
        # Highlight marker for cold day
        assert "⚠️" in result
        assert "BELOW" in result
        assert "-25.0" in result


class TestColdAlertThreshold:
    """Tests for COLD_ALERT_THRESHOLD constant"""
    
    def test_threshold_is_defined(self):
        """Tests that constant is defined"""
        assert hasattr(agent, 'COLD_ALERT_THRESHOLD')
    
    def test_threshold_is_numeric(self):
        """Tests that constant is numeric"""
        assert isinstance(agent.COLD_ALERT_THRESHOLD, (int, float))
    
    def test_threshold_default_value(self):
        """Tests that default threshold is -15 (when not overridden by env var)"""
        # Note: threshold can be configured via COLD_ALERT_THRESHOLD environment variable
        assert agent.COLD_ALERT_THRESHOLD == -15


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
