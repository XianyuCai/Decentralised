"""
Oracle Service for Blockchain Event Monitoring
Monitors PredictionEventCreated events and resolves markets automatically
"""

import os
import sys
import json
import time
import logging
import asyncio
from datetime import datetime, timezone
import requests

from web3 import Web3
try:
    from web3.middleware import geth_poa_middleware
except ImportError:
    from web3.middleware import ExtraDataToPOAMiddleware as geth_poa_middleware

# Import validation framework
from validators import validate_event_result
from templates import TemplateManager
from validator_config import register_custom_validators

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class OracleService:
    def __init__(self):
        self.w3 = None
        self.account = None
        self.private_key = None
        self.contract_addresses = {}
        self.factory_contract = None
        self.event_manager_contract = None
        self.oracle_contract = None
        
        # API configuration
        self.api_base_url = "http://localhost:3001/api"
        
        # Service state
        self.running = False
        self.last_processed_block = 0
        self.poll_interval = 10  # seconds
        
        # Initialize template manager for validation
        self.template_manager = TemplateManager()
        
        # Register custom validators
        register_custom_validators()
        
        # Load configuration
        self.load_config()
        self.init_web3()
        self.init_contracts()
    
    def get_project_root(self):
        """Get project root directory"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, '..', '..', '..')
    
    def load_config(self):
        """Load wallet and contract configuration"""
        try:
            project_root = self.get_project_root()
            
            # Load wallet
            wallet_path = os.path.join(project_root, 'tests', 'wallet.txt')
            with open(wallet_path, 'r') as f:
                lines = f.read().strip().split('\n')
                self.private_key = lines[0]
                self.account = lines[1]
            
            # Load contract addresses
            address_path = os.path.join(project_root, 'tests', 'test.address')
            with open(address_path, 'r') as f:
                for line in f:
                    if ':' in line:
                        name, address = line.strip().split(': ')
                        self.contract_addresses[name] = address
            
            logger.info(f"Loaded contract addresses: {self.contract_addresses}")
            
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            raise
    
    def load_contract_abi(self, contract_name, folder, sol_file=None):
        """Load contract ABI from artifacts"""
        try:
            project_root = self.get_project_root()
            if sol_file is None:
                sol_file = contract_name
            
            abi_path = os.path.join(
                project_root, 'artifacts', 'contracts', folder, 
                f'{sol_file}.sol', f'{contract_name}.json'
            )
            
            with open(abi_path, 'r') as f:
                contract_json = json.load(f)
                return contract_json['abi']
                
        except Exception as e:
            logger.error(f"Failed to load ABI for {contract_name}: {e}")
            raise
    
    def init_web3(self):
        """Initialize Web3 connection"""
        try:
            rpc_url = "https://1rpc.io/sepolia"
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            
            # Add PoA middleware for Sepolia
            self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            if not self.w3.is_connected():
                raise Exception("Failed to connect to Ethereum network")
            
            logger.info(f"Connected to Ethereum network, account: {self.account}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Web3: {e}")
            raise
    
    def init_contracts(self):
        """Initialize contract instances"""
        try:
            # Load Factory contract
            factory_abi = self.load_contract_abi('Factory', 'Factory', 'FactoryContract')
            self.factory_contract = self.w3.eth.contract(
                address=self.contract_addresses['FactoryContract'],
                abi=factory_abi
            )
            
            # Get EventManager address
            event_manager_address = self.factory_contract.functions.eventManager().call()
            
            # Load EventManager contract
            event_manager_abi = self.load_contract_abi('EventManager', 'Factory')
            self.event_manager_contract = self.w3.eth.contract(
                address=event_manager_address,
                abi=event_manager_abi
            )
            
            # Load Oracle contract
            oracle_abi = self.load_contract_abi('Oracle', 'Oracle', 'OracleContract')
            self.oracle_contract = self.w3.eth.contract(
                address=self.contract_addresses['OracleContract'],
                abi=oracle_abi
            )
            
            logger.info(f"Initialized contracts:")
            logger.info(f"  Factory: {self.factory_contract.address}")
            logger.info(f"  EventManager: {self.event_manager_contract.address}")
            logger.info(f"  Oracle: {self.oracle_contract.address}")
            
        except Exception as e:
            logger.error(f"Failed to initialize contracts: {e}")
            raise
    
    def make_api_request(self, method, endpoint, data=None):
        """Make HTTP API request to backend"""
        try:
            url = f"{self.api_base_url}{endpoint}"
            headers = {'Content-Type': 'application/json'}
            
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    logger.error(f"API error details: {error_detail}")
                except:
                    logger.error(f"API response text: {e.response.text}")
            return None
    
    def convert_bytes_to_hex(self, obj):
        """Recursively convert bytes objects to hex strings for JSON serialization"""
        if isinstance(obj, bytes):
            return obj.hex()
        elif isinstance(obj, list):
            return [self.convert_bytes_to_hex(item) for item in obj]
        elif isinstance(obj, dict):
            return {key: self.convert_bytes_to_hex(value) for key, value in obj.items()}
        else:
            return obj
    
    def save_event_to_api(self, event_data):
        """Save event data using API"""
        try:
            # Convert all bytes objects to hex strings
            clean_event_data = self.convert_bytes_to_hex(event_data)
            
            api_data = {
                'title': f"Prediction Event {clean_event_data['eventId']}",
                'description': f"Blockchain event created by {clean_event_data['creator']}",
                'category': 'weather',  # Required by events.js route validation
                'endDate': datetime.fromtimestamp(clean_event_data['endTime'], tz=timezone.utc).isoformat(),  # Required by events.js route
                'creator': clean_event_data['creator'],  # Required by events.js route
                'type': 'weather',  # Required field from EventSchema
                'deadline': datetime.fromtimestamp(clean_event_data['endTime'], tz=timezone.utc).isoformat(),  # Required field from EventSchema with Z suffix
                'source': 'blockchain',  # Required field from EventSchema
                'apiQueryParams': {
                    'templateId': clean_event_data['templateId'],
                    'params': clean_event_data['params'],
                    'createdTime': clean_event_data['createdTime']
                },  # Required field from EventSchema
                'eventId': clean_event_data['eventId'],
                'marketContractAddress': clean_event_data['marketContract']
            }
            
            result = self.make_api_request('POST', '/events', api_data)
            if result and result.get('success'):
                logger.info(f"Event {clean_event_data['eventId']} saved to database")
                return result['data']
            else:
                logger.error(f"Failed to save event {clean_event_data['eventId']}")
                return None
                
        except Exception as e:
            logger.error(f"Error saving event to API: {e}")
            return None
    
    def get_events_from_api(self, filters=None):
        """Get events from API"""
        try:
            endpoint = '/events'
            if filters:
                params = '&'.join([f"{k}={v}" for k, v in filters.items()])
                endpoint += f"?{params}"
            
            result = self.make_api_request('GET', endpoint)
            if result and result.get('success'):
                return result['data']
            return []
            
        except Exception as e:
            logger.error(f"Error getting events from API: {e}")
            return []
    
    def get_event_by_id(self, event_id):
        """Get a single event by eventId from API"""
        try:
            # Always use eventId query parameter to avoid MongoDB ObjectId issues
            events = self.get_events_from_api({'eventId': event_id})
            if events and len(events) > 0:
                return events[0]
            
            logger.warning(f"No event found with eventId={event_id}")
            return None
        except Exception as e:
            logger.error(f"Error getting event {event_id} from API: {e}")
            return None
    
    def update_event_resolution(self, event_id, result, tx_hash):
        """Update event resolution status via API"""
        try:
            # Find the event first
            events = self.get_events_from_api({'eventId': event_id})
            if not events:
                logger.error(f"Event {event_id} not found in database")
                return False
            
            event = events[0]
            update_data = {
                'status': 'resolved',
                'isResolved': True,
                'resolvedAt': datetime.now().isoformat(),
                'resolutionTxHash': tx_hash,
                'resolutionResult': result,
                'apiQueryParams': {
                    **event.get('apiQueryParams', {}),
                    'resolved': True,
                    'resolvedAt': datetime.now().isoformat(),
                    'resolutionTxHash': tx_hash,
                    'result': result
                }
            }
            
            result = self.make_api_request('PUT', f"/events/{event['_id']}", update_data)
            if result and result.get('success'):
                logger.info(f"Event {event_id} resolution updated")
                return True
            else:
                logger.error(f"Failed to update event {event_id} resolution")
                return False
                
        except Exception as e:
            logger.error(f"Error updating event resolution: {e}")
            return False
    
    def handle_prediction_event_created(self, event):
        """Handle PredictionEventCreated event"""
        try:
            event_id = event['args']['eventId']
            creator = event['args']['creator']
            market_contract = event['args']['marketContract']
            template_id = event['args']['templateId']
            
            logger.info(f"Processing PredictionEventCreated: eventId={event_id}")
            
            # Get event details from contract
            event_details = self.event_manager_contract.functions.getEvent(event_id).call()
            
            # Convert bytes objects to strings for JSON serialization
            params = event_details[2]
            if isinstance(params, bytes):
                params = params.hex()  # Convert bytes to hex string
            elif isinstance(params, list):
                # Handle list of bytes objects
                params = [p.hex() if isinstance(p, bytes) else p for p in params]
            
            event_data = {
                'eventId': event_id,
                'creator': creator,
                'marketContract': market_contract,
                'params': params,  # Now properly serializable
                'templateId': template_id,
                'createdTime': event_details[4],  # createdTime
                'endTime': event_details[5],  # endTime
                'isActive': event_details[6]  # isActive
            }
            
            # Save to database via API
            self.save_event_to_api(event_data)
            
        except Exception as e:
            logger.error(f"Error handling PredictionEventCreated: {e}")
    
    def check_new_events(self, from_block, to_block):
        """Check for new events in block range"""
        try:
            # Use getLogs instead of create_filter to avoid eth_newFilter RPC call
            events = self.event_manager_contract.events.PredictionEventCreated.get_logs(
                from_block=from_block,
                to_block=to_block
            )
            
            for event in events:
                self.handle_prediction_event_created(event)
                
        except Exception as e:
            logger.error(f"Failed to check new events: {e}")
    
    def check_expired_events(self):
        """Check for expired events and resolve them"""
        try:
            current_time = int(time.time())
            logger.info(f"Checking expired events at {current_time}")
            
            # Get all events (both active and inactive) to check for expired ones
            # that may have been marked as inactive but not yet resolved
            events = self.get_events_from_api({})
            logger.info(f"Found {len(events)} total events to check")
            
            for event in events:
                try:
                    # Check if event has expired
                    # Use 'deadline' field from API response
                    deadline_str = event.get('deadline') or event.get('endDate')
                    if not deadline_str:
                        logger.error(f"Event {event.get('_id')} missing deadline/endDate field")
                        continue
                    
                    end_date = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
                    end_timestamp = int(end_date.timestamp())
                    
                    event_id = event.get('eventId')
                    # Handle eventId being 0 (which is falsy in Python but valid)
                    if event_id is None:
                        # Try to extract eventId from title if it's "Prediction Event X"
                        title = event.get('title', '')
                        if title.startswith('Prediction Event '):
                            try:
                                event_id = int(title.split(' ')[-1])
                            except (ValueError, IndexError):
                                event_id = None
                    
                    logger.info(f"Event {event_id}: current_time={current_time}, end_timestamp={end_timestamp}, expired={current_time >= end_timestamp}")
                    
                    if current_time >= end_timestamp:
                        market_address = event.get('marketContractAddress')
                        
                        # Check if event has already been resolved
                        has_ended = event.get('hasEnded', False)
                        is_resolved = event.get('isResolved', False)
                        
                        # Debug: log event data
                        logger.info(f"Event {event_id} debug data: hasEnded={has_ended}, isResolved={is_resolved}, status={event.get('status')}")
                        
                        if event_id is not None and market_address and not is_resolved:
                            logger.info(f"Event {event_id} has expired and needs resolution, resolving market...")
                            self.resolve_market(market_address, event_id)
                        elif is_resolved:
                            logger.info(f"Event {event_id} has already been resolved, skipping")
                        else:
                            logger.error(f"Event {event_id} missing eventId or marketContractAddress")
                        
                except Exception as e:
                    logger.error(f"Error processing expired event {event.get('_id')}: {e}")
                    
        except Exception as e:
            logger.error(f"Error checking expired events: {e}")
    
    def resolve_market(self, market_address, event_id):
        """Resolve market by calling Oracle contract with actual API validation"""
        try:
            # Get event details from API to perform validation
            event_data = self.get_event_by_id(event_id)
            if not event_data:
                logger.error(f"Could not retrieve event data for event {event_id}")
                return False
            
            # Extract template information from apiQueryParams
            api_query_params = event_data.get('apiQueryParams', {})
            template_id = api_query_params.get('templateId')
            params_hex = api_query_params.get('params', '')
            
            if not template_id:
                logger.error(f"Event {event_id} missing template ID")
                return False
            
            # Decode parameters from hex
            try:
                if params_hex:
                    params_bytes = bytes.fromhex(params_hex)
                    params_str = params_bytes.decode('utf-8')
                    event_params = json.loads(params_str)
                else:
                    event_params = {}
            except Exception as e:
                logger.error(f"Failed to decode event parameters: {e}")
                event_params = {}
            
            # Get template configuration by ID
            template_data = self.template_manager.get_template_by_id(template_id)
            if not template_data:
                logger.error(f"Template with ID '{template_id}' not found")
                return False
            
            template_name = template_data.get('name', 'Unknown')
            
            # Extract validator configuration - handle both predefined and database templates
            if 'template_data' in template_data:
                # Predefined template with nested structure
                validator_config = template_data['template_data']
            else:
                # Database template with flat structure - extract only validator-relevant fields
                validator_config = {
                    'api_endpoint': template_data.get('api_endpoint'),
                    'api_method': template_data.get('api_method', 'GET'),
                    'parser_type': template_data.get('parser_type'),
                    'parser_value': template_data.get('parser_value'),
                    'parser_path': template_data.get('parser_path', []),
                    'question_format': template_data.get('question_format'),
                    'params_schema': template_data.get('params_schema')
                }
            
            # Perform actual API validation
            logger.info(f"Validating event {event_id} using template '{template_name}'")
            validation_result = validate_event_result(template_name, validator_config, event_params)
            
            if validation_result is None:
                logger.error(f"Validation failed for event {event_id}")
                # Use default resolution if validation fails
                result = False
            else:
                result = validation_result
                logger.info(f"Validation completed for event {event_id}: result={result}")
            
            # Convert addresses to checksum format
            market_address = self.w3.to_checksum_address(market_address)
            account = self.w3.to_checksum_address(self.account)
            
            # Build transaction
            nonce = self.w3.eth.get_transaction_count(account)
            
            transaction = self.oracle_contract.functions.resolveMarket(
                market_address,
                result
            ).build_transaction({
                'from': account,
                'nonce': nonce,
                'gas': 200000,
                'gasPrice': self.w3.to_wei('20', 'gwei')
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            if receipt.status == 1:
                logger.info(f"Market {market_address} resolved successfully with result={result}. Tx: {tx_hash.hex()}")
                # Update event status in database
                self.update_event_resolution(event_id, result, tx_hash.hex())
                return True
            else:
                logger.error(f"Market resolution failed. Tx: {tx_hash.hex()}")
                return False
                
        except Exception as e:
            logger.error(f"Error resolving market {market_address}: {e}")
            return False
    
    def start(self):
        """Start the Oracle service"""
        try:
            logger.info("Starting Oracle Service...")
            
            # Get current block as starting point
            self.last_processed_block = self.w3.eth.block_number
            logger.info(f"Starting from block: {self.last_processed_block}")
            
            self.running = True
            logger.info("Oracle Service started successfully")
            
            # Main monitoring loop
            while self.running:
                try:
                    # Get current block
                    current_block = self.w3.eth.block_number
                    
                    # Check for new events if there are new blocks
                    if current_block > self.last_processed_block:
                        self.check_new_events(self.last_processed_block + 1, current_block)
                        self.last_processed_block = current_block
                    
                    # Check for expired events
                    self.check_expired_events()
                    
                    # Wait before next iteration
                    time.sleep(self.poll_interval)
                    
                except KeyboardInterrupt:
                    logger.info("Received interrupt signal, stopping...")
                    break
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    time.sleep(5)
            
        except Exception as e:
            logger.error(f"Failed to start Oracle Service: {e}")
            raise
        finally:
            self.running = False
            logger.info("Oracle Service stopped")
    
    def stop(self):
        """Stop the Oracle service"""
        self.running = False
        logger.info("Oracle Service stop requested")

if __name__ == "__main__":
    try:
        # Initialize templates before starting Oracle service
        logger.info("Running initialization service...")
        from init_service import InitializationService
        
        init_service = InitializationService()
        init_success = init_service.run_initialization()
        
        if not init_success:
            logger.error("Initialization failed, but continuing with Oracle service...")
        
        # Start Oracle service
        oracle = OracleService()
        oracle.start()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Service failed: {e}")
        sys.exit(1)