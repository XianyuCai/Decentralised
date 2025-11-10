// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

contract MockFactory {
    address public validMarket;

    constructor(address _validMarket) {
        validMarket = _validMarket;
    }

    function isValidMarket(address m) external view returns (bool) {
        return m == validMarket;
    }
}

