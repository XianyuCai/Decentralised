// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import '../Market/MarketContract.sol';
import '../Factory/FactoryContract.sol';

contract Oracle {
    address public owner;
    address public factory;
    mapping(address => bool) public authorizedAddresses;

    bool public initialized;

    event OracleInitialized(address factory);
    event MarketResolved(address indexed market, bool result, address resolver);

    constructor() {
        owner = msg.sender;
    }

    function initialize(address _factory) external {
        require(!initialized, "Already initialized");
        require(msg.sender == owner, "Only owner can initialize");
        
        factory = _factory;
        initialized = true;
        
        emit OracleInitialized(_factory);
    }
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }
    
    modifier onlyAuthorized() {
        require(authorizedAddresses[msg.sender] || msg.sender == owner, "Not authorized");
        _;
    }
    
    modifier onlyInitialized() {
        require(initialized, "Not initialized");
        _;
    }
    
    function addAddress(address addr) external onlyOwner {
        authorizedAddresses[addr] = true;
    }
    
    function removeAddress(address addr) external onlyOwner {
        authorizedAddresses[addr] = false;
    }
    
    // test like:
    // marketAddress: get a marketAddress from PredictionEventCreated event param[2];
    // result: true/false
    function resolveMarket(address marketAddress, bool result) external onlyInitialized onlyAuthorized {
        require(Factory(factory).isValidMarket(marketAddress),"Not valid market addr");
        Market(marketAddress).resolveMarket(result);
        emit MarketResolved(marketAddress, result, msg.sender);
    }
}
