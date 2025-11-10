import os
import sys
import logging
from typing import Optional
import requests
from web3 import Web3
from templates import TemplateManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class InitializationService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.template_manager: Optional[TemplateManager] = None
    
    def validate_configuration(self) -> bool:
        """Validate configuration and connections"""
        try:
            # Check API connection
            api_url = 'http://localhost:3001/api'
            if not self.check_api_connection(api_url):
                return False
            
            # Check blockchain connection
            web3_provider = "https://1rpc.io/sepolia"
            if not self.check_blockchain_connection(web3_provider):
                return False
                
            return True
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False
    
    def check_api_connection(self, api_url: str) -> bool:
        """Check if backend API is accessible"""
        try:
            response = requests.get(f"{api_url}/templates", timeout=5)
            if response.status_code == 200:
                self.logger.info("Backend API connection successful")
                return True
            else:
                self.logger.error(f"Backend API returned status code: {response.status_code}")
                return False
        except Exception as e:
            self.logger.error(f"Failed to connect to backend API: {e}")
            return False
    
    def check_blockchain_connection(self, web3_provider: str) -> bool:
        """Check blockchain connection"""
        try:
            web3 = Web3(Web3.HTTPProvider(web3_provider))
            latest_block = web3.eth.block_number
            self.logger.info(f"Blockchain connection successful. Latest block: {latest_block}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to blockchain: {e}")
            return False
    
    def initialize_template_manager(self) -> bool:
        """Initialize the template manager"""
        try:
            api_base_url = 'http://localhost:3001/api'
            
            self.template_manager = TemplateManager(api_base_url=api_base_url)
            
            self.logger.info("Template manager initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize template manager: {e}")
            return False
    
    def sync_templates(self) -> bool:
        """Initialize and sync all templates"""
        self.logger.info("Starting template initialization...")
        
        try:
            # Sync all predefined templates
            success = self.template_manager.sync_all_templates()
            
            if success:
                self.logger.info("Template initialization completed successfully")
                return True
            else:
                self.logger.error("Template initialization completed with errors")
                return False
                
        except Exception as e:
            self.logger.error(f"Template initialization failed: {e}")
            return False
    
    def run_initialization(self) -> bool:
        """Run the complete initialization process"""
        self.logger.info("Starting initialization process...")
        
        # Validate configuration
        if not self.validate_configuration():
            self.logger.error("Configuration validation failed")
            return False
        
        # Initialize template manager
        if not self.initialize_template_manager():
            self.logger.error("Template manager initialization failed")
            return False
        
        # Sync templates
        if not self.sync_templates():
            self.logger.error("Template synchronization failed")
            return False
        
        self.logger.info("Initialization completed successfully")
        return True

def main():
    """Main function"""
    try:
        init_service = InitializationService()
        success = init_service.run_initialization()
        
        if success:
            logger.info("Initialization service completed successfully")
            sys.exit(0)
        else:
            logger.error("Initialization service failed")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Initialization service error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()