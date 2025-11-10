#!/usr/bin/env python3
"""
Utility functions module
"""

import json
import os
import time
from datetime import datetime, timedelta
from web3 import Web3
from config import *

def load_wallet_info(wallet_file=WALLET_FILE):
    """Load wallet information"""
    try:
        with open(wallet_file, 'r') as f:
            lines = f.read().strip().split('\n')
            private_key = lines[0].strip()
            account_address = Web3.to_checksum_address(lines[1].strip())
        return private_key, account_address
    except FileNotFoundError:
        raise Exception(f"Wallet file not found: {wallet_file}")
    except IndexError:
        raise Exception(f"Wallet file format error: {wallet_file}")
    except ValueError as e:
        raise Exception(f"Invalid address format: {e}")

def load_contract_addresses(address_file=ADDRESS_FILE):
    """Load contract addresses"""
    try:
        contracts = {}
        with open(address_file, 'r') as f:
            for line in f:
                if ':' in line:
                    name, address = line.strip().split(': ')
                    contracts[name] = Web3.to_checksum_address(address.strip())
        return contracts
    except FileNotFoundError:
        raise Exception(f"Contract address file not found: {address_file}")
    except ValueError as e:
        raise Exception(f"Invalid contract address format: {e}")

def load_contract_abi(contract_name, folder=""):
    """Load contract ABI"""

    if contract_name in CONTRACT_MAPPINGS:
        mapping = CONTRACT_MAPPINGS[contract_name]
        folder = mapping["folder"]
        abi_name = mapping["abi_name"]
    else:
        abi_name = contract_name.replace("Contract", "")
    
    if folder:
        abi_path = os.path.join(BUILD_DIR, folder, f"{contract_name}.sol", f"{abi_name}.json")
    else:
        abi_path = os.path.join(BUILD_DIR, f"{contract_name}.sol", f"{abi_name}.json")
    
    try:
        with open(abi_path, 'r') as f:
            contract_json = json.load(f)
            return contract_json['abi']
    except FileNotFoundError:
        raise Exception(f"Contract ABI file not found: {abi_path}")
    except KeyError:
        raise Exception(f"ABI file format error: {abi_path}")

def format_address(address, length=TRUNCATE_ADDRESS_LENGTH):
    """Format address display"""
    if len(address) <= length * 2 + 2:  # 2 for '0x'
        return address
    return f"{address[:length+2]}...{address[-length:]}"

def format_time_remaining(end_time):
    """Format remaining time display"""
    if isinstance(end_time, str):
        end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
    
    now = datetime.now(end_time.tzinfo) if end_time.tzinfo else datetime.now()
    time_left = end_time - now
    
    if time_left.total_seconds() <= 0:
        return "Ended"
    
    days = time_left.days
    hours, remainder = divmod(time_left.seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    
    if days > 0:
        return f"{days}d {hours}h"
    elif hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"

def format_eth_amount(wei_amount):
    """Format ETH amount display"""
    eth_amount = Web3.from_wei(wei_amount, 'ether')
    return f"{eth_amount:.6f} ETH"

def validate_prediction(prediction):
    """Validate prediction option"""
    prediction = prediction.upper()
    if prediction not in PREDICTION_OPTIONS:
        raise ValueError(f"Invalid prediction option: {prediction}. Supported options: {', '.join(PREDICTION_OPTIONS)}")
    return prediction

def validate_duration(duration_hours):
    """Validate duration"""

    min_duration_hours = 1/60  # 1 minute
    if duration_hours < min_duration_hours:
        raise ValueError(f"Duration cannot be less than 1 minute")
    if duration_hours > MAX_DURATION_HOURS:
        raise ValueError(f"Duration cannot exceed {MAX_DURATION_HOURS} hours")
    return duration_hours

def validate_bet_amount(amount_tokens):
    """Validate bet amount"""
    if amount_tokens < MIN_BET_AMOUNT_ETH:
        raise ValueError(f"Bet amount cannot be less than {MIN_BET_AMOUNT_ETH} tokens")
    if amount_tokens > MAX_BET_AMOUNT_ETH:
        raise ValueError(f"Bet amount cannot exceed {MAX_BET_AMOUNT_ETH} tokens")
    return amount_tokens

def wait_for_transaction(w3, tx_hash, timeout=300):
    """Wait for transaction confirmation"""
    print(f"Waiting for transaction confirmation: {tx_hash.hex()}")
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            receipt = w3.eth.get_transaction_receipt(tx_hash)
            if receipt.status == 1:
                print(f"Transaction confirmed successfully (Block: {receipt.blockNumber})")
                return receipt
            else:
                print(f"Transaction failed")
                return None
        except:
            time.sleep(2)
            continue
    
    print(f"Transaction confirmation timeout")
    return None

def estimate_gas(w3, contract, function_name, *args, **kwargs):
    """Estimate gas fee"""
    try:
        func = getattr(contract.functions, function_name)(*args)
        gas_estimate = func.estimate_gas(kwargs)
        return int(gas_estimate * 1.2)  # Add 20% buffer
    except Exception as e:
        print(f"Gas estimation failed: {str(e)}")
        return DEFAULT_GAS_LIMIT

def check_network_connection(w3):
    """Check network connection"""
    try:
        latest_block = w3.eth.get_block('latest')
        chain_id = w3.eth.chain_id
        print(f"Connected to network (Chain ID: {chain_id})")
        print(f"Latest block: {latest_block.number}")
        return True
    except Exception as e:
        print(f"Network connection failed: {str(e)}")
        return False

def format_event_display(event, index=None):
    """Format event display with detailed information"""
    lines = []
    
    if index is not None:
        lines.append(f"{index}. Event ID: {event.get('eventId', 'N/A')}")
    else:
        lines.append(f"Event ID: {event.get('eventId', 'N/A')}")
    
    lines.append(f"   Title: {event.get('title', 'N/A')}")
    lines.append(f"   Description: {event.get('description', 'N/A')}")
    lines.append(f"   Type: {event.get('type', 'N/A')}")
    lines.append(f"   Source: {event.get('source', 'N/A')}")
    

    if 'creator' in event:
        lines.append(f"   Creator: {format_address(event.get('creator', 'N/A'))}")
    

    if 'deadline' in event:
        try:
            from datetime import datetime
            deadline = datetime.fromisoformat(event['deadline'].replace('Z', '+00:00'))
            time_left = format_time_remaining(deadline.isoformat())
            lines.append(f"   Deadline: {deadline.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            lines.append(f"   Time remaining: {time_left}")
        except:
            lines.append(f"   Deadline: {event['deadline']}")
    elif 'endDate' in event:
        time_left = format_time_remaining(event['endDate'])
        lines.append(f"   Time remaining: {time_left}")
    

    if 'marketContractAddress' in event:
        lines.append(f"   Market Contract: {format_address(event['marketContractAddress'])}")
    

    lines.append(f"   Status: {event.get('status', 'N/A')}")
    lines.append(f"   Active: {'Yes' if event.get('isActive', False) else 'No'}")
    lines.append(f"   Ended: {'Yes' if event.get('hasEnded', False) else 'No'}")
    

    if 'apiQueryParams' in event:
        api_params = event['apiQueryParams']
        if 'templateId' in api_params:
            template_id = api_params['templateId'][:16] + '...' if len(api_params['templateId']) > 16 else api_params['templateId']
            lines.append(f"   Template ID: {template_id}")
        if 'params' in api_params:
            try:
                import binascii
                import json
                params_hex = api_params['params']
                params_bytes = binascii.unhexlify(params_hex)
                params_json = json.loads(params_bytes.decode('utf-8'))
                lines.append(f"   Parameters: {params_json}")
            except:
                lines.append(f"   Parameters: [encoded]")
    
    if 'category' in event:
        lines.append(f"   Category: {event['category']}")
    

    if 'createdAt' in event:
        try:
            from datetime import datetime
            created = datetime.fromisoformat(event['createdAt'].replace('Z', '+00:00'))
            lines.append(f"   Created: {created.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        except:
            lines.append(f"   Created: {event['createdAt']}")
    
    return '\n'.join(lines)

def print_separator(char='-', length=50):
    """Print separator line"""
    print(char * length)

def print_success(message):
    """Print success message"""
    print(f"[SUCCESS] {message}")

def print_error(message):
    """Print error message"""
    print(f"[ERROR] {message}")

def print_warning(message):
    """Print warning message"""
    print(f"[WARNING] {message}")

def print_info(message):
    """Print info message"""
    print(f"[INFO] {message}")

def fetch_templates_from_backend():
    """Fetch available templates from backend"""
    try:
        import requests
        response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS.get('templates', '/api/templates')}")
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, dict) and result.get('success') and 'data' in result:
                return result['data']
            elif isinstance(result, list):
                return result
            else:
                print_warning("Unexpected response format from backend")
                return []
        else:
            print_warning(f"Failed to fetch templates: {response.status_code}")
        
            return []
    except Exception as e:
        print_warning(f"Failed to fetch templates: {str(e)}")
    
        return []

def get_template_by_id(template_id):
    """Get specific template by ID from backend"""
    try:
        import requests
        response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS.get('templates', '/api/templates')}/{template_id}")
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, dict) and result.get('success') and 'data' in result:
                return result['data']
            elif isinstance(result, dict):
                return result
            else:
                print_warning("Unexpected response format from backend")
                return None
        else:
            print_warning(f"Template not found: {template_id}")
            return None
    except Exception as e:
        print_warning(f"Failed to fetch template: {str(e)}")
    
        templates = []
        if templates:
            for template in templates:
            
                if (template.get('id') == template_id or 
                    template.get('_id') == template_id or 
                    template.get('template_id') == template_id):
                    return template
                
            
                template_name = template.get('name', '')
                if template_name == 'Weather Prediction' and template_id == 'weather_prediction':
                    return template
                elif template_name == 'Cryptocurrency Price' and template_id == 'crypto_price':
                    return template
                elif template_name.lower().replace(' ', '_') == template_id:
                    return template
        return None