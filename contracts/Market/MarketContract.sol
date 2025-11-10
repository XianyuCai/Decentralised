// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import './PredictionToken.sol';
import '../Settlement/SettlementContract.sol';

contract Market {

    enum MarketState { Active, Resolved, Settled }

    uint256 public eventId; 
    address public creator; 
    bytes32 public templateId;
    bytes public params;
    string public question;
    uint256 public endTime;
    MarketState public state;
    bool public result;            // true = Yes wins, false = No wins

    PredictionToken public yesToken;
    PredictionToken public noToken;
    address public baseToken;

    address public factory;
    address public oracle;
    address public settlement;
    uint256 public totalYesSupply;
    uint256 public totalNoSupply;

    bool public initialized;

    event MarketInitialized(address factory, address baseToken, address oracle, address settlement);
    event TokensPurchased(address indexed buyer, bool isYes, uint256 amount);
    event MarketResolved(bool result);

    // test:
    // get the contract address from Factory contract's PredictionEventCreated event param[2];
    constructor(
        uint256 _eventId,
        address _creator,
        bytes32 _templateId,
        bytes memory _params,
        string memory _question,
        uint256 _endTime
        ) {
            eventId = _eventId;
            creator = _creator;
            templateId = _templateId;
            params = _params;
            question = _question;
            endTime = _endTime;
            state = MarketState.Active;
            
            yesToken = new PredictionToken(
                string(abi.encodePacked("YES-", question)),
                "YES",
                address(this)
            );
            
            noToken = new PredictionToken(
                string(abi.encodePacked("NO-", question)),
                "NO",
                address(this)
            );
    }

    // test:
    // auto call by Factory contract
    function initialize(
        address _factory,
        address _baseToken,
        address _oracle,
        address _settlement
    ) external {
        require(!initialized, "Already initialized");
        require(msg.sender == _factory, "Only factory can initialize");
        
        factory = _factory;
        baseToken = _baseToken;
        oracle = _oracle;
        settlement = _settlement;
        initialized = true;
        
        emit MarketInitialized(_factory, _baseToken, _oracle, _settlement);
    }

    function buyTokens(bool isYes, uint256 amount) external onlyInitialized {
        require(amount > 0, "Amount must be positive");
        
        require(IERC20(baseToken).transferFrom(msg.sender, address(this), amount), "Transfer failed");
        
        if (isYes) {
            yesToken.mint(msg.sender, amount);
            totalYesSupply += amount;
        } else {
            noToken.mint(msg.sender, amount);
            totalNoSupply += amount;
        }
        
        emit TokensPurchased(msg.sender, isYes, amount);
    }

    function getMarketInfo() external view returns (
        uint256,
        address,
        bytes32,
        string memory,
        bytes memory,
        uint256,
        MarketState,
        bool,
        uint256,
        uint256,
        address,
        address
    ) {
        return (
            eventId,
            creator,
            templateId,
            question,
            params,
            endTime,
            state,
            result,
            totalYesSupply,
            totalNoSupply,
            address(yesToken),
            address(noToken)
        );
    }

    function resolveMarket(bool _result) external onlyInitialized onlyOracle {
        require(block.timestamp >= endTime, "Market not ended yet");
        require(state == MarketState.Active, "Market already resolved");
        
        result = _result;
        state = MarketState.Resolved;
        
        uint256 totalFunds = IERC20(baseToken).balanceOf(address(this));
        if (totalFunds > 0) {
            require(IERC20(baseToken).transfer(settlement, totalFunds), "Transfer to settlement failed");
            Settlement(settlement).recordMarketFunds(address(this), totalFunds);
        }

        emit MarketResolved(_result);
    }

    function markSettled() external onlyInitialized {
        require(msg.sender == settlement, "Only settlement can call");
        state = MarketState.Settled;
    }

    modifier onlyInitialized() {
        require(initialized, "Market not initialized");
        _;
    }

    modifier onlyOracle(){
        require(msg.sender == oracle, "Only oracle can call");
        _;
    }
}