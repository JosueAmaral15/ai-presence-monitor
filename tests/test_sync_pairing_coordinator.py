from __future__ import annotations

import stat
import tempfile
import unittest
from pathlib import Path

from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import (
    PairingCommitStore,
    PairingReplayStore,
    PendingPairingCommit,
    SyncIdentityError,
    TrustedPeerStore,
)
from ai_presence_monitor.sync_pairing import (
    create_pairing_acceptance,
    create_pairing_invitation,
    pairing_safety_code,
)
from ai_presence_monitor.sync_pairing_coordinator import (
    PairingCommitCoordinator,
    PairingCoordinatorError,
)


class FailMarkOnceReplay:
    def __init__(self, delegate: PairingReplayStore):
        self.delegate = delegate
        self.failed = False

    def is_used(self, pairing_id: str) -> bool:
        return self.delegate.is_used(pairing_id)

    def mark_used(self, pairing_id: str) -> None:
        if not self.failed:
            self.failed = True
            raise RuntimeError("simulated replay write failure")
        self.delegate.mark_used(pairing_id)


class FailClearOncePending:
    def __init__(self, delegate: PairingCommitStore):
        self.delegate = delegate
        self.failed = False

    def load(self):
        return self.delegate.load()

    def stage(self, pending):
        return self.delegate.stage(pending)

    def clear(self, pairing_id: str) -> None:
        if not self.failed:
            self.failed = True
            raise RuntimeError("simulated pending clear failure")
        self.delegate.clear(pairing_id)


class PairingCommitCoordinatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.inviter = DevicePrivateIdentity.generate()
        self.receiver = DevicePrivateIdentity.generate()
        self.invitation = create_pairing_invitation(
            self.inviter,
            ttl_seconds=60,
            now_ms=1_000,
        )
        self.code = pairing_safety_code(
            self.invitation,
            self.receiver.public_identity(),
        )
        self.acceptance = create_pairing_acceptance(
            self.invitation,
            self.receiver,
            confirmed_safety_code=self.code,
            now_ms=2_000,
        )

    def coordinator(
        self,
        name: str,
        *,
        replay=None,
    ) -> tuple[
        PairingCommitCoordinator,
        TrustedPeerStore,
        PairingReplayStore,
        PairingCommitStore,
    ]:
        root = self.root / name
        peers = TrustedPeerStore(root / "peers.json")
        durable_replay = PairingReplayStore(root / "replay.json")
        pending = PairingCommitStore(root / "pending.json")
        coordinator = PairingCommitCoordinator(
            peers=peers,
            replay=replay or durable_replay,
            pending=pending,
            lock_path=root / "pairing.lock",
        )
        return coordinator, peers, durable_replay, pending

    def test_both_devices_commit_only_the_verified_remote_identity(self) -> None:
        receiver_side, receiver_peers, receiver_replay, receiver_pending = (
            self.coordinator("receiver")
        )
        inviter_side, inviter_peers, inviter_replay, inviter_pending = (
            self.coordinator("inviter")
        )

        approved_inviter = receiver_side.approve_inviter(
            self.invitation,
            self.acceptance,
            local_receiver=self.receiver,
            confirmed_safety_code=self.code,
            display_name="Office PC",
            now_ms=3_000,
        )
        approved_receiver = inviter_side.approve_receiver(
            self.invitation,
            self.acceptance,
            local_inviter=self.inviter,
            confirmed_safety_code=self.code,
            display_name="Notebook",
            now_ms=3_000,
        )

        self.assertEqual(approved_inviter.identity, self.inviter.public_identity())
        self.assertEqual(approved_receiver.identity, self.receiver.public_identity())
        self.assertEqual(
            receiver_peers.get(self.inviter.device_id),
            approved_inviter,
        )
        self.assertEqual(
            inviter_peers.get(self.receiver.device_id),
            approved_receiver,
        )
        self.assertTrue(receiver_replay.is_used(self.invitation.pairing_id))
        self.assertTrue(inviter_replay.is_used(self.invitation.pairing_id))
        self.assertIsNone(receiver_pending.load())
        self.assertIsNone(inviter_pending.load())

    def test_interrupted_replay_write_recovers_without_reapproving_keys(self) -> None:
        root = self.root / "recovery"
        peers = TrustedPeerStore(root / "peers.json")
        replay = PairingReplayStore(root / "replay.json")
        pending = PairingCommitStore(root / "pending.json")
        interrupted = PairingCommitCoordinator(
            peers=peers,
            replay=FailMarkOnceReplay(replay),
            pending=pending,
            lock_path=root / "pairing.lock",
        )

        with self.assertRaisesRegex(RuntimeError, "replay write"):
            interrupted.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )

        durable_peer = peers.get(self.receiver.device_id)
        self.assertIsNotNone(durable_peer)
        self.assertFalse(replay.is_used(self.invitation.pairing_id))
        staged = pending.load()
        self.assertIsNotNone(staged)
        staged_text = (root / "pending.json").read_text()
        self.assertNotIn(self.invitation.secret, staged_text)
        self.assertNotIn(self.acceptance.proof, staged_text)
        self.assertNotIn(self.receiver.signing_private_key.hex(), staged_text)

        recovered = PairingCommitCoordinator(
            peers=peers,
            replay=replay,
            pending=pending,
            lock_path=root / "pairing.lock",
        ).recover_pending()

        self.assertEqual(recovered, durable_peer)
        self.assertTrue(replay.is_used(self.invitation.pairing_id))
        self.assertIsNone(pending.load())

    def test_recovery_clears_intent_after_uncertain_completed_replay(self) -> None:
        root = self.root / "clear-recovery"
        peers = TrustedPeerStore(root / "peers.json")
        replay = PairingReplayStore(root / "replay.json")
        pending = PairingCommitStore(root / "pending.json")
        interrupted = PairingCommitCoordinator(
            peers=peers,
            replay=replay,
            pending=FailClearOncePending(pending),
            lock_path=root / "pairing.lock",
        )

        with self.assertRaisesRegex(RuntimeError, "pending clear"):
            interrupted.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )
        self.assertTrue(replay.is_used(self.invitation.pairing_id))
        self.assertIsNotNone(pending.load())

        recovered = PairingCommitCoordinator(
            peers=peers,
            replay=replay,
            pending=pending,
            lock_path=root / "pairing.lock",
        ).recover_pending()

        self.assertIsNotNone(recovered)
        self.assertIsNone(pending.load())

    def test_failed_peer_approval_does_not_consume_replay(self) -> None:
        coordinator, peers, replay, pending = self.coordinator("revoked")
        peers.approve(
            self.receiver.public_identity(),
            display_name="Notebook",
            now_ms=500,
        )
        peers.revoke(self.receiver.device_id, now_ms=750)

        with self.assertRaisesRegex(SyncIdentityError, "new device identity"):
            coordinator.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )

        self.assertFalse(replay.is_used(self.invitation.pairing_id))
        self.assertIsNotNone(pending.load())

    def test_completed_pairing_replay_and_wrong_local_identity_fail_closed(self) -> None:
        coordinator, _, _, _ = self.coordinator("closed")
        coordinator.approve_receiver(
            self.invitation,
            self.acceptance,
            local_inviter=self.inviter,
            confirmed_safety_code=self.code,
            display_name="Notebook",
            now_ms=3_000,
        )

        with self.assertRaisesRegex(PairingCoordinatorError, "already completed"):
            coordinator.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=4_000,
            )
        with self.assertRaisesRegex(PairingCoordinatorError, "local inviter"):
            self.coordinator("wrong")[0].approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=DevicePrivateIdentity.generate(),
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )

    def test_unsafe_lock_permissions_fail_closed(self) -> None:
        coordinator, _, _, _ = self.coordinator("unsafe")
        lock_path = self.root / "unsafe" / "pairing.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_path.write_text("")
        lock_path.chmod(0o644)

        with self.assertRaisesRegex(PairingCoordinatorError, "permissions"):
            coordinator.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )
        self.assertEqual(stat.S_IMODE(lock_path.stat().st_mode), 0o644)

    def test_conflicting_pending_pairing_requires_explicit_recovery(self) -> None:
        coordinator, _, _, pending = self.coordinator("conflict")
        pending.stage(
            PendingPairingCommit(
                pairing_id="0" * 32,
                role="receiver",
                peer_identity=self.receiver.public_identity(),
                display_name="Earlier pairing",
                approved_at_ms=500,
            )
        )

        with self.assertRaisesRegex(PairingCoordinatorError, "recovered first"):
            coordinator.approve_receiver(
                self.invitation,
                self.acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=self.code,
                display_name="Notebook",
                now_ms=3_000,
            )

    def test_self_pairing_fails_closed(self) -> None:
        invitation = create_pairing_invitation(
            self.inviter,
            ttl_seconds=60,
            now_ms=1_000,
        )
        code = pairing_safety_code(invitation, self.inviter.public_identity())
        acceptance = create_pairing_acceptance(
            invitation,
            self.inviter,
            confirmed_safety_code=code,
            now_ms=2_000,
        )

        with self.assertRaisesRegex(PairingCoordinatorError, "itself"):
            self.coordinator("self")[0].approve_receiver(
                invitation,
                acceptance,
                local_inviter=self.inviter,
                confirmed_safety_code=code,
                display_name="Same device",
                now_ms=3_000,
            )


if __name__ == "__main__":
    unittest.main()
