// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

contract TemplateManager {
    
    struct Template {
        string name;           
        string description;    
        uint256 minDuration;   
        uint256 maxDuration;   
        uint8 paramCount;      
        bool isActive;         
    }
    
    address public factory;
    mapping(bytes32 => Template) public templates;
    
    event TemplateAdded(bytes32 indexed templateId, string name);
    event TemplateStatusChanged(bytes32 indexed templateId, bool isActive);
    
    modifier onlyFactory() {
        require(msg.sender == factory, "Only factory");
        _;
    }
    
    constructor(address _factory) {
        factory = _factory;
    }
    
    function addTemplate(
        bytes32 templateId,
        string memory name,
        string memory description,
        uint8 paramCount,
        uint256 minDuration,
        uint256 maxDuration
    ) external onlyFactory {
        require(templateId != bytes32(0), "Invalid ID");
        require(bytes(name).length > 0, "Empty name");
        require(paramCount > 0, "Invalid count");
        require(minDuration > 0, "Invalid min");
        require(maxDuration > minDuration, "Invalid max");
        require(bytes(templates[templateId].name).length == 0, "Template exists");
        
        templates[templateId] = Template({
            name: name,
            description: description,
            paramCount: paramCount,
            minDuration: minDuration,
            maxDuration: maxDuration,
            isActive: true
        });
        
        emit TemplateAdded(templateId, name);
    }

    function updateTemplateStatus(bytes32 templateId, bool isActive) external onlyFactory {
        require(bytes(templates[templateId].name).length > 0, "Template not exist");
        templates[templateId].isActive = isActive;
        emit TemplateStatusChanged(templateId, isActive);
    }

    function getTemplate(bytes32 templateId) external view returns (
        string memory name,
        string memory description,
        uint8 paramCount,
        uint256 minDuration,
        uint256 maxDuration,
        bool isActive
    ) {
        Template memory template = templates[templateId];
        require(bytes(template.name).length > 0, "Template not exist");
        
        return (
            template.name,
            template.description,
            template.paramCount,
            template.minDuration,
            template.maxDuration,
            template.isActive
        );
    }
    
    function validateTemplate(bytes32 templateId, uint256 duration) external view returns (bool) {
        Template memory template = templates[templateId];
        return bytes(template.name).length > 0 && 
               template.isActive && 
               duration >= template.minDuration && 
               duration <= template.maxDuration;
    }
}