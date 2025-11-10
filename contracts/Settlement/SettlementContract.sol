// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import '../Market/PredictionToken.sol';
import '../Factory/FactoryContract.sol';
import '../Market/MarketContract.sol';

contract Settlement {
    address public owner;
    address public factory;
    address public baseToken;
    
    mapping(address => uint256) public marketFunds;
    mapping(address => uint256) public marketRedeemed;
    mapping(address => mapping(address => bool)) public hasRedeemed;


    bool public initialized;
    
    event TokensRedeemed(address indexed user, address indexed market, uint256 amount);
    event MarketFundsRecorded(address indexed market, uint256 amount);
    event SettlementInitialized(address factory, address baseToken);

    constructor() {
        owner = msg.sender;
    }

    function initialize(address _factory, address _baseToken) external {
        require(!initialized, "Already initialized");
        require(msg.sender == owner, "Only owner can initialize");
        factory = _factory;
        baseToken = _baseToken;
        initialized = true;

        emit SettlementInitialized(factory, baseToken);
    }

    function recordMarketFunds(address marketAddress, uint256 amount) external onlyInitialized {
        require(msg.sender == marketAddress, "Only the market itself can record funds");
        marketFunds[marketAddress] += amount;
        emit MarketFundsRecorded(marketAddress, amount);
    }

    function redeemTokens(address marketAddress) external onlyInitialized {
        require(Factory(factory).isValidMarket(marketAddress), "Invalid market");
        require(!hasRedeemed[msg.sender][marketAddress], "Already redeemed");
        
        Market market = Market(marketAddress);
        require(market.state() == Market.MarketState.Resolved, "Market not resolved");
        
        bool marketResult = market.result();
        PredictionToken winningToken;
        uint256 totalWinningSupply;
        uint256 totalLosingSupply;
        
        if (marketResult) {
            winningToken = market.yesToken();
            totalWinningSupply = market.totalYesSupply();
            totalLosingSupply = market.totalNoSupply();
        } else {
            winningToken = market.noToken();
            totalWinningSupply = market.totalNoSupply();
            totalLosingSupply = market.totalYesSupply();
        }
        
        uint256 userWinningTokens = winningToken.balanceOf(msg.sender);
        require(userWinningTokens > 0, "No winning tokens to redeem");
        require(totalWinningSupply > 0, "No winning supply");
        
        uint256 totalMarketValue = marketFunds[marketAddress];
        require(totalMarketValue > 0, "No funds available for this market");
        
        uint256 userReward = (userWinningTokens * totalMarketValue) / totalWinningSupply;
        
        uint256 remainingFunds = marketFunds[marketAddress] - marketRedeemed[marketAddress];
        require(userReward <= remainingFunds, "Insufficient remaining funds");
        require(userReward <= IERC20(baseToken).balanceOf(address(this)), "Insufficient contract balance");
        
        hasRedeemed[msg.sender][marketAddress] = true;
        marketRedeemed[marketAddress] += userReward;
        
        winningToken.burn(msg.sender, userWinningTokens);
        
        require(IERC20(baseToken).transfer(msg.sender, userReward), "Transfer failed");
        
        market.markSettled();
        
        emit TokensRedeemed(msg.sender, marketAddress, userReward);
    }
    
    function getRedeemableAmount(address user, address marketAddress) external view onlyInitialized returns (uint256) {
        if (hasRedeemed[user][marketAddress]) {
            return 0;
        }
        
        Market market = Market(marketAddress);
        if (market.state() != Market.MarketState.Resolved) {
            return 0;
        }
        
        bool marketResult = market.result();
        PredictionToken winningToken;
        uint256 totalWinningSupply;
        
        if (marketResult) {
            winningToken = market.yesToken();
            totalWinningSupply = market.totalYesSupply();
        } else {
            winningToken = market.noToken();
            totalWinningSupply = market.totalNoSupply();
        }
        
        uint256 userWinningTokens = winningToken.balanceOf(user);
        if (userWinningTokens == 0 || totalWinningSupply == 0) {
            return 0;
        }
        
        uint256 totalMarketValue = marketFunds[marketAddress];
        if (totalMarketValue == 0) {
            return 0;
        }
        
        return (userWinningTokens * totalMarketValue) / totalWinningSupply;
    }
    
    function getMarketFundStatus(address marketAddress) external view returns (
        uint256 totalFunds,
        uint256 redeemedFunds,
        uint256 remainingFunds
    ) {
        totalFunds = marketFunds[marketAddress];
        redeemedFunds = marketRedeemed[marketAddress];
        remainingFunds = totalFunds - redeemedFunds;
    }
    modifier onlyInitialized() {
        require(initialized, "Settlement not initialized");
        _;
    }
    
}