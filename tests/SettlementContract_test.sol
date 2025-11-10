// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol";
import "contracts/Settlement/SettlementContract.sol";
import "tests/MockToken.sol";
import "tests/MockMarket.sol";
import "tests/MockFactory.sol";


contract SettlementContractTest {
    Settlement public settlement;
    MockToken public token;
    address public user = address(this);

    function beforeEach() public {
        settlement = new Settlement();
        token = new MockToken();
    }

    function testInitialize() public {
        settlement.initialize(address(this), address(token));
        Assert.equal(settlement.initialized(), true, "Should be initialized");
    }

    function testDoubleInitializeReverts() public {
        settlement.initialize(address(this), address(token));
        try settlement.initialize(address(this), address(token)) {
            Assert.ok(false, "Should not allow double init");
        } catch {
            Assert.ok(true, "Revert works");
        }
    }

    function testRecordMarketFunds() public {
        settlement.initialize(address(this), address(token));
        settlement.recordMarketFunds(address(this), 1000);
        (uint256 total,,) = settlement.getMarketFundStatus(address(this));
        Assert.equal(total, 1000, "Should record funds");
    }

    function testGetRedeemableAmountReturnsZeroForUnresolved() public {
        MockMarket mockMarket = new MockMarket(
            address(token),     
            address(token),     
            false,              
            false,             
            1000,               
            1000               
        );
        mockMarket.setOracle(address(this));
        MockFactory mockFactory = new MockFactory(address(mockMarket));
        settlement = new Settlement();
        settlement.initialize(address(mockFactory), address(token));
        uint256 amount = settlement.getRedeemableAmount(user, address(mockMarket));
        Assert.equal(amount, 0, "Should return 0 for unresolved or invalid market");
    }
    
    function testRevertIfNotMarket() public {
        settlement = new Settlement();
        settlement.initialize(address(this), address(token));
        address fakeMarket = address(0x1234);
        try settlement.recordMarketFunds(fakeMarket, 1000) {
            Assert.ok(false, "Should revert if caller is not the market itself");
            } catch Error(string memory reason) {
                Assert.equal(reason, "Only the market itself can record funds", "Expected revert reason");
                }
                }

}
