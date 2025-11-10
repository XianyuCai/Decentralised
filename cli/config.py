#!/usr/bin/env python3
"""
Configuration file
"""

import os


SEPOLIA_RPC = "https://1rpc.io/sepolia"
MAINNET_RPC = "https://1rpc.io/eth"


BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:3001")


BUILD_DIR = "../artifacts/contracts/"
WALLET_FILE = "../tests/wallet.txt"
# WALLET_FILE = "../tests/user_wallet.txt"
ADDRESS_FILE = "../tests/test.address"


DEFAULT_GAS_LIMIT = 300000
HIGH_GAS_LIMIT = 5000000
GAS_PRICE_GWEI = 10


CONTRACT_MAPPINGS = {
    "FactoryContract": {
        "folder": "Factory",
        "abi_name": "Factory"
    },
    "SettlementContract": {
        "folder": "Settlement",
        "abi_name": "Settlement"
    },
    "EventManager": {
        "folder": "Factory",
        "abi_name": "EventManager"
    },
    "MarketContract": {
        "folder": "Market",
        "abi_name": "Market"
    },
    "PredictionToken": {
        "folder": "Market",
        "abi_name": "PredictionToken"
    },
    "OracleContract": {
        "folder": "Oracle",
        "abi_name": "Oracle"
    }
}


API_ENDPOINTS = {
    "users": "/api/users",
    "events": "/api/events",
    "markets": "/api/markets",
    "results": "/api/results",
    "templates": "/api/templates"
}


DEFAULT_TEMPLATE_ID = b'\x00' * 32


PREDICTION_OPTIONS = ["YES", "NO"]


MIN_DURATION_HOURS = 1
MAX_DURATION_HOURS = 8760  # 1 year
DEFAULT_DURATION_HOURS = 24



MIN_BET_AMOUNT_TOKENS = 0.001
MAX_BET_AMOUNT_TOKENS = 1000000.0


MIN_BET_AMOUNT_ETH = MIN_BET_AMOUNT_TOKENS
MAX_BET_AMOUNT_ETH = MAX_BET_AMOUNT_TOKENS


MAX_EVENTS_DISPLAY = 20
TRUNCATE_ADDRESS_LENGTH = 8