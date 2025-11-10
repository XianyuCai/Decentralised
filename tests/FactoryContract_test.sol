// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol";
import "../contracts/Factory/FactoryContract.sol";

contract FactoryContractTest {
    Factory factory;

    function beforeEach() public {
        factory = new Factory();
    }

    // Normal Path Tests

    function testSetConfiguration() public {
        factory.setBaseToken(address(0x100));
        factory.setOracle(address(0x200));
        factory.setSettlement(address(0x300));
        Assert.ok(factory.isConfigured(), "Factory should be configured");
    }

    function testAddTemplateAndValidate() public {
        bytes32 tid = keccak256("FACTORY_TEMPLATE");
        factory.addTemplate(tid, "T1", "test template", 1, 100, 1000);
        factory.updateTemplateStatus(tid, true);
        Assert.ok(true, "AddTemplate and status update completed");
    }

    function testAddPredictionEvent() public {
        factory.setBaseToken(address(0x1));
        factory.setOracle(address(0x2));
        factory.setSettlement(address(0x3));

        bytes32 tid = keccak256("FACTORY_EVENT");
        factory.addTemplate(tid, "T2", "desc", 1, 100, 1000);

        bytes memory params = abi.encodePacked("p1");
        uint256 eid = factory.addPredictionEvent("Example Question", tid, 200, params);
        Assert.equal(eid, uint256(0), "First event ID should be 0");
    }

    function testIsValidMarket() public {
        factory.setBaseToken(address(0x1));
        factory.setOracle(address(0x2));
        factory.setSettlement(address(0x3));

        bytes32 tid = keccak256("FACTORY_VALID_MARKET");
        factory.addTemplate(tid, "T3", "desc", 1, 100, 1000);
        bytes memory params = abi.encodePacked("x");

        uint256 eid = factory.addPredictionEvent("Valid market test", tid, 150, params);
        ( , address marketAddr, , , , , ) = factory.eventManager().getEvent(eid);

        Assert.ok(factory.isValidMarket(marketAddr), "Market should be valid");
    }

    // Abnormal / Edge Cases 

    function testCreateWithoutConfigShouldFail() public {
        bytes32 tid = keccak256("FAIL_NO_CONFIG");
        factory.addTemplate(tid, "T4", "desc", 1, 10, 100);
        bytes memory params = abi.encodePacked("fail");

        try factory.addPredictionEvent("Q", tid, 50, params) {
            Assert.ok(false, "Expected revert due to unset config");
        } catch {
            Assert.ok(true, "Revert caught as expected (no config)");
        }
    }

    function testEmptyQuestionShouldFail() public {
        factory.setBaseToken(address(0x1));
        factory.setOracle(address(0x2));
        factory.setSettlement(address(0x3));

        bytes32 tid = keccak256("FAIL_EMPTY_Q");
        factory.addTemplate(tid, "T5", "desc", 1, 100, 200);

        try factory.addPredictionEvent("", tid, 150, "") {
            Assert.ok(false, "Expected revert due to empty question");
        } catch {
            Assert.ok(true, "Revert caught as expected (empty question)");
        }
    }

    function testInvalidTemplateIdShouldFail() public {
        factory.setBaseToken(address(0x1));
        factory.setOracle(address(0x2));
        factory.setSettlement(address(0x3));

        try factory.addPredictionEvent("Q", bytes32(0), 200, "") {
            Assert.ok(false, "Expected revert due to 0x0 template ID");
        } catch {
            Assert.ok(true, "Revert caught as expected (invalid template ID)");
        }
    }
}
