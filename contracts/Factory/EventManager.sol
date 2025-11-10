// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

contract EventManager {
    
    struct PredictionEvent {
        address creator;       
        address marketContract; 
        bytes params;          
        bytes32 templateId;    
        uint256 createdTime;   
        uint256 endTime;       
        bool isActive;         
    }
    
    address public factory;
    mapping(uint256 => PredictionEvent) public events;
    uint256 public eventCounter;
    
    event PredictionEventCreated(uint256 indexed eventId, address indexed creator, address marketContract, bytes32 templateId);
    
    modifier onlyFactory() {
        require(msg.sender == factory, "Only factory");
        _;
    }
    
    constructor(address _factory) {
        factory = _factory;
        eventCounter = 0;
    }
    
    function createEvent(
        address creator,
        address marketContract,
        bytes memory params,
        bytes32 templateId,
        uint256 endTime
    ) external onlyFactory returns (uint256) {
        uint256 currentEventId = eventCounter;
        
        events[currentEventId] = PredictionEvent({
            creator: creator,
            marketContract: marketContract,
            params: params,
            templateId: templateId,
            createdTime: block.timestamp,
            endTime: endTime,
            isActive: true
        });
        
        eventCounter++;
        
        emit PredictionEventCreated(currentEventId, creator, marketContract, templateId);
        return currentEventId;
    }
    
    function getEvent(uint256 eventId) external view returns (
        address creator,
        address marketContract,
        bytes memory params,
        bytes32 templateId,
        uint256 createdTime,
        uint256 endTime,
        bool isActive
    ) {
        PredictionEvent memory evt = events[eventId];
        return (
            evt.creator,
            evt.marketContract,
            evt.params,
            evt.templateId,
            evt.createdTime,
            evt.endTime,
            evt.isActive
        );
    }

    function isValidMarket(address marketAddress) external view returns (bool) {
        for (uint256 i = 0; i < eventCounter; i++) {
            if (events[i].marketContract == marketAddress && events[i].isActive) {
                return true;
            }
        }
        return false;
    }
    
    function updateEventStatus(uint256 eventId, bool isActive) external onlyFactory {
        events[eventId].isActive = isActive;
    }
}