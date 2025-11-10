import requests
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Union
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseValidator(ABC):
    """Base validator abstract class"""
    
    def __init__(self, template_data: Dict[str, Any]):
        self.template_data = template_data
        self.api_endpoint = template_data.get('api_endpoint')
        self.api_method = template_data.get('api_method', 'GET')
        self.parser_type = template_data.get('parser_type')
        self.parser_value = template_data.get('parser_value')
        self.parser_path = template_data.get('parser_path', [])
    
    @abstractmethod
    def validate(self, event_params: Dict[str, Any]) -> bool:
        """Validate event result
        
        Args:
            event_params: Event parameters containing all required template parameters
            
        Returns:
            bool: Validation result, True if prediction is correct, False otherwise
        """
        pass
    
    def make_api_request(self, params: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """Make API request"""
        try:
            if self.api_method.upper() == 'GET':
                response = requests.get(self.api_endpoint, params=params, timeout=10)
            elif self.api_method.upper() == 'POST':
                response = requests.post(self.api_endpoint, json=params, timeout=10)
            else:
                logger.error(f"Unsupported HTTP method: {self.api_method}")
                return None
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"API request error: {e}")
            return None
    
    def extract_value_from_response(self, response_data: Dict[str, Any]) -> Any:
        """Extract target value from API response"""
        try:
            current_data = response_data
            for path_segment in self.parser_path:
                if isinstance(current_data, dict):
                    current_data = current_data.get(path_segment)
                elif isinstance(current_data, list) and str(path_segment).isdigit():
                    index = int(path_segment)
                    if 0 <= index < len(current_data):
                        current_data = current_data[index]
                    else:
                        return None
                else:
                    return None
                
                if current_data is None:
                    return None
            
            return current_data
        except Exception as e:
            logger.error(f"Error extracting value from response: {e}")
            return None
    
    def compare_values(self, actual_value: Any, expected_value: Any, comparison_type: str) -> bool:
        """Compare actual value with expected value"""
        try:
            if comparison_type == 'gt':  # greater than
                return float(actual_value) > float(expected_value)
            elif comparison_type == 'lt':  # less than
                return float(actual_value) < float(expected_value)
            elif comparison_type == 'eq':  # equal
                return actual_value == expected_value
            elif comparison_type == 'gte':  # greater than or equal
                return float(actual_value) >= float(expected_value)
            elif comparison_type == 'lte':  # less than or equal
                return float(actual_value) <= float(expected_value)
            elif comparison_type == 'precip_mm':  # precipitation in mm
                # Special handling for precipitation, greater than 0 indicates precipitation
                return float(actual_value) > 0
            else:
                logger.error(f"Unknown comparison type: {comparison_type}")
                return False
        except (ValueError, TypeError) as e:
            logger.error(f"Error comparing values: {e}")
            return False

class WeatherValidator(BaseValidator):
    """Weather prediction validator"""
    
    def validate(self, event_params: Dict[str, Any]) -> bool:
        """Validate weather prediction
    
    Expected parameters:
    - q: City name or coordinates
    - predicted_weather: Predicted weather type
    """
        try:
            # Extract parameters
            location = event_params.get('q')
            predicted_weather = event_params.get('predicted_weather')
            
            if not all([location, predicted_weather]):
                logger.error("Missing required weather parameters")
                return False
            
            # Build API request parameters to get current weather
            api_params = {
                'key': '8f2007968fbf44a98af143315250308',
                'q': location,
                'aqi': 'no'
            }
            
            # Make API request to get current weather
            response_data = self.make_api_request(api_params)
            if not response_data:
                logger.error("Failed to get current weather data")
                return False
            
            # Get current weather conditions
            current_weather_data = response_data.get('current', {})
            current_condition = current_weather_data.get('condition', {}).get('text', '').lower()
            current_precip = current_weather_data.get('precip_mm', 0)
            
            # Simplified weather matching logic
            predicted_weather_lower = predicted_weather.lower()
            
            # Check if prediction is correct
            if predicted_weather_lower in ['rain', 'rainy']:
                # Predict rain: check for precipitation or weather description contains rain
                is_correct = current_precip > 0 or 'rain' in current_condition
            elif predicted_weather_lower in ['snow', 'snowy']:
                # Predict snow: check if weather description contains snow
                is_correct = 'snow' in current_condition
            elif predicted_weather_lower in ['sunny', 'clear']:
                # Predict sunny: check if weather description contains sunny/clear and no precipitation
                is_correct = ('sunny' in current_condition or 'clear' in current_condition) and current_precip == 0
            elif predicted_weather_lower in ['cloudy', 'overcast']:
                # Predict cloudy: check if weather description contains cloud/overcast
                is_correct = 'cloud' in current_condition or 'overcast' in current_condition
            else:
                # Other weather types: direct string matching
                is_correct = predicted_weather_lower in current_condition
            
            logger.info(f"Weather validation: predicted='{predicted_weather}', actual_condition='{current_condition}', precip={current_precip}mm, result={is_correct}")
            return is_correct
                
        except Exception as e:
            logger.error(f"Weather validation error: {e}")
            return False

class CryptoPriceValidator(BaseValidator):
    """Cryptocurrency price validator"""
    
    def validate(self, event_params: Dict[str, Any]) -> bool:
        """Validate cryptocurrency price prediction
    
    Expected parameters:
    - currency: Cryptocurrency symbol (BTC, ETH, etc.)
    - predicted_price: Predicted price
    - prediction_type: Prediction type ('above', 'below', 'exact')
    - tolerance: Price tolerance percentage (for exact type, default 5%)
    """
        try:
            # Extract parameters
            currency = event_params.get('currency')
            predicted_price = event_params.get('predicted_price')
            prediction_type = event_params.get('prediction_type', 'exact')
            tolerance = event_params.get('tolerance', 5.0)  # Default 5% tolerance
            
            if not all([currency, predicted_price]):
                logger.error("Missing required crypto parameters")
                return False
            
            # Build API request parameters
            api_params = {
                'currency': currency
            }
            
            # Make API request to get current price
            response_data = self.make_api_request(api_params)
            if not response_data:
                logger.error("Failed to get crypto price data")
                return False
            
            # Extract current price data
            current_price = self.extract_value_from_response(response_data)
            if current_price is None:
                logger.error("Failed to extract price data")
                return False
            
            # Convert to numeric type
            try:
                current_price = float(current_price)
                predicted_price = float(predicted_price)
                tolerance = float(tolerance)
            except (ValueError, TypeError):
                logger.error("Invalid price or tolerance values")
                return False
            
            # Validate based on prediction type
            if prediction_type == 'above':
                # Predict price will rise above a certain value
                is_correct = current_price >= predicted_price
            elif prediction_type == 'below':
                # Predict price will fall below a certain value
                is_correct = current_price <= predicted_price
            elif prediction_type == 'exact':
                # Predict specific price with tolerance
                price_diff_percent = abs(current_price - predicted_price) / predicted_price * 100
                is_correct = price_diff_percent <= tolerance
            else:
                logger.error(f"Unknown prediction type: {prediction_type}")
                return False
            
            logger.info(f"Crypto validation: currency={currency}, predicted_price={predicted_price}, current_price={current_price}, type={prediction_type}, result={is_correct}")
            return is_correct
            
        except Exception as e:
            logger.error(f"Crypto validation error: {e}")
            return False

class ValidatorFactory:
    """Validator factory class"""
    
    _validators = {
        'Weather Prediction': WeatherValidator,
        'Cryptocurrency Price': CryptoPriceValidator,
    }
    
    @classmethod
    def create_validator(cls, template_name: str, template_data: Dict[str, Any]) -> Optional[BaseValidator]:
        """Create corresponding validator based on template name"""
        validator_class = cls._validators.get(template_name)
        if validator_class:
            return validator_class(template_data)
        else:
            logger.warning(f"No validator found for template: {template_name}")
            return None
    
    @classmethod
    def register_validator(cls, template_name: str, validator_class: type):
        """Register new validator class"""
        if not issubclass(validator_class, BaseValidator):
            raise ValueError("Validator class must inherit from BaseValidator")
        cls._validators[template_name] = validator_class
        logger.info(f"Registered validator for template: {template_name}")
    
    @classmethod
    def get_supported_templates(cls) -> list:
        """Get list of supported templates"""
        return list(cls._validators.keys())

def validate_event_result(template_name: str, template_data: Dict[str, Any], event_params: Dict[str, Any]) -> Optional[bool]:
    """Convenient function to validate event results

Args:
    template_name: Template name
    template_data: Template configuration data
    event_params: Event parameters

Returns:
    bool: Validation result, None indicates validation failure
"""
    validator = ValidatorFactory.create_validator(template_name, template_data)
    if validator:
        return validator.validate(event_params)
    return None