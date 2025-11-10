// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol";
import "../contracts/Oracle/OracleContract.sol";
import "tests/MockMarket.sol";
import "tests/MockFactory.sol";

contract OracleContractTest {
    Oracle public oracle;
    MockMarket public market;
    MockFactory public factory;

    address public other = address(0x123);

    function beforeEach() public {
        market = new MockMarket(
            address(0x1),  
            address(0x2),   
            false,        
            false,         
            1000,          
            1000          
        );
        factory = new MockFactory(address(market));
        oracle = new Oracle();

        market.setOracle(address(oracle));
    }

    function testInitialize() public {
        oracle.initialize(address(factory));
        Assert.equal(oracle.initialized(), true, "Oracle should be initialized");
        Assert.equal(oracle.factory(), address(factory), "Factory should be set");
    }

    function testReinitializeShouldFail() public {
        oracle.initialize(address(factory));
        try oracle.initialize(address(factory)) {
            Assert.ok(false, "Re-initialize should fail");
        } catch {
            Assert.ok(true, "Revert caught");
        }
    }

    function testAddAndRemoveAddress() public {
        oracle.addAddress(other);
        Assert.ok(oracle.authorizedAddresses(other), "Address should be authorized");

        oracle.removeAddress(other);
        Assert.ok(!oracle.authorizedAddresses(other), "Address should be de-authorized");
    }

    function testResolveMarket() public {
        oracle.initialize(address(factory));
        oracle.addAddress(address(this));

        try oracle.resolveMarket(address(market), true) {
            Assert.ok(market.state() == 1, "Market should be resolved");
            Assert.ok(market.resultState() == true, "Market result should be true");
        } catch Error(string memory reason) {
            Assert.ok(false, string(abi.encodePacked("Revert reason: ", reason)));
        } catch {
            Assert.ok(false, "Revert occurred with unknown error");
        }
    }

    function testUnauthorizedResolveShouldFail() public {
        Oracle freshOracle = new Oracle();
        freshOracle.initialize(address(factory));

        try freshOracle.resolveMarket(address(market), true) {
            Assert.ok(false, "Unauthorized resolve should fail");
        } catch {
            Assert.ok(true, "Unauthorized revert caught");
        }
    }

    function testInvalidMarketShouldFail() public {
        oracle.initialize(address(factory));
        oracle.addAddress(address(this));
        address fakeMarket = address(0xDEAD);
        try oracle.resolveMarket(fakeMarket, true) {
            Assert.ok(false, "Invalid market should fail");
        } catch {
            Assert.ok(true, "Invalid market revert caught");
        }
    }
}
