from web3 import Web3
import json
import os

def load_wallet_info():
    with open('tests/wallet.txt', 'r') as f:
        lines = f.read().strip().split('\n')
        private_key = lines[0].strip()
        account_address = lines[1].strip()
    return private_key, account_address

PRIVATE_KEY, ACCOUNT_ADDRESS = load_wallet_info()
SEPOLIA_RPC = "https://1rpc.io/sepolia"
BUILD_DIR = "./artifacts/contracts/"


def load_contract_interface(name,contract_name, folder=""):
    if folder:
        contract_path = os.path.join(BUILD_DIR, folder, f"{name}.sol", f"{contract_name}.json")
    else:
        contract_path = os.path.join(BUILD_DIR, f"{name}.sol", f"{contract_name}.json")
    
    with open(contract_path, 'r') as f:
        contract_json = json.load(f)
        abi = contract_json['abi']
        bytecode = contract_json['bytecode']
    return abi, bytecode

def deploy_contract(w3, name,contract_name, deployer, args=(), folder=""):
    abi, bytecode = load_contract_interface(name,contract_name, folder)
    contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    construct_txn = contract.constructor(*args).build_transaction({
        'from': deployer.address,
        'nonce': w3.eth.get_transaction_count(deployer.address),
        'gas': 5_000_000,
        'gasPrice': w3.to_wei('10', 'gwei')
    })
    signed = deployer.sign_transaction(construct_txn)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return w3.eth.contract(address=tx_receipt.contractAddress, abi=abi)

def send_tx(w3, contract, function_name, deployer, args=()):
    func = getattr(contract.functions, function_name)(*args)
    txn = func.build_transaction({
        'from': deployer.address,
        'nonce': w3.eth.get_transaction_count(deployer.address),
        'gas': 300_000,
        'gasPrice': w3.to_wei('10', 'gwei')
    })
    signed = deployer.sign_transaction(txn)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    return w3.eth.wait_for_transaction_receipt(tx_hash)


def main():
    w3 = Web3(Web3.HTTPProvider(SEPOLIA_RPC))
    assert w3.is_connected(), "Can't connect to rpc"
    deployer = w3.eth.account.from_key(PRIVATE_KEY)

    prediction_token = deploy_contract(w3, 'PredictionToken','PredictionToken', deployer, ("Base Token", "BASE", deployer.address), "Market")
    print("PredictionToken:", prediction_token.address)

    factory = deploy_contract(w3, 'FactoryContract','Factory', deployer, (), "Factory")
    print("FactoryContract:", factory.address)

    settlement = deploy_contract(w3, 'SettlementContract','Settlement', deployer, (), "Settlement")
    print("SettlementContract:", settlement.address)

    oracle = deploy_contract(w3, 'OracleContract','Oracle', deployer, (), "Oracle")
    print("OracleContract:", oracle.address)

    send_tx(w3, factory, 'setBaseToken', deployer, (prediction_token.address,))
    send_tx(w3, factory, 'setOracle', deployer, (oracle.address,))
    send_tx(w3, factory, 'setSettlement', deployer, (settlement.address,))

    send_tx(w3, settlement, 'initialize', deployer, (factory.address, prediction_token.address))

    send_tx(w3, oracle, 'initialize', deployer, (factory.address,))

    print("Deploy Successfully")

if __name__ == "__main__":
    main()