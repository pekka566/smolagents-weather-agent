# Weather Agent - Testing Guide

## Prerequisites

### 1. Install testing tools

```bash
pip install pytest pytest-cov
```

## Running Tests

### Run all tests

```bash
pytest test_weather_agent.py -v
```

### Run tests with coverage report

```bash
pytest test_weather_agent.py -v --cov=weather_agent_pro --cov-report=term-missing
```

### Run specific test category

```bash
# Only temperature fetch tests
pytest test_weather_agent.py::TestGetTampereTemperature -v

# Only forecast tests
pytest test_weather_agent.py::TestGetTampereForecast -v

# Only alert tests
pytest test_weather_agent.py::TestCheckAndAlertIfExtremeCold -v
```

### Run single test

```bash
pytest test_weather_agent.py::TestCheckAndAlertIfExtremeCold::test_no_alert_when_temperature_above_threshold -v
```

## Test Explanations

### TestGetTampereTemperature

- `test_returns_current_temperature`: Ensures API returns temperature correctly
- `test_positive_temperature`: Tests handling of positive temperatures

### TestGetTampereForecast

- `test_returns_formatted_forecast`: Checks forecast is formatted correctly
- `test_calculates_min_max_correctly`: Ensures daily min/max are calculated correctly

### TestSendWeatherAlertEmail

- `test_sends_email_successfully`: Tests email sending (mocked)

### TestCheckAndAlertIfExtremeCold

- `test_no_alert_when_temperature_above_threshold`: No alert when all temperatures above threshold
- `test_alert_when_current_temperature_below_threshold`: Alert when current < threshold
- `test_alert_when_forecast_below_threshold`: Alert when forecast < threshold
- `test_edge_case_exactly_at_threshold`: Exactly at threshold doesn't trigger alert

## Mock Data

Tests use `unittest.mock` library to fake:

- `requests.get`: OpenWeatherMap API calls
- `smtplib.SMTP_SSL`: Gmail SMTP connection

This way tests:
✅ Don't require real API key
✅ Don't require internet connection
✅ Don't send real emails
✅ Are fast and reliable
✅ Reproducible in any environment

## Test Coverage

Tests cover:

- ✅ Temperature fetching
- ✅ Forecast fetching and formatting
- ✅ Min/max temperature calculations
- ✅ Email sending
- ✅ Alert logic (below/above threshold)
- ✅ Edge cases (exactly at threshold)
- ✅ Constant existence and value

## Continuous Integration (CI)

You can add these tests to CI pipeline (e.g., GitHub Actions):

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: "3.9"
      - name: Install dependencies
        run: |
          pip install pytest pytest-cov requests smolagents
      - name: Run tests
        run: |
          pytest test_weather_agent.py -v --cov=weather_agent_pro
```

## Example Output

```bash
$ pytest test_weather_agent.py -v

test_weather_agent.py::TestGetTampereTemperature::test_returns_current_temperature PASSED
test_weather_agent.py::TestGetTampereTemperature::test_positive_temperature PASSED
test_weather_agent.py::TestGetTampereForecast::test_returns_formatted_forecast PASSED
test_weather_agent.py::TestGetTampereForecast::test_calculates_min_max_correctly PASSED
test_weather_agent.py::TestSendWeatherAlertEmail::test_sends_email_successfully PASSED
test_weather_agent.py::TestCheckAndAlertIfExtremeCold::test_no_alert_when_temperature_above_threshold PASSED
test_weather_agent.py::TestCheckAndAlertIfExtremeCold::test_alert_when_current_temperature_below_threshold PASSED
test_weather_agent.py::TestCheckAndAlertIfExtremeCold::test_alert_when_forecast_below_threshold PASSED
test_weather_agent.py::TestCheckAndAlertIfExtremeCold::test_edge_case_exactly_at_threshold PASSED
test_weather_agent.py::TestColdAlertThreshold::test_threshold_is_defined PASSED
test_weather_agent.py::TestColdAlertThreshold::test_threshold_is_numeric PASSED
test_weather_agent.py::TestColdAlertThreshold::test_threshold_default_value PASSED

============ 12 passed in 0.25s ============
```
