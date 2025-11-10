// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "contracts/Settlement/SettlementContract.sol";

contract MockToken is IERC20 {
    mapping(address => uint256) public override balanceOf;
    mapping(address => mapping(address => uint256)) internal _allowance;

    function transfer(address to, uint256 amount) external override returns (bool) {
        balanceOf[to] += amount;
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external override returns (bool) {
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}