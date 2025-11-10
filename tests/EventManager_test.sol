// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

import "remix_tests.sol"; 
import "../contracts/Factory/EventManager.sol";
import "./Attacker.sol"; 

contract EventManagerTest {
    EventManager em;
    Attacker attacker;

    function beforeEach() public {
        em = new EventManager(address(this)); 
        attacker = new Attacker();
    }

    function testCreateEvent() public {
        uint256 eid = em.createEvent(
            msg.sender,
            address(0x123),
            abi.encodePacked("param1", uint8(5)),
            keccak256("template1"),
            block.timestamp + 300
        );
        Assert.equal(eid, uint256(0), "First event ID should be 0");

        (address creator, address market,, bytes32 tid,, , bool active) = em.getEvent(eid);
        Assert.equal(creator, msg.sender, "Creator mismatch");
        Assert.equal(market, address(0x123), "Market mismatch");
        Assert.equal(tid, keccak256("template1"), "Template ID mismatch");
        Assert.ok(active, "Event should be active");
    }

    function testGetNonexistentEvent() public {
        (address c,, , , , , bool a) = em.getEvent(999);
        Assert.equal(c, address(0), "Nonexistent creator should be 0");
        Assert.ok(!a, "Nonexistent event should not be active");
    }

    function testIsValidMarketTrue() public {
        em.createEvent(msg.sender, address(0xAAA), "", keccak256("x"), block.timestamp + 600);
        Assert.ok(em.isValidMarket(address(0xAAA)), "Market should be valid");
    }

    function testIsValidMarketFalse() public {
        Assert.ok(!em.isValidMarket(address(0xBAD)), "Unknown market should be invalid");
    }

    function testUpdateStatusAndValidate() public {
        uint256 id = em.createEvent(msg.sender, address(0xABC), "", keccak256("t"), block.timestamp + 500);
        em.updateEventStatus(id, false);
        Assert.ok(!em.isValidMarket(address(0xABC)), "Inactive market should be invalid");
    }

    function testOnlyFactoryCreate() public {
        bool success = attacker.callCreateEvent(
            address(em),
            address(0xBEEF),
            address(0xBEEF),
            "",
            keccak256("t"),
            block.timestamp + 600
        );
        Assert.equal(success, false, "Non-factory should not be able to create event");
    }

    function testOnlyFactoryUpdate() public {
        em.createEvent(msg.sender, address(0x999), "", keccak256("t"), block.timestamp + 100);

        (bool success, ) = address(em).call(
            abi.encodeWithSignature("updateEventStatus(uint256,bool)", 0, false)
        );
        Assert.ok(success, "Factory should be able to update status");
    }

    function testInvalidMarketAfterDeactivation() public {
        uint256 id = em.createEvent(msg.sender, address(0xFFAA), "", keccak256("z"), block.timestamp + 200);
        em.updateEventStatus(id, false);
        Assert.ok(!em.isValidMarket(address(0xFFAA)), "Deactivated market should not be valid");
    }
}
