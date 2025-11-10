import os
import json
import requests
from web3 import Web3
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


PREDEFINED_TEMPLATES = [
    {
        "name": "Weather Prediction",
        "description": "Predict current weather conditions for specific locations",
        "param_count": 2,
        "min_duration": 3600,  # 1 hour
        "max_duration": 604800,  # 7 days
        "template_data": {
            "api_endpoint": "http://api.weatherapi.com/v1/current.json",
            "api_method": "GET",
            "parser_type": "eq",
            "parser_value": None,
            "parser_path": ["current", "condition", "text"],
            "question_format": "{q} will be {predicted_weather}",
            "params_schema": {
                "q": {"type": "string", "required": True, "description": "City name or coordinates"},
                "predicted_weather": {"type": "string", "required": True, "description": "Predicted weather type (rain, snow, sunny, cloudy, etc.)"}
            }
        }
    },
    {
        "name": "Cryptocurrency Price",
        "description": "Predict cryptocurrency price movements and exact values",
        "param_count": 5,
        "min_duration": 60,  # 1 minutes
        "max_duration": 2592000,  # 30 days
        "template_data": {
            "api_endpoint": "https://api.coinbase.com/v2/exchange-rates",
            "api_method": "GET",
            "parser_type": "exact",
            "parser_value": None,
            "parser_path": ["data", "rates", "USD"],
            "question_format": "{currency} price will {prediction_type_text} {predicted_price} USD",
            "params_schema": {
                "currency": {"type": "string", "required": True, "description": "Cryptocurrency symbol (e.g., BTC, ETH)"},
                "predicted_price": {"type": "number", "required": True, "description": "Predicted price value"},
                "prediction_type": {"type": "string", "required": True, "description": "Prediction type: above, below, or exact"},
                "prediction_type_text": {"type": "string", "required": True, "description": "English text for prediction type (above/below/reach)"},
                "tolerance": {"type": "number", "required": False, "description": "Price tolerance percentage for exact predictions (default: 5.0)"}
            }
        }
    }
]

class TemplateManager:
    def __init__(self, api_base_url: str = "http://localhost:3001/api"):
        
        self.private_key, self.account_address = self.load_wallet_info()
        
        
        self.contract_addresses = self.load_contract_addresses()
        self.factory_address = self.contract_addresses['FactoryContract']
        
        
        self.web3 = Web3(Web3.HTTPProvider("https://1rpc.io/sepolia"))
        self.account = self.web3.eth.account.from_key(self.private_key)
        self.api_base_url = api_base_url
        
        
        self.factory_abi = self.load_contract_abi('Factory', 'Factory', 'FactoryContract.sol')
        self.template_manager_abi = self.load_contract_abi('TemplateManager', 'Factory', 'TemplateManager.sol')
        
        
        self.factory_contract = self.web3.eth.contract(
            address=self.factory_address,
            abi=self.factory_abi
        )
        
        
        template_manager_address = self.factory_contract.functions.templateManager().call()
        self.template_manager_contract = self.web3.eth.contract(
            address=template_manager_address,
            abi=self.template_manager_abi
        )
        
        logger.info(f"TemplateManager initialized with Factory: {self.factory_address}")
        logger.info(f"TemplateManager contract: {template_manager_address}")
    
    def load_wallet_info(self):
        """Load wallet info from tests/wallet.txt"""
        project_root = self.get_project_root()
        wallet_path = os.path.join(project_root, 'tests', 'wallet.txt')
        with open(wallet_path, 'r') as f:
            lines = f.read().strip().split('\n')
            private_key = lines[0].strip()
            account_address = lines[1].strip()
        return private_key, account_address
    
    def load_contract_addresses(self):
        """Load contract addresses from tests/test.address"""
        project_root = self.get_project_root()
        address_path = os.path.join(project_root, 'tests', 'test.address')
        addresses = {}
        with open(address_path, 'r') as f:
            for line in f:
                if ':' in line:
                    name, address = line.strip().split(': ')
                    addresses[name] = address
        return addresses
    
    def get_project_root(self):
        """Get project root directory"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, '..', '..', '..')
    
    def load_contract_abi(self, contract_name: str, folder: str, sol_file: str):
        """Load contract ABI from artifacts"""
        try:
            project_root = self.get_project_root()
            abi_path = os.path.join(
                project_root, 'artifacts', 'contracts', folder, 
                sol_file, f'{contract_name}.json'
            )
            
            with open(abi_path, 'r') as f:
                contract_json = json.load(f)
                return contract_json['abi']
                
        except Exception as e:
            logger.error(f"Failed to load ABI for {contract_name}: {e}")
            raise
    
    def generate_template_id(self, name: str) -> bytes:
        """Generate template ID from name"""
        return self.web3.keccak(text=name)
    
    def make_api_request(self, method: str, endpoint: str, data: dict = None) -> Optional[dict]:
        """Make HTTP request to backend API"""
        try:
            url = f"{self.api_base_url}/{endpoint}"
            
            if method.upper() == 'GET':
                response = requests.get(url, params=data, timeout=10)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, timeout=10)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, timeout=10)
            else:
                logger.error(f"Unsupported HTTP method: {method}")
                return None
            
            if response.status_code in [200, 201]:
                return response.json()
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"API request error: {e}")
            return None
    
    def get_template_from_chain(self, template_id: bytes) -> Optional[Tuple]:
        """Get template from blockchain"""
        try:
            result = self.template_manager_contract.functions.getTemplate(template_id).call()
            return result
        except Exception as e:
            logger.debug(f"Template not found on chain: {e}")
            return None
    
    def add_template_to_chain(self, template_id: bytes, name: str, description: str, 
                            param_count: int, min_duration: int, max_duration: int) -> bool:
        """Add template to blockchain"""
        try:
    
            transaction = self.factory_contract.functions.addTemplate(
                template_id,
                name,
                description,
                param_count,
                min_duration,
                max_duration
            ).build_transaction({
                'from': self.account.address,
                'nonce': self.web3.eth.get_transaction_count(self.account.address),
                'gas': 500000,
                'gasPrice': self.web3.to_wei('20', 'gwei')
            })
            
    
            signed_txn = self.web3.eth.account.sign_transaction(transaction, self.private_key)
            tx_hash = self.web3.eth.send_raw_transaction(signed_txn.raw_transaction)
            
    
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash)
            
            if receipt.status == 1:
                logger.info(f"Template added to chain: {name} (tx: {tx_hash.hex()})")
                return True
            else:
                logger.error(f"Transaction failed: {tx_hash.hex()}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to add template to chain: {e}")
            return False
    
    def get_template_from_db(self, template_id: str) -> Optional[dict]:
        """Get template from database via API"""
        templates = self.make_api_request('GET', 'templates')
        if templates and templates.get('success'):
            for template in templates.get('data', []):
                if template.get('templateId') == template_id:
                    return template
        return None
    
    def get_template_by_id(self, template_id: str) -> Optional[dict]:
        """Get template by ID from predefined templates or database"""
    
        for template in PREDEFINED_TEMPLATES:
            generated_id = self.generate_template_id(template['name']).hex()
            if generated_id == template_id:
                return template
        
    
        return self.get_template_from_db(template_id)
    
    def get_template_by_name(self, template_name: str) -> Optional[dict]:
        """Get template by name from predefined templates"""
        for template in PREDEFINED_TEMPLATES:
            if template['name'] == template_name:
                return template
        return None
    
    def save_template_to_db(self, template_data: dict) -> bool:
        """Save template to database via API"""
        result = self.make_api_request('POST', 'templates', template_data)
        if result and result.get('success'):
            logger.info(f"Template saved to database: {template_data['name']}")
            return True
        else:
            logger.error(f"Failed to save template to database: {template_data['name']}")
            return False
    
    def sync_template(self, template: dict) -> bool:
        """Sync a single template to both chain and database"""
        name = template['name']
        template_id = self.generate_template_id(name)
        template_id_hex = template_id.hex()
        
        logger.info(f"Syncing template: {name} (ID: {template_id_hex})")
        
    
        chain_template = self.get_template_from_chain(template_id)
        chain_exists = chain_template is not None
        
    
        db_template = self.get_template_from_db(template_id_hex)
        db_exists = db_template is not None
        
        success = True
        
    
        if not chain_exists:
            logger.info(f"Adding template to chain: {name}")
            chain_success = self.add_template_to_chain(
                template_id,
                template['name'],
                template['description'],
                template['param_count'],
                template['min_duration'],
                template['max_duration']
            )
            if not chain_success:
                success = False
        else:
            logger.info(f"Template already exists on chain: {name}")
        
    
        if not db_exists:
            logger.info(f"Adding template to database: {name}")
            db_data = {
                'templateId': template_id_hex,
                'name': template['name'],
                'description': template['description'],
                'min_duration': template['min_duration'],
                'max_duration': template['max_duration'],
                **template['template_data']
            }
            db_success = self.save_template_to_db(db_data)
            if not db_success:
                success = False
        else:
        
            needs_update = False
            if db_template and ('question_format' not in db_template or 
                               'min_duration' not in db_template or 
                               'max_duration' not in db_template):
                needs_update = True
                logger.info(f"Template needs update for new fields: {name}")
            
        
            if db_template and 'params_schema' in db_template:
                current_params = set(db_template['params_schema'].keys())
                new_params = set(template['template_data']['params_schema'].keys())
                if current_params != new_params:
                    needs_update = True
                    logger.info(f"Template needs update for params_schema changes: {name}")
                    logger.info(f"Current params: {current_params}")
                    logger.info(f"New params: {new_params}")
            
            if needs_update:
            
                logger.info(f"Updating template in database: {name}")
                db_data = {
                    'templateId': template_id_hex,
                    'name': template['name'],
                    'description': template['description'],
                    'min_duration': template['min_duration'],
                    'max_duration': template['max_duration'],
                    **template['template_data']
                }
            
                result = self.make_api_request('PUT', f'templates/{template_id_hex}', db_data)
                if not result or not result.get('success'):
                    logger.error(f"Failed to update template in database: {name}")
                    success = False
                else:
                    logger.info(f"Template updated successfully in database: {name}")
            else:
                logger.info(f"Template already exists in database: {name}")
        
        return success
    
    def sync_all_templates(self) -> bool:
        """Sync all predefined templates"""
        logger.info("Starting template synchronization...")
        
        success_count = 0
        total_count = len(PREDEFINED_TEMPLATES)
        
        for template in PREDEFINED_TEMPLATES:
            if self.sync_template(template):
                success_count += 1
            else:
                logger.error(f"Failed to sync template: {template['name']}")
        
        logger.info(f"Template sync completed: {success_count}/{total_count} successful")
        return success_count == total_count

def main():
    """Main function for testing"""
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    
    template_manager = TemplateManager()
    
    
    template_manager.sync_all_templates()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()