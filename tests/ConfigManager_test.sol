// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol"; 
import "../contracts/Factory/ConfigManager.sol";
import "./Attacker.sol";

contract ConfigManagerTest {
    ConfigManager config;
    Attacker attacker;

    function beforeEach() public {
        config = new ConfigManager(address(this));
        attacker = new Attacker();
    }

    function testGetConfig() public {
        address b = address(0xAA);
        address o = address(0xBB);
        address s = address(0xCC);

        config.setBaseToken(b);
        config.setOracle(o);
        config.setSettlement(s);

        (address base, address oracle, address settle) = config.getConfig();
        Assert.equal(base, b, "Base token not matched");
        Assert.equal(oracle, o, "Oracle not matched");
        Assert.equal(settle, s, "Settlement not matched");
    }
    
    function testUnauthorizedSetBaseToken() public {
        bool success = attacker.attack(address(config), "setBaseToken(address)", address(0xBAD1));
        Assert.equal(success, false, "Unauthorized baseToken set should fail");
    }

    function testUnauthorizedSetOracle() public {
        bool success = attacker.attack(address(config), "setOracle(address)", address(0xBAD2));
        Assert.equal(success, false, "Unauthorized oracle set should fail");
    }

    function testUnauthorizedSetSettlement() public {
        bool success = attacker.attack(address(config), "setSettlement(address)", address(0xBAD3));
        Assert.equal(success, false, "Unauthorized settlement set should fail");
    }

    function testIsConfiguredFalseWithZeroAddress() public {
        config.setBaseToken(address(0)); 
        config.setOracle(address(0x22));
        config.setSettlement(address(0x33));
        Assert.equal(config.isConfigured(), false, "Should be false when baseToken is zero address");
    }
}
