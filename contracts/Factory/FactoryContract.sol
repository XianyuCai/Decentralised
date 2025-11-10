// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import './TemplateManager.sol';
import './EventManager.sol';
import './ConfigManager.sol';
import '../Market/MarketContract.sol';

contract Factory {
    
    TemplateManager public templateManager;
    EventManager public eventManager;
    ConfigManager public configManager;
    address public owner;                              // Contract owner address

    constructor() {
        owner = msg.sender;
        templateManager = new TemplateManager(address(this));
        eventManager = new EventManager(address(this));
        configManager = new ConfigManager(address(this));
    }
    
    function setBaseToken(address _baseToken) external onlyOwner {
        configManager.setBaseToken(_baseToken);
    }
    
    function setOracle(address _oracle) external onlyOwner {
        configManager.setOracle(_oracle);
    }
    
    function setSettlement(address _settlement) external onlyOwner {
        configManager.setSettlement(_settlement);
    }
    
    function isConfigured() public view returns (bool) {
        return configManager.isConfigured();
    }

    // Create a new template
    // test like:
    // templateId: 0x0000000000000000000000000000000000000000000000000000000000000001
    // name: "test"
    // description: "This is a test template"
    // paramCount: 1
    // minDuration: "1000"
    // maxDuration: "2000"
    function addTemplate(
        bytes32 templateId,
        string memory name,
        string memory description,
        uint8 paramCount,
        uint256 minDuration,
        uint256 maxDuration
    ) external onlyOwner {
        templateManager.addTemplate(templateId, name, description, paramCount, minDuration, maxDuration);
    }

    function updateTemplateStatus(bytes32 templateId, bool isActive) external onlyOwner {
        templateManager.updateTemplateStatus(templateId, isActive);
    }

    // Create a new template
    // test like:
    // question: This is a test question
    // templateId: 0x0000000000000000000000000000000000000000000000000000000000000001
    // duration: 1001
    // params: 0x1234
    function addPredictionEvent(
        string memory question,
        bytes32 templateId,
        uint256 duration,
        bytes memory params
    ) external returns (uint256) {
        require(isConfigured(), "Not configured");
        require(bytes(question).length > 0, "Empty question");
        require(templateId != bytes32(0), "Invalid template");
        require(templateManager.validateTemplate(templateId, duration), "Invalid template/duration");
        
        uint256 endTime = block.timestamp + duration;
        
        (address baseToken, address oracle, address settlement) = configManager.getConfig();
        
        Market market = new Market(
            eventManager.eventCounter(),
            msg.sender,
            templateId,
            params,
            question,
            endTime
        );
        
        market.initialize(
            address(this),
            baseToken,
            oracle,
            settlement
        );
        
        uint256 eventId = eventManager.createEvent(
            msg.sender,
            address(market),
            params,
            templateId,
            endTime
        );
        
        return eventId;
    }

    function isValidMarket(address marketAddress) external view returns (bool) {
        return eventManager.isValidMarket(marketAddress);
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }
}