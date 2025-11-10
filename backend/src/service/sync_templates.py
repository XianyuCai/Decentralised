#!/usr/bin/env python3
"""
Template Synchronization Script
Syncs predefined templates to both blockchain and database
"""

import logging
from templates import TemplateManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    """Main function to sync templates"""
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize template manager
        logger.info("Initializing template manager...")
        template_manager = TemplateManager()
        
        # Sync all predefined templates
        logger.info("Starting template synchronization...")
        success = template_manager.sync_all_templates()
        
        if success:
            logger.info("Template synchronization completed successfully")
        else:
            logger.error("Template synchronization failed")
            return 1
            
    except Exception as e:
        logger.error(f"Template synchronization error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())