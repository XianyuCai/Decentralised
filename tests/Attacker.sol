// SPDX-License-Identifier: MIT
pragma solidity ^0.8.5;

contract Attacker {
    function attackMint(address tokenAddr, address to, uint256 amount) public returns (bool) {
        (bool success, ) = tokenAddr.call(
            abi.encodeWithSignature("mint(address,uint256)", to, amount)
        );
        return success;
    }

    function attack(address target, string memory funcSig, address input) public returns (bool) {
        (bool success, ) = target.call(abi.encodeWithSignature(funcSig, input));
        return success;
    }

    function callCreateEvent(
        address eventManager,
        address creator,
        address market,
        bytes memory params,
        bytes32 tid,
        uint256 deadline
    ) public returns (bool) {
        (bool success, ) = eventManager.call(
            abi.encodeWithSignature(
                "createEvent(address,address,bytes,bytes32,uint256)",
                creator,
                market,
                params,
                tid,
                deadline
            )
        );
        return success;
    }
}
