// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol";
import "../contracts/Factory/TemplateManager.sol";

contract TemplateManagerTest {
    TemplateManager tm;

    function beforeEach() public {
        tm = new TemplateManager(address(this));
    }

    // Normal Paths 

    function testAddTemplate() public {
        bytes32 tid = keccak256("T_ADD");
        tm.addTemplate(tid, "Test", "Description", 2, 60, 300);
        (, string memory desc,, uint256 minDur, uint256 maxDur, bool active) = tm.getTemplate(tid);

        Assert.equal(desc, "Description", "Description mismatch");
        Assert.equal(minDur, uint256(60), "minDuration mismatch");
        Assert.equal(maxDur, uint256(300), "maxDuration mismatch");
        Assert.ok(active, "Template should be active");
    }

    function testUpdateTemplateStatus() public {
        bytes32 tid = keccak256("T_STATUS");
        tm.addTemplate(tid, "Test", "Description", 2, 60, 300);
        tm.updateTemplateStatus(tid, false);
        (, , , , , bool active) = tm.getTemplate(tid);
        Assert.ok(!active, "Status update failed");
    }

    function testValidateTrue() public {
        bytes32 tid = keccak256("T_VALIDATE_TRUE");
        tm.addTemplate(tid, "Test", "Description", 2, 60, 300);
        Assert.ok(tm.validateTemplate(tid, 100), "Validation should return true");
    }

    function testValidateFalse() public {
        bytes32 tid = keccak256("T_VALIDATE_FALSE");
        tm.addTemplate(tid, "Test", "Description", 2, 60, 300);
        Assert.ok(!tm.validateTemplate(tid, 30), "Validation should return false");
    }

    // Invalid Input Tests 

    function testRejectEmptyName() public {
        bytes32 tid = keccak256("T_EMPTY_NAME");
        try tm.addTemplate(tid, "", "desc", 2, 60, 300) {
            Assert.ok(false, "Should have reverted on empty name");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }

    function testRejectZeroId() public {
        try tm.addTemplate(bytes32(0), "Name", "desc", 2, 60, 300) {
            Assert.ok(false, "Should have reverted on zero ID");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }

    function testRejectInvalidDurations() public {
        bytes32 tid = keccak256("T_BAD_DURATION");
        try tm.addTemplate(tid, "Name", "desc", 2, 0, 0) {
            Assert.ok(false, "Should have reverted on invalid durations");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }

    function testRejectDuplicate() public {
        bytes32 tid = keccak256("T_DUPLICATE");
        tm.addTemplate(tid, "Test", "Description", 2, 60, 300);
        try tm.addTemplate(tid, "Again", "Desc", 2, 60, 300) {
            Assert.ok(false, "Should have reverted on duplicate template ID");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }

    function testRejectNonexistentGet() public {
        bytes32 tid = keccak256("T_NON_EXIST");
        try tm.getTemplate(tid) {
            Assert.ok(false, "Should have reverted on nonexistent template");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }

    function testRejectNonexistentUpdate() public {
        bytes32 tid = keccak256("T_NON_EXIST_UPDATE");
        try tm.updateTemplateStatus(tid, false) {
            Assert.ok(false, "Should have reverted on nonexistent update");
        } catch {
            Assert.ok(true, "Revert caught as expected");
        }
    }
}
