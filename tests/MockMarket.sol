// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "contracts/Market/PredictionToken.sol";  

contract MockMarket {
    bool public resolved;
    bool public result;
    address public oracle;
    address public yes;
    address public no;
    uint256 public yesSupply;
    uint256 public noSupply;
    address public settlement;

    event MarketResolved(bool result);

    constructor(
        address _yes,
        address _no,
        bool _resolved,
        bool _result,
        uint256 _ys,
        uint256 _ns
    ) {
        oracle = msg.sender; 
        yes = _yes;
        no = _no;
        resolved = _resolved;
        result = _result;
        yesSupply = _ys;
        noSupply = _ns;
    }

    function setOracle(address _oracle) external {
        oracle = _oracle;
    }

    function resolveMarket(bool _result) external {
        require(msg.sender == oracle, "Only oracle");
        resolved = true;
        result = _result;
        emit MarketResolved(_result);
    }

    function state() external view returns (uint8) {
        return resolved ? 1 : 0;
    }

    function resultState() external view returns (bool) {
        return result;
    }

    function mockResult() external view returns (bool) {
        return result;
    }

    function yesToken() external view returns (PredictionToken) {
        return PredictionToken(yes);
    }

    function noToken() external view returns (PredictionToken) {
        return PredictionToken(no);
    }

    function totalYesSupply() external view returns (uint256) {
        return yesSupply;
    }

    function totalNoSupply() external view returns (uint256) {
        return noSupply;
    }

    function markSettled() external {
        settlement = msg.sender;
    }
}
