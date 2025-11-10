"""Validator configuration file

This file demonstrates how to add validation logic for new templates
"""

from validators import BaseValidator, ValidatorFactory
import logging

logger = logging.getLogger(__name__)

class StockPriceValidator(BaseValidator):
    """Stock price validator example"""
    
    def validate(self, event_params):
        """Validate stock price prediction
    
    Expected parameters:
    - symbol: Stock symbol (AAPL, GOOGL, etc.)
    - threshold: Price threshold
    """
        try:
            symbol = event_params.get('symbol')
            threshold = event_params.get('threshold')
            
            if not all([symbol, threshold]):
                logger.error("Missing required stock parameters")
                return False
            
            # Build API request parameters
            api_params = {
                'symbol': symbol
            }
            
            # Make API request
            response_data = self.make_api_request(api_params)
            if not response_data:
                logger.error("Failed to get stock price data")
                return False
            
            # Extract price data
            current_price = self.extract_value_from_response(response_data)
            if current_price is None:
                logger.error("Failed to extract stock price data")
                return False
            
            # Compare current price with threshold
            result = self.compare_values(current_price, threshold, self.parser_type)
            logger.info(f"Stock validation: symbol={symbol}, current_price={current_price}, threshold={threshold}, result={result}")
            return result
            
        except Exception as e:
            logger.error(f"Stock validation error: {e}")
            return False

class SportsEventValidator(BaseValidator):
    """Sports event validator example"""
    
    def validate(self, event_params):
        """Validate sports event result
    
    Expected parameters:
    - match_id: Match ID
    - predicted_winner: Predicted winner
    """
        try:
            match_id = event_params.get('match_id')
            predicted_winner = event_params.get('predicted_winner')
            
            if not all([match_id, predicted_winner]):
                logger.error("Missing required sports parameters")
                return False
            
            # Build API request parameters
            api_params = {
                'match_id': match_id
            }
            
            # Make API request
            response_data = self.make_api_request(api_params)
            if not response_data:
                logger.error("Failed to get sports match data")
                return False
            
            # Extract match result
            actual_winner = self.extract_value_from_response(response_data)
            if actual_winner is None:
                logger.error("Failed to extract match result")
                return False
            
            # Compare predicted result with actual result
            result = self.compare_values(actual_winner, predicted_winner, 'eq')
            logger.info(f"Sports validation: match_id={match_id}, predicted={predicted_winner}, actual={actual_winner}, result={result}")
            return result
            
        except Exception as e:
            logger.error(f"Sports validation error: {e}")
            return False

def register_custom_validators():
    """Register custom validators
    
    Call this function to register new validator types
    """
    try:
        # Register stock price validator
        ValidatorFactory.register_validator('Stock Price Prediction', StockPriceValidator)
        
        # Register sports event validator
        ValidatorFactory.register_validator('Sports Event Prediction', SportsEventValidator)
        
        logger.info("Custom validators registered successfully")
        
    except Exception as e:
        logger.error(f"Error registering custom validators: {e}")

# Example template configuration
CUSTOM_TEMPLATES = [
    {
        "name": "Stock Price Prediction",
        "api_endpoint": "https://api.example.com/stock",
        "api_method": "GET",
        "parser_type": "gt",
        "parser_value": 0,
        "parser_path": ["price", "current"],
        "question_format": "Will {symbol} stock price be above ${threshold}?",
        "params_schema": {
            "symbol": {"type": "string", "description": "Stock symbol (e.g., AAPL)"},
            "threshold": {"type": "number", "description": "Price threshold"}
        }
    },
    {
        "name": "Sports Event Prediction",
        "api_endpoint": "https://api.example.com/sports",
        "api_method": "GET",
        "parser_type": "eq",
        "parser_value": None,
        "parser_path": ["match", "winner"],
        "question_format": "Will {predicted_winner} win match {match_id}?",
        "params_schema": {
            "match_id": {"type": "string", "description": "Match ID"},
            "predicted_winner": {"type": "string", "description": "Predicted winner team name"}
        }
    }
]

if __name__ == "__main__":
    # Test validator registration
    register_custom_validators()
    
    # Show supported templates
    supported_templates = ValidatorFactory.get_supported_templates()
    print(f"Supported templates: {supported_templates}")