// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol"; 
import "../../contracts/Market/PredictionToken.sol";
import "./Attacker.sol"; 

contract PredictionTokenTest {
    PredictionToken token;
    Attacker attacker;
    address user1 = address(0x1);
    address user2 = address(0x2);

    function beforeEach() public {
        token = new PredictionToken("YesToken", "YES", address(this)); 
        attacker = new Attacker();
    }

    function testMint() public {
        token.mint(user1, 500);
        Assert.equal(token.balanceOf(user1), 500, "Mint failed");
        Assert.equal(token.totalSupply(), 500, "Total supply incorrect");
    }

    function testBurn() public {
        token.mint(user1, 300);
        token.burn(user1, 100);
        Assert.equal(token.balanceOf(user1), 200, "Burn failed");
        Assert.equal(token.totalSupply(), 200, "Total supply incorrect after burn");
    }

    function testTransfer() public {
        token.mint(address(this), 1000);
        bool success = token.transfer(user2, 400);
        Assert.ok(success, "Transfer failed");
        Assert.equal(token.balanceOf(user2), 400, "Recipient balance incorrect");
    }

    function testApproveAndTransferFrom() public {
        token.mint(address(this), 500);
        token.approve(address(this), 300);
        token.transferFrom(address(this), user2, 200);
        Assert.equal(token.balanceOf(user2), 200, "TransferFrom failed");
        Assert.equal(token.allowance(address(this), address(this)), 100, "Allowance not updated");
    }

    function testOnlyMarketRevert() public {
        bool success = attacker.attackMint(address(token), user1, 100);
        Assert.equal(success, false, "Mint by non-market should fail");
    }

    function testTransferFail_ExceedBalance() public {
        try token.transfer(user2, 999999) {
            Assert.ok(false, "Expected revert not triggered");
        } catch {
            Assert.ok(true, "Transfer should fail due to insufficient balance");
        }
    }

    function testBurnFail_ExceedBalance() public {
        try token.burn(address(this), 999999) {
            Assert.ok(false, "Expected revert not triggered");
        } catch {
            Assert.ok(true, "Burn should fail when exceeding balance");
        }
    }
}
