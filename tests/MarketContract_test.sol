// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol"; // 
import "contracts/Market/MarketContract.sol"; 

contract MarketContractTest {
    Market public market;
    uint256 eventId = 1;
    address creator = address(this);
    bytes32 templateId = keccak256("template");
    bytes params = abi.encode("param1", 123);
    string question = "Will it rain tomorrow?";
    uint256 endTime = block.timestamp + 1 days;

    function beforeEach() public {
        market = new Market(eventId, creator, templateId, params, question, endTime);
    }

    function testConstructorInitialization() public {
        Assert.equal(market.eventId(), eventId, "EventId should match");
        Assert.equal(market.creator(), creator, "Creator should match");
        Assert.equal(market.templateId(), templateId, "TemplateId should match");
        Assert.equal(market.question(), question, "Question should match");
        Assert.equal(market.endTime(), endTime, "EndTime should match");
    }

    function testTokenDeployment() public {
        address yesAddr = address(market.yesToken());
        address noAddr = address(market.noToken());

        Assert.notEqual(yesAddr, address(0), "YES token should be deployed");
        Assert.notEqual(noAddr, address(0), "NO token should be deployed");
    }

    function testTokenNames() public {
        Assert.ok(
            compareStrings(market.yesToken().name(), string(abi.encodePacked("YES-", question))),
            "YES token name incorrect"
        );
        Assert.ok(
            compareStrings(market.noToken().name(), string(abi.encodePacked("NO-", question))),
            "NO token name incorrect"
        );
    }

    function testInitialStateIsActive() public {
        Assert.equal(uint(market.state()), 0, "Initial market state should be Active");
    }

    function testEndTimeInPast() public {
        uint256 pastTime = block.timestamp - 1 days;
        Market m = new Market(eventId, creator, templateId, params, question, pastTime);
        Assert.ok(m.endTime() < block.timestamp, "EndTime is in the past");
    }

    function compareStrings(string memory a, string memory b) internal pure returns (bool) {
        return (keccak256(abi.encodePacked(a)) == keccak256(abi.encodePacked(b)));
    }
}
