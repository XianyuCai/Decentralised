// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

contract ConfigManager {
    
    address public factory;
    address public baseToken;
    address public oracle;
    address public settlement;
    
    event ConfigUpdated(string configType, address newAddress);
    
    modifier onlyFactory() {
        require(msg.sender == factory, "Only factory");
        _;
    }
    
    constructor(address _factory) {
        factory = _factory;
    }
    
    function setBaseToken(address _baseToken) external onlyFactory {
        baseToken = _baseToken;
        emit ConfigUpdated("baseToken", _baseToken);
    }
    
    function setOracle(address _oracle) external onlyFactory {
        oracle = _oracle;
        emit ConfigUpdated("oracle", _oracle);
    }
    
    function setSettlement(address _settlement) external onlyFactory {
        settlement = _settlement;
        emit ConfigUpdated("settlement", _settlement);
    }
    
    function isConfigured() external view returns (bool) {
        return baseToken != address(0) && oracle != address(0) && settlement != address(0);
    }
    
    function getConfig() external view returns (address, address, address) {
        return (baseToken, oracle, settlement);
    }
}