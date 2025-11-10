#!/usr/bin/env python3
"""
Decentralized Prediction Market CLI Client
Supports user registration, creating prediction events, betting and redemption
"""

import json
import os
import sys
import time
import requests
from web3 import Web3
from eth_account import Account
import argparse
from datetime import datetime, timedelta


from config import *
from utils import *

class PredictionMarketClient:
    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(SEPOLIA_RPC))
        if not self.w3.is_connected():
            raise Exception("Cannot connect to Ethereum network")
        

        check_network_connection(self.w3)
        
        self.private_key, self.account_address = load_wallet_info()
        self.account = self.w3.eth.account.from_key(self.private_key)
        self.contracts = load_contract_addresses()
        self.contract_instances = {}
        
        print_success("Connected to Ethereum network")
        print(f"Current account: {format_address(self.account_address)}")
        balance = self.w3.from_wei(self.w3.eth.get_balance(self.account_address), 'ether')
        print(f"Balance: {balance:.4f} ETH")
    

    
    def get_contract_instance(self, contract_name, folder=""):
        """Get contract instance"""
        if contract_name in self.contract_instances:
            return self.contract_instances[contract_name]
        
        abi = load_contract_abi(contract_name, folder)
        address = self.contracts.get(contract_name)
        
        if not address:
            raise Exception(f"Contract address not found: {contract_name}")
        
        contract = self.w3.eth.contract(address=address, abi=abi)
        self.contract_instances[contract_name] = contract
        return contract
    
    def send_transaction(self, contract, function_name, *args, gas_limit=None, **kwargs):
        """Send transaction"""
        try:
            func = getattr(contract.functions, function_name)(*args)
    
            if gas_limit is None:
                gas_limit = estimate_gas(self.w3, contract, function_name, *args, **kwargs)
            
    
            txn_params = {
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': gas_limit,
                'gasPrice': self.w3.to_wei(GAS_PRICE_GWEI, 'gwei')
            }
            
    
            if 'value' in kwargs:
                txn_params['value'] = kwargs['value']
            
            txn = func.build_transaction(txn_params)
            
    
            signed = self.account.sign_transaction(txn)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
            
            print(f"Transaction sent: {tx_hash.hex()}")
            
    
            receipt = wait_for_transaction(self.w3, tx_hash)
            return receipt
                
        except Exception as e:
            print_error(f"Transaction failed: {str(e)}")
            return None
    
    def register_user(self, nickname=None):
        """Register user"""
        print("\n=== User Registration ===")
        print_separator()
        
        user_data = {
            "address": self.account_address,
            "nickname": nickname or f"User_{self.account_address[:8]}"
        }
        
        try:
            response = requests.post(f"{BACKEND_URL}{API_ENDPOINTS['users']}", json=user_data)
            
            if response.status_code == 201:
                print_success("User registration successful!")
                print(f"Nickname: {user_data['nickname']}")
                print(f"Address: {format_address(user_data['address'])}")
                return True
            elif response.status_code == 409:
                print_info("User already exists")
                return True
            else:
                print_error(f"Registration failed: {response.json().get('error', 'Unknown error')}")
                return False
                
        except requests.exceptions.ConnectionError:
            print_error(f"Cannot connect to backend service ({BACKEND_URL})")
            print_info("Please ensure backend service is running")
            return False
        except Exception as e:
            print_error(f"Registration failed: {str(e)}")
            return False
    
    def _get_user_choice(self, prompt, max_choice, items=None, allow_quit=True):
        """Generic user choice input handler"""
        while True:
            try:
                quit_text = " or 'q' to quit" if allow_quit else ""
                choice = input(f"\n{prompt} (1-{max_choice}){quit_text}: ").strip()
                
                if allow_quit and choice.lower() == 'q':
                    return None
                
                choice_num = int(choice)
                if 1 <= choice_num <= max_choice:
                    return items[choice_num - 1] if items else choice_num
                else:
                    print_error(f"Please enter a number between 1 and {max_choice}")
            except ValueError:
                print_error("Please enter a valid number" + (" or 'q' to quit" if allow_quit else ""))
            except KeyboardInterrupt:
                print("\nOperation cancelled")
                return None
    
    def _get_user_confirmation(self, prompt="Confirm", allow_cancel=True):
        """Generic user confirmation input handler"""
        while True:
            try:
                cancel_text = " or 'c' to cancel" if allow_cancel else ""
                confirm = input(f"\n{prompt}? (y/n){cancel_text}: ").strip().lower()
                
                if confirm in ['y', 'yes']:
                    return True
                elif confirm in ['n', 'no']:
                    return False
                elif allow_cancel and confirm in ['c', 'cancel']:
                    return None
                else:
                    print_error("Please enter 'y' or 'n'" + (" or 'c' to cancel" if allow_cancel else ""))
            except KeyboardInterrupt:
                print("\nOperation cancelled")
                return None
    
    def select_active_event(self):
        """Let user select from active events"""
        events = self.list_active_events()
        if not events:
            print_error("No active events available for betting")
            return None
        
        return self._get_user_choice("Select event", len(events), events)
    
    def get_event_by_id(self, event_id):
        """Get event details by ID from backend"""
        try:
            response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS['events']}")
            if response.status_code == 200:
                events = response.json().get('data', [])
                for event in events:
                    if event.get('eventId') == event_id:
                        return event
            return None
        except Exception as e:
            print_error(f"Failed to get event details: {str(e)}")
            return None
    
    def select_prediction(self):
        """Let user select YES or NO prediction"""
        print("\nSelect your prediction:")
        print("1. YES")
        print("2. NO")
        
        choice = self._get_user_choice("Enter choice", 2)
        if choice is None:
            return None
        return "YES" if choice == 1 else "NO"
    
    def get_bet_amount(self, market_address=None):
        """Get bet amount from user"""

        base_token_balance = self.get_base_token_balance(market_address)
        if base_token_balance is None:
            print_error("Failed to get base token balance")
            return None
            
        balance_tokens = self.w3.from_wei(base_token_balance, 'ether')
        print(f"\nYour base token balance: {balance_tokens:.6f} tokens")
        print(f"Min bet: {MIN_BET_AMOUNT_ETH} tokens")
        print(f"Max bet: {MAX_BET_AMOUNT_ETH} tokens")
        
        while True:
            try:
                amount_str = input("Enter bet amount (tokens) or 'q' to quit: ").strip()
                if amount_str.lower() == 'q':
                    return None
                
                amount_tokens = float(amount_str)
                validate_bet_amount(amount_tokens)
                
                if balance_tokens < amount_tokens:
                    print_error(f"Insufficient base token balance. Current balance: {balance_tokens:.6f} tokens")
                    print_info("You need to mint some base tokens first or get them from the market creator.")
                    continue
                
                return amount_tokens
            except ValueError as e:
                print_error(f"Invalid amount: {str(e)}")
            except KeyboardInterrupt:
                print("\nOperation cancelled")
                return None
    
    def get_base_token_balance(self, market_address=None):
        """Get user's base token balance"""
        try:
    
            if market_address:
                market_abi = load_contract_abi("MarketContract", "Market")
                market_contract = self.w3.eth.contract(address=market_address, abi=market_abi)
                base_token_address = market_contract.functions.baseToken().call()
            else:
        
                contracts = load_contract_addresses()
                base_token_address = contracts.get('PredictionToken')
                if not base_token_address:
                    print_error("Base token address not found in contract addresses")
                    return None
            
    
            token_abi = load_contract_abi("PredictionToken", "Market")
            base_token_contract = self.w3.eth.contract(address=base_token_address, abi=token_abi)
            
    
            balance = base_token_contract.functions.balanceOf(self.account_address).call()
            return balance
            
        except Exception as e:
            print_error(f"Failed to get base token balance: {str(e)}")
            return None
    
    def _get_contract_by_address(self, address, contract_name, folder=""):
        """Generic function to get contract instance by address"""
        abi = load_contract_abi(contract_name, folder)
        return self.w3.eth.contract(address=address, abi=abi)
    
    def execute_bet(self, market_address, prediction, amount_eth):
        """Execute the actual bet transaction"""
        try:
            print(f"\nExecuting bet...")
            
    
            market_contract = self._get_contract_by_address(market_address, "MarketContract", "Market")
            
    
            base_token_address = market_contract.functions.baseToken().call()
            print(f"Base token address: {format_address(base_token_address)}")
            
    
            base_token_contract = self._get_contract_by_address(base_token_address, "PredictionToken", "Market")
            
    
            amount_wei = self.w3.to_wei(amount_eth, 'ether')
            
    
            user_balance = base_token_contract.functions.balanceOf(self.account_address).call()
            print(f"Your base token balance: {self.w3.from_wei(user_balance, 'ether'):.6f} tokens")
            
            if user_balance < amount_wei:
                print_error(f"Insufficient base token balance. You need {amount_eth} tokens but only have {self.w3.from_wei(user_balance, 'ether'):.6f}")
                print_info("You need to mint some base tokens first or get them from the market creator.")
                return False
            
    
            print("Step 1: Approving market contract to spend base tokens...")
            approve_receipt = self.send_transaction(
                base_token_contract,
                'approve',
                market_address,
                amount_wei,
                gas_limit=100000
            )
            
            if not approve_receipt:
                print_error("Failed to approve market contract")
                return False
            
            print_success(f"Approval successful! Tx: {approve_receipt.transactionHash.hex()}")
            
    
            is_yes = prediction == "YES"
            print(f"Step 2: Buying {prediction} tokens...")
            
            buy_receipt = self.send_transaction(
                market_contract,
                'buyTokens',
                is_yes,
                amount_wei,
                gas_limit=300000
            )
            
            if not buy_receipt:
                print_error("Failed to buy tokens")
                return False
            
            print_success(f"Bet placed successfully!")
            print(f"Transaction Hash: {buy_receipt.transactionHash.hex()}")
            print(f"Prediction: {prediction}")
            print(f"Amount: {amount_eth} tokens")
            print(f"Market: {format_address(market_address)}")
            
    
            if is_yes:
                yes_token_address = market_contract.functions.yesToken().call()
                yes_token_contract = self._get_contract_by_address(yes_token_address, "PredictionToken", "Market")
                yes_balance = yes_token_contract.functions.balanceOf(self.account_address).call()
                print(f"Your YES token balance: {self.w3.from_wei(yes_balance, 'ether'):.6f}")
            else:
                no_token_address = market_contract.functions.noToken().call()
                no_token_contract = self._get_contract_by_address(no_token_address, "PredictionToken", "Market")
                no_balance = no_token_contract.functions.balanceOf(self.account_address).call()
                print(f"Your NO token balance: {self.w3.from_wei(no_balance, 'ether'):.6f}")
            
            return True
            
        except Exception as e:
            print_error(f"Failed to execute bet: {str(e)}")
            return False
    
    def create_prediction_event_with_params(self, question, duration_seconds, template_id, template_params):
        """Create prediction event with direct template parameters"""
        return self.create_prediction_event(question, duration_seconds, template_id, template_params)
    
    def create_prediction_event(self, question, duration_seconds, template_id=None, template_params=None):
        """Create prediction event"""
        print("\n=== Create Prediction Event ===")
        print_separator()
        
        try:
    
            validate_duration(duration_seconds / 3600)  # validate_duration expects hours
            
    
            template_data = None
            if template_id:
                template_data = get_template_by_id(template_id)
                if template_data:
                    print_info(f"Using template: {template_data.get('name', 'Unknown')}")
                    print_info(f"Description: {template_data.get('description', 'No description')}")
                    
            
                    min_duration_seconds = template_data.get('min_duration', 3600)
                    max_duration_seconds = template_data.get('max_duration', 604800)
                    
                    if duration_seconds < min_duration_seconds or duration_seconds > max_duration_seconds:
                        min_display = self._format_duration_for_display(min_duration_seconds)
                        max_display = self._format_duration_for_display(max_duration_seconds)
                        print_error(f"Duration must be between {min_display} and {max_display} for this template")
                        return None
                    
            
                    if template_params is None:
                        template_params = self.collect_template_parameters(template_data)
                        if template_params is None:  # User cancelled
                            print_info("Event creation cancelled")
                            return None
                else:
                    print_warning(f"Template {template_id} not found, using default")
                    template_id = None  # Reset to use default
            
    
            factory = self.get_contract_instance("FactoryContract", "Factory")
            
    
            if template_id:
                template_id_bytes = bytes.fromhex(template_id)
            else:
        
                template_id_bytes = b'\x00' * 32
            
    
            duration_seconds = int(duration_seconds)
            
    
            params = b''  # Default empty parameters
            if template_params:
        
                import json
                params = json.dumps(template_params).encode('utf-8')
            
            print(f"Question: {question}")
            print(f"Duration: {duration_seconds / 3600:.2f} hours")
            print(f"Template ID: {template_id_bytes.hex()}")
            if template_params:
                print(f"Template Parameters: {template_params}")
            
    
            receipt = self.send_transaction(
                factory, 
                'addPredictionEvent',
                question,
                template_id_bytes,
                duration_seconds,
                params,
                gas_limit=HIGH_GAS_LIMIT
            )
            
            if receipt:
        
                event_id = None
                for log in receipt.logs:
                    try:
                        factory = self.get_contract_instance("FactoryContract", "Factory")
                        event_manager_address = factory.functions.eventManager().call()
                        
                        event_manager = self._get_contract_by_address(event_manager_address, "EventManager", "Factory")
                        
                        decoded_log = event_manager.events.PredictionEventCreated().process_log(log)
                        print(f"Log: {decoded_log}")
                        event_id = decoded_log['args']['eventId']
                        break
                    except Exception as e:
                        print(f"Failed to parse log: {e}")
                        continue
                
                if event_id is None:
                    try:
                        factory = self.get_contract_instance("FactoryContract", "Factory")
                        event_manager_address = factory.functions.eventManager().call()
                        
                        event_manager = self._get_contract_by_address(event_manager_address, "EventManager", "Factory")

                        
                        event_id = event_manager.functions.eventCounter().call() - 1
                
                        if event_id < 0:
                            event_id = "Unknown"
                    except Exception as e:
                        print(f"Failed to parse event ID: {e}")
                        event_id = "Unknown"
                
                print_success("Prediction event created successfully!")
                print(f"Event ID: {event_id}")
                print(f"Transaction Hash: {receipt.transactionHash.hex()}")
                
                return event_id
            else:
                return None
                
        except ValueError as e:
            print_error(f"Parameter validation failed: {str(e)}")
            return None
        except Exception as e:
            print_error(f"Failed to create prediction event: {str(e)}")
            return None
    
    def collect_template_parameters(self, template_data):
        """Collect template parameters from user input"""
        template_params = {}
        

        template_info = template_data.get('template_data', {})
        params_schema = template_info.get('params_schema', {}) or template_data.get('params_schema', {})
        

        
        print("\n=== Template Parameters ===")
        print_separator()
        print(f"Template: {template_data.get('name', 'Unknown')}")
        print(f"Description: {template_data.get('description', 'No description')}")
        print("\nPlease provide the following parameters:")
        
        for param_name, param_info in params_schema.items():
    
            if param_name == 'prediction_type_text':
                continue
                
            param_type = param_info.get('type', 'string')
            required = param_info.get('required', False)
            description = param_info.get('description', 'No description')
            
            print(f"\n{param_name}:")
            print(f"  Type: {param_type}")
            print(f"  Required: {'Yes' if required else 'No'}")
            print(f"  Description: {description}")
            
            while True:
                try:
                    user_input = input(f"Enter {param_name}: ").strip()
                    
            
                    if required and not user_input:
                        print_error("This parameter is required")
                        continue
                    
            
                    if not required and not user_input:
                        break
                    
            
                    if param_type == 'string':
                        template_params[param_name] = user_input
                    elif param_type == 'number':
                        template_params[param_name] = float(user_input)
                    elif param_type == 'integer':
                        template_params[param_name] = int(user_input)
                    elif param_type == 'boolean':
                        template_params[param_name] = user_input.lower() in ['true', 'yes', '1', 'y']
                    else:
                        template_params[param_name] = user_input
                    
                    break
                    
                except ValueError as e:
                    print_error(f"Invalid input for {param_type}: {str(e)}")
                except KeyboardInterrupt:
                    print("\nOperation cancelled by user")
                    return None
        

        if 'prediction_type' in template_params and 'prediction_type_text' in params_schema:
            prediction_type = template_params.get('prediction_type', '').lower()
            if prediction_type == 'exact':
                template_params['prediction_type_text'] = 'reach'
            else:
                template_params['prediction_type_text'] = prediction_type
            print(f"\n[AUTO] Generated prediction_type_text: {template_params['prediction_type_text']}")
        
        print("\n=== Parameter Summary ===")
        print_separator()
        for param_name, param_value in template_params.items():
            print(f"{param_name}: {param_value}")
        

        confirmation = self._get_user_confirmation("Confirm these parameters", allow_cancel=False)
        if confirmation:
            return template_params
        else:
            print_info("Parameter collection cancelled")
            return None
    
    def create_prediction_event_interactive(self, question=None, duration_seconds=None, template_id=None):
        """Create prediction event with interactive template parameter collection"""
        print("\n=== Interactive Prediction Event Creation ===")
        print_separator()
        
        try:
    
            if template_id is None:
                use_template = input("Do you want to use a template? (y/n): ").strip().lower()
                if use_template in ['y', 'yes']:
                    template_id = self.select_template()
                    if template_id is None:
                        print_info("No template selected, creating event without template")
                
                        if question is None:
                            question = input("Enter prediction question: ").strip()
                            if not question:
                                print_error("Question cannot be empty")
                                return None
                
                        if duration_seconds is None:
                            duration_seconds = self.get_duration_input()
                            if duration_seconds is None:
                                return None
                        return self.create_prediction_event(question, duration_seconds)
                else:
                    print_info("No template selected, creating event without template")
            
                    if question is None:
                        question = input("Enter prediction question: ").strip()
                        if not question:
                            print_error("Question cannot be empty")
                            return None
            
                    if duration_seconds is None:
                        duration_seconds = self.get_duration_input()
                        if duration_seconds is None:
                            return None
                    return self.create_prediction_event(question, duration_seconds)
            
    
            template_data = get_template_by_id(template_id)
            if not template_data:
                print_error(f"Template {template_id} not found")
                return None
            
    
            question, template_params = self.generate_question_from_template(template_data)
            if question is None:
                print_info("Question generation cancelled")
                return None
            
    
            if duration_seconds is None:
                duration_seconds = self.get_duration_input(template_data)
                if duration_seconds is None:
                    return None
            
    
            return self.create_prediction_event(question, duration_seconds, template_id, template_params)
            
        except Exception as e:
            print_error(f"Failed to create interactive prediction event: {str(e)}")
            return None
    
    def get_duration_input(self, template_data=None):
        """Get duration input from user with template constraints"""
        min_seconds = MIN_DURATION_HOURS * 3600  # Default minimum in seconds
        max_seconds = MAX_DURATION_HOURS * 3600  # Default maximum in seconds
        
        if template_data:
            min_seconds = template_data.get('min_duration', 3600)
            max_seconds = template_data.get('max_duration', 604800)
        

        min_display = self._format_duration_for_display(min_seconds)
        max_display = self._format_duration_for_display(max_seconds)
        
        while True:
            try:
                print(f"Duration range: {min_display} to {max_display}")
                duration_input = input("Enter duration (e.g., '30m', '2h', '1d'): ").strip()
                
        
                duration_seconds = self._parse_duration_input(duration_input)
                
                if duration_seconds < min_seconds or duration_seconds > max_seconds:
                    print_error(f"Duration must be between {min_display} and {max_display}")
                    continue
                
        
                return duration_seconds
            except ValueError as e:
                print_error(f"Invalid duration format: {str(e)}")
                print_info("Use format like: 30m (minutes), 2h (hours), 1d (days)")
            except KeyboardInterrupt:
                print("\nOperation cancelled")
                return None
    
    def _format_duration_for_display(self, seconds):
        """Format duration in seconds to user-friendly display"""
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes}m"
        elif seconds < 86400:
            hours = seconds // 3600
            return f"{hours}h"
        else:
            days = seconds // 86400
            return f"{days}d"
    
    def _parse_duration_input(self, duration_str):
        """Parse duration string like '30m', '2h', '1d' to seconds"""
        duration_str = duration_str.lower().strip()
        
        if not duration_str:
            raise ValueError("Duration cannot be empty")
        

        import re
        match = re.match(r'^(\d+(?:\.\d+)?)([smhd]?)$', duration_str)
        
        if not match:
            raise ValueError("Invalid format. Use number followed by s/m/h/d (e.g., 30m, 2h)")
        
        value = float(match.group(1))
        unit = match.group(2) or 'h'  # Default to hours if no unit specified
        

        if unit == 's':
            return int(value)
        elif unit == 'm':
            return int(value * 60)
        elif unit == 'h':
            return int(value * 3600)
        elif unit == 'd':
            return int(value * 86400)
        else:
            raise ValueError(f"Unknown unit: {unit}")

    def generate_question_from_template(self, template_data):
        """Generate question from template with user parameters"""
        print("\n=== Template Question Generation ===")
        print_separator()
        
        template_name = template_data.get('name', 'Unknown')

        template_info = template_data.get('template_data', {})
        question_format = template_info.get('question_format', '') or template_data.get('question_format', '')
        params_schema = template_info.get('params_schema', {}) or template_data.get('params_schema', {})
        
        print(f"Template: {template_name}")
        print(f"Description: {template_data.get('description', 'No description')}")
        
        if not question_format:
            print_error("Template does not have a question format")
            return None, None
        
        print(f"\nQuestion format: {question_format}")
        

        template_params = self.collect_template_parameters(template_data)
        if template_params is None:
            return None, None
        

        try:
            question = question_format.format(**template_params)
            print(f"\nGenerated question: {question}")
            
    
            confirmation = self._get_user_confirmation("Use this question", allow_cancel=False)
            if confirmation:
                return question, template_params
            else:
                return None, None
                    
        except KeyError as e:
            print_error(f"Missing parameter in question format: {e}")
            return None, None
        except Exception as e:
            print_error(f"Failed to generate question: {str(e)}")
            return None, None
    
    def select_template(self):
        """Allow user to select a template from available templates"""
        print("\n=== Template Selection ===")
        print_separator()
        

        templates = fetch_templates_from_backend()
        
        if not templates:
            print_error("No templates available")
            return None
        
        print("Available templates:")
        print()
        

        for i, template in enumerate(templates, 1):
            name = template.get('name', 'Unknown')
            description = template.get('description', 'No description')
            min_duration = template.get('min_duration', 3600)
            max_duration = template.get('max_duration', 604800)
            param_count = template.get('param_count', 0)
            
    
            min_display = self._format_duration_for_display(min_duration)
            max_display = self._format_duration_for_display(max_duration)
            
            print(f"{i}. {name}")
            print(f"   Description: {description}")
            print(f"   Duration: {min_display} to {max_display}")
            print(f"   Parameters: {param_count}")
            print()
        

        selected_template = self._get_user_choice("Select template", len(templates), templates)
        if selected_template is None:
            return None
        

        template_id = selected_template.get('templateId')
        
        if not template_id:
    
            template_name = selected_template.get('name', 'unknown')
            if template_name == 'Weather Prediction':
                template_id = '0001'
            elif template_name == 'Cryptocurrency Price':
                template_id = '0002'
            else:
                template_id = '0001'  # Default to weather template
        
        print_success(f"Selected template: {selected_template.get('name', 'Unknown')}")
        print_info(f"Template ID: {template_id}")
        return template_id
     
    def list_active_events(self):
        """List active prediction events"""
        print("\n=== Active Prediction Events ===")
        print_separator()
        
        try:
            response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS['events']}", 
                                  params={"active": "true", "limit": MAX_EVENTS_DISPLAY})
            
            if response.status_code == 200:
                events = response.json().get('data', [])
                
                if not events:
                    print("No active prediction events")
                    return []
                
                print(f"\nFound {len(events)} active events:\n")
                
                for i, event in enumerate(events, 1):
                    print(format_event_display(event, i))
                    print()
                
                return events
            else:
                print_error(f"Failed to get event list: {response.json().get('error', 'Unknown error')}")
                return []
                
        except Exception as e:
            print_error(f"Failed to get event list: {str(e)}")
            return []
    
    def place_bet(self, event_id=None, prediction=None, amount_eth=None):
        """Place bet on prediction event - interactive version"""
        print(f"\n=== Place Bet ===")
        print_separator()
        
        try:
    
            if event_id is None:
                selected_event = self.select_active_event()
                if not selected_event:
                    return False
                event_id = selected_event['eventId']
                market_address = selected_event.get('marketContractAddress')
            else:
        
                selected_event = self.get_event_by_id(event_id)
                if not selected_event:
                    print_error(f"Event {event_id} not found")
                    return False
                market_address = selected_event.get('marketContractAddress')
            
            if not market_address:
                print_error("Market contract address not found for this event")
                return False
            
            print(f"\nSelected Event: {selected_event.get('title', 'Unknown')}")
            print(f"Event ID: {event_id}")
            print(f"Market Address: {format_address(market_address)}")
            
    
            if prediction is None:
                prediction = self.select_prediction()
                if not prediction:
                    return False
            else:
                prediction = validate_prediction(prediction)
            
    
            if amount_eth is None:
                amount_eth = self.get_bet_amount(market_address)
                if amount_eth is None:
                    return False
            else:
                validate_bet_amount(amount_eth)
            
            print(f"\nBet Details:")
            print(f"Event: {selected_event.get('title', 'Unknown')}")
            print(f"Prediction: {prediction}")
            print(f"Amount: {amount_eth}")
            
    
            confirm = input("\nConfirm bet? (y/n): ").strip().lower()
            if confirm not in ['y', 'yes']:
                print("Bet cancelled")
                return False
            
    
            return self.execute_bet(market_address, prediction, amount_eth)
            
        except ValueError as e:
            print_error(f"Parameter validation failed: {str(e)}")
            return False
        except Exception as e:
            print_error(f"Betting failed: {str(e)}")
            return False
    
    def get_user_participated_events(self):
        """Get events that user has participated in by checking on-chain bet events"""
        try:
    
            response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS['events']}")
            if response.status_code != 200:
                print_error("Failed to fetch events from backend")
                return []
            
            all_events = response.json().get('data', [])
            user_events = []
            
    
            for event in all_events:
                try:
                    market_address = event.get('marketContractAddress')
                    if not market_address:
                        continue
                    
            
                    market_contract = self._get_contract_by_address(market_address, "MarketContract", "Market")
                    
            
                    yes_token_address = market_contract.functions.yesToken().call()
                    no_token_address = market_contract.functions.noToken().call()
                    
            
                    yes_token_contract = self._get_contract_by_address(yes_token_address, "PredictionToken", "Market")
                    yes_balance = yes_token_contract.functions.balanceOf(self.account_address).call()
                    
            
                    no_token_contract = self._get_contract_by_address(no_token_address, "PredictionToken", "Market")
                    no_balance = no_token_contract.functions.balanceOf(self.account_address).call()
                    
            
                    if yes_balance > 0 or no_balance > 0:
                        user_events.append(event)
                        
                except Exception as e:
                    print_warning(f"Error checking participation for event {event.get('eventId', 'unknown')}: {str(e)}")
                    continue
            
            return user_events
            
        except Exception as e:
            print_error(f"Failed to get user participated events: {str(e)}")
            return []
    
    def get_finished_events(self, user_events):
        """Filter events that have finished"""
        finished_events = []
        from datetime import timezone
        current_time = datetime.now(timezone.utc)
        
        for event in user_events:
            try:
        
                created_at = datetime.fromisoformat(event['createdAt'].replace('Z', '+00:00'))
                duration_seconds = event.get('durationSeconds', 0)
                end_time = created_at + timedelta(seconds=duration_seconds)
                
                if current_time > end_time:
                    finished_events.append(event)
            except Exception as e:
                print_warning(f"Error parsing event {event.get('eventId', 'unknown')}: {str(e)}")
                continue
        
        return finished_events
    
    def select_finished_event(self):
        """Let user select from their finished events"""
        print("\n=== Your Finished Events ===")
        print_separator()
        

        user_events = self.get_user_participated_events()
        if not user_events:
            print("You haven't participated in any events yet.")
            return None
        

        finished_events = self.get_finished_events(user_events)
        if not finished_events:
            print("You don't have any finished events to redeem from.")
            return None
        
        print(f"Found {len(finished_events)} finished events you participated in:\n")
        
        for i, event in enumerate(finished_events, 1):
            title = event.get('title', event.get('question', 'Unknown Event'))
            print(f"{i}. {title}")
            print(f"   Event ID: {event['eventId']}")
            
    
            try:
                created_at = datetime.fromisoformat(event['createdAt'].replace('Z', '+00:00'))
                duration_seconds = event.get('durationSeconds', 0)
                end_time = created_at + timedelta(seconds=duration_seconds)
                print(f"   Ended: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            except:
                print(f"   Ended: Unknown")
            
    
            if 'settlementStatus' in event:
                print(f"   Status: {event['settlementStatus']}")
            
            print()
        
        selected_event = self._get_user_choice("Please select an event", len(finished_events), finished_events)
        if selected_event is None:
            return None
        return selected_event['eventId']
    
    def redeem_winnings(self, event_id=None):
        """Redeem winnings - interactive if no event_id provided"""
        if event_id is None:
            event_id = self.select_finished_event()
            if event_id is None:
                return False
        
        print(f"\n=== Redeem Winnings ===")
        print_separator()
        print(f"Event ID: {event_id}")
        
        try:
    
            event = self.get_event_by_id(event_id)
            if not event:
                print_error(f"Event {event_id} not found")
                return False
            
            market_address = event.get('marketContractAddress')
            if not market_address:
                print_error(f"Market contract address not found for event {event_id}")
                return False
            
            print(f"Market Address: {market_address}")
            
    
            settlement = self.get_contract_instance("SettlementContract", "Settlement")
            
            print(f"Redeeming winnings for event {event_id}...")
            
    
            receipt = self.send_transaction(
                settlement,
                'redeemTokens',
                market_address,
                gas_limit=500000
            )
            
            if receipt:
                print_success("Redemption successful!")
                print(f"Transaction Hash: {receipt.transactionHash.hex()}")
                return True
            else:
                return False
                
        except Exception as e:
            print_error(f"Redemption failed: {str(e)}")
            return False
    
    def show_user_info(self):
        """Show user information"""
        print("\n=== User Information ===")
        print_separator()
        
        try:
    
            balance = self.w3.eth.get_balance(self.account_address)
            balance_eth = self.w3.from_wei(balance, 'ether')
            
            print(f"Address: {format_address(self.account_address)}")
            print(f"Balance: {balance_eth:.6f} ETH")
            
    
            response = requests.get(f"{BACKEND_URL}{API_ENDPOINTS['users']}/{self.account_address}")
            
            if response.status_code == 200:
                user = response.json().get('data')
                print(f"Nickname: {user.get('nickname', 'N/A')}")
                print(f"Registered At: {user.get('registeredAt', 'N/A')}")
            else:
                print_warning("User not registered in backend or failed to get information")
                
        except Exception as e:
            print_error(f"Failed to get user information: {str(e)}")
    
    def list_templates(self):
        """List available templates from backend with detailed information"""
        print("\n=== Available Templates ===")
        print_separator()
        
        try:
            templates = fetch_templates_from_backend()
            
            if not templates:
                print("No templates available")
                return []
            
            print(f"\nFound {len(templates)} templates:\n")
            
            for i, template in enumerate(templates, 1):
                print(f"{i}. {template.get('name', 'Unknown')}")
                
        
                template_id = template.get('templateId', 'N/A')
                if len(template_id) > 32:
                    template_id = template_id[:16] + '...' + template_id[-16:]
                print(f"   ID: {template_id}")
                
                print(f"   Description: {template.get('description', 'No description')}")
                
        
                if 'api_endpoint' in template:
                    print(f"   API Endpoint: {template['api_endpoint']}")
                if 'api_method' in template:
                    print(f"   API Method: {template['api_method']}")
                
        
                if 'parser_type' in template:
                    print(f"   Parser Type: {template['parser_type']}")
                if 'parser_value' in template:
                    print(f"   Parser Value: {template['parser_value']}")
                if 'parser_path' in template:
                    parser_path = ' -> '.join(str(p) for p in template['parser_path'])
                    print(f"   Parser Path: {parser_path}")
                
        
                if 'question_format' in template:
                    print(f"   Question Format: {template['question_format']}")
                
        
                if 'params_schema' in template:
                    params = template['params_schema']
                    if params:
                        param_names = list(params.keys())
                        required_params = [name for name, info in params.items() if info.get('required', False)]
                        print(f"   Parameters: {', '.join(param_names)} (Required: {', '.join(required_params) if required_params else 'None'})")
                        
                
                        for param_name, param_info in params.items():
                            param_type = param_info.get('type', 'unknown')
                            param_desc = param_info.get('description', 'No description')
                            required = ' (Required)' if param_info.get('required', False) else ' (Optional)'
                            print(f"     - {param_name}: {param_type}{required} - {param_desc}")
                    else:
                        print(f"   Parameters: None")
                
        
                if 'defaultDuration' in template:
                    print(f"   Default Duration: {template['defaultDuration']} hours")
                
        
                if 'createdAt' in template:
                    try:
                        from datetime import datetime
                        created = datetime.fromisoformat(template['createdAt'].replace('Z', '+00:00'))
                        print(f"   Created: {created.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                    except:
                        print(f"   Created: {template['createdAt']}")
                
                if 'updatedAt' in template:
                    try:
                        from datetime import datetime
                        updated = datetime.fromisoformat(template['updatedAt'].replace('Z', '+00:00'))
                        print(f"   Updated: {updated.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                    except:
                        print(f"   Updated: {template['updatedAt']}")
                
                print()
            
            return templates
            
        except Exception as e:
            print_error(f"Failed to get templates: {str(e)}")
            return []

def main():
    parser = argparse.ArgumentParser(description='Decentralized Prediction Market CLI Client')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    
    register_parser = subparsers.add_parser('register', help='Register user')
    register_parser.add_argument('--nickname', help='User nickname')
    
    
    create_parser = subparsers.add_parser('create', help='Create prediction event')
    create_parser.add_argument('question', nargs='?', help='Prediction question (optional with -i)')
    create_parser.add_argument('duration', nargs='?', help='Duration (e.g., 30m, 2h, 1d) (optional with -i)')
    create_parser.add_argument('-i', '--interactive', action='store_true', help='Interactive mode')
    create_parser.add_argument('--template', action='store_true', help='Use template (will show template selection)')
    create_parser.add_argument('--template_id', help='Template ID (direct specification)')
    create_parser.add_argument('--params', help='Template parameters as JSON string')
    
    
    list_parser = subparsers.add_parser('list', help='List active events')
    
    
    templates_parser = subparsers.add_parser('templates', help='List available templates')

    bet_parser = subparsers.add_parser('bet', help='Place bet')
    bet_parser.add_argument('event_id', type=int, nargs='?', help='Event ID (optional, will show selection if not provided or with -i)')
    bet_parser.add_argument('prediction', nargs='?', help='Prediction result (YES/NO, optional with -i)')
    bet_parser.add_argument('amount', type=float, nargs='?', help='Bet amount (ETH, optional with -i)')
    bet_parser.add_argument('-i', '--interactive', action='store_true', help='Interactive mode')
    
    
    redeem_parser = subparsers.add_parser('redeem', help='Redeem winnings')
    redeem_parser.add_argument('event_id', type=int, nargs='?', help='Event ID (optional with -i)')
    redeem_parser.add_argument('-i', '--interactive', action='store_true', help='Interactive mode')
    
    
    info_parser = subparsers.add_parser('info', help='Show user information')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        client = PredictionMarketClient()
        
        if args.command == 'register':
            client.register_user(args.nickname)
        
        elif args.command == 'create':
            if args.interactive:
        
                question = args.question if args.question else None
                duration_seconds = None
                if args.duration:
                    try:
                        duration_seconds = client._parse_duration_input(args.duration)
                    except ValueError as e:
                        print_error(f"Invalid duration format: {str(e)}")
                        print_info("Use format like: 30m (minutes), 2h (hours), 1d (days)")
                        return
                template_id = args.template_id if hasattr(args, 'template_id') and args.template_id else None
                client.create_prediction_event_interactive(question, duration_seconds, template_id)
            else:
        
                if not args.question or not args.duration:
                    print_error("Question and duration are required in non-interactive mode")
                    print_info("Use -i flag for interactive mode or provide both question and duration")
                    return
                
        
                try:
                    duration_seconds = client._parse_duration_input(args.duration)
                    
            
                    template_id = None
                    template_params = None
                    
            
                    if hasattr(args, 'template_id') and args.template_id:
                        template_id = args.template_id
                        if hasattr(args, 'params') and args.params:
                            import json
                            try:
                                template_params = json.loads(args.params)
                            except json.JSONDecodeError as e:
                                print_error(f"Invalid JSON format for params: {str(e)}")
                                return
            
                    elif args.template:
                        print_info("Template selection requested...")
                        template_id = client.select_template()
                        if template_id is None:
                            print_info("No template selected, creating event without template")
                    
            
                    if template_id and template_params:
                        client.create_prediction_event_with_params(args.question, duration_seconds, template_id, template_params)
                    else:
                        client.create_prediction_event(args.question, duration_seconds, template_id)
                except ValueError as e:
                    print_error(f"Invalid duration format: {str(e)}")
                    print_info("Use format like: 30m (minutes), 2h (hours), 1d (days)")
                    return
        
        elif args.command == 'list':
            client.list_active_events()
        
        elif args.command == 'templates':
            client.list_templates()
        
        elif args.command == 'bet':
            if args.interactive:
        
                client.place_bet()
            else:
        
                client.place_bet(args.event_id, args.prediction, args.amount)
        
        elif args.command == 'redeem':
            if args.interactive:
        
                client.redeem_winnings()
            else:
        
                if not args.event_id:
                    print_error("Event ID is required in non-interactive mode")
                    print_info("Use -i flag for interactive mode or provide event ID")
                    return
                client.redeem_winnings(args.event_id)
        
        elif args.command == 'info':
            client.show_user_info()
        
    except Exception as e:
        print_error(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()