#!/usr/bin/env python3
"""
Base Token Faucet
Used to distribute test base tokens to user addresses
"""

import json
import os
import sys
import argparse
from web3 import Web3
from eth_account import Account

# Import configuration and utility modules
from config import *
from utils import *

class BaseTokenFaucet:
    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(SEPOLIA_RPC))
        if not self.w3.is_connected():
            raise Exception("Cannot connect to Ethereum network")
        
        # Check network connection
        check_network_connection(self.w3)
        
        self.private_key, self.account_address = load_wallet_info("../tests/wallet.txt")
        self.account = self.w3.eth.account.from_key(self.private_key)
        
        print_success("Connected to Ethereum network")
        print(f"Faucet account: {format_address(self.account_address)}")
        balance = self.w3.from_wei(self.w3.eth.get_balance(self.account_address), 'ether')
        print(f"Balance: {balance:.4f} ETH")
        
        # Load PredictionToken address from test.address file
        self.base_token_address = self.load_base_token_address()
        print(f"Base token address: {format_address(self.base_token_address)}")
    
    def _get_contract_by_address(self, address, contract_name, folder=""):
        """Generic function to get contract instance by address"""
        abi = load_contract_abi(contract_name, folder)
        return self.w3.eth.contract(address=address, abi=abi)
    
    def load_base_token_address(self):
        """Load PredictionToken address from test.address file"""
        try:
            with open('../tests/test.address', 'r') as f:
                for line in f:
                    if line.startswith('PredictionToken:'):
                        return line.split(':')[1].strip()
            raise Exception("PredictionToken address not found in test.address")
        except FileNotFoundError:
            raise Exception("test.address file not found")
    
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
    
    def mint_tokens(self, recipient_address, amount_eth=1.0):
        """Mint base tokens for specified address"""
        try:
            print(f"\n=== Base Token Faucet ===")
            print("-" * 50)
            
            # Validate address format
            if not self.w3.is_address(recipient_address):
                print_error("Invalid recipient address")
                return False
            
            recipient_address = self.w3.to_checksum_address(recipient_address)
            
            # Get PredictionToken contract instance
            token_contract = self._get_contract_by_address(self.base_token_address, "PredictionToken", "Market")
            
            # Convert amount to wei
            amount_wei = self.w3.to_wei(amount_eth, 'ether')
            
            # Check current balance
            current_balance = token_contract.functions.balanceOf(recipient_address).call()
            print(f"Recipient: {format_address(recipient_address)}")
            print(f"Current balance: {self.w3.from_wei(current_balance, 'ether'):.6f} tokens")
            print(f"Minting amount: {amount_eth} tokens")
            
            # Attempt to mint tokens
            print("Attempting to mint tokens...")
            
            mint_receipt = self.send_transaction(
                token_contract,
                'mint',
                recipient_address,
                amount_wei,
                gas_limit=200000
            )
            
            if mint_receipt:
                print_success(f"Successfully minted {amount_eth} base tokens!")
                print(f"Transaction Hash: {mint_receipt.transactionHash.hex()}")
                
    
                new_balance = token_contract.functions.balanceOf(recipient_address).call()
                print(f"New balance: {self.w3.from_wei(new_balance, 'ether'):.6f} tokens")
                return True
            else:
                print_error("Failed to mint base tokens")
                return False
                
        except Exception as e:
            print_error(f"Failed to mint tokens: {str(e)}")
            if "Only market can call" in str(e):
                print_info("This base token contract only allows the market contract to mint tokens.")
                print_info("The faucet account needs to be set as the market address in the token contract.")
            return False
    
    def check_balance(self, address):
        """Check base token balance for specified address"""
        try:
            if not self.w3.is_address(address):
                print_error("Invalid address")
                return
            
            address = self.w3.to_checksum_address(address)
            
            # Get PredictionToken contract instance
            token_contract = self._get_contract_by_address(self.base_token_address, "PredictionToken", "Market")
            
            # Get balance
            balance = token_contract.functions.balanceOf(address).call()
            balance_eth = self.w3.from_wei(balance, 'ether')
            
            print(f"\n=== Balance Check ===")
            print("-" * 50)
            print(f"Address: {format_address(address)}")
            print(f"Base token balance: {balance_eth:.6f} tokens")
            
            # Get ETH balance
            eth_balance = self.w3.eth.get_balance(address)
            eth_balance_eth = self.w3.from_wei(eth_balance, 'ether')
            print(f"ETH balance: {eth_balance_eth:.6f} ETH")
            
        except Exception as e:
            print_error(f"Failed to check balance: {str(e)}")
    
    def get_token_info(self):
        """Get base token information"""
        try:
            # Get PredictionToken contract instance
            token_abi = load_contract_abi("PredictionToken", "Market")
            token_contract = self.w3.eth.contract(address=self.base_token_address, abi=token_abi)
            

            name = token_contract.functions.name().call()
            symbol = token_contract.functions.symbol().call()
            decimals = token_contract.functions.decimals().call()
            total_supply = token_contract.functions.totalSupply().call()
            market_address = token_contract.functions.market().call()
            
            print(f"\n=== Token Information ===")
            print("-" * 50)
            print(f"Address: {format_address(self.base_token_address)}")
            print(f"Name: {name}")
            print(f"Symbol: {symbol}")
            print(f"Decimals: {decimals}")
            print(f"Total Supply: {self.w3.from_wei(total_supply, 'ether'):.6f} tokens")
            print(f"Market Address: {format_address(market_address)}")
            
        except Exception as e:
            print_error(f"Failed to get token info: {str(e)}")

def main():
    parser = argparse.ArgumentParser(description='Base Token Faucet - Distribute test base tokens')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    mint_parser = subparsers.add_parser('mint', help='Mint base tokens to an address')
    mint_parser.add_argument('address', help='Recipient address')
    mint_parser.add_argument('--amount', type=float, default=1.0, help='Amount to mint (default: 1.0)')

    balance_parser = subparsers.add_parser('balance', help='Check base token balance')
    balance_parser.add_argument('address', help='Address to check')

    info_parser = subparsers.add_parser('info', help='Show token information')

    self_parser = subparsers.add_parser('self', help='Mint tokens to your own address')
    self_parser.add_argument('--amount', type=float, default=1.0, help='Amount to mint (default: 1.0)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        faucet = BaseTokenFaucet()
        
        if args.command == 'mint':
            faucet.mint_tokens(args.address, args.amount)
        
        elif args.command == 'balance':
            faucet.check_balance(args.address)
        
        elif args.command == 'info':
            faucet.get_token_info()
        
        elif args.command == 'self':
            faucet.mint_tokens(faucet.account_address, args.amount)
        
    except Exception as e:
        print_error(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()