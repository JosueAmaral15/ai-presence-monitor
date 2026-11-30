from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from ai_presence_monitor.sync_crypto import DevicePrivateIdentity
from ai_presence_monitor.sync_identity import PairingReplayStore, SyncIdentityError
from ai_presence_monitor.sync_pairing import (
    PairingAcceptance,
    PairingAuthenticationError,
    PairingError,
    PairingExpiredError,
    PairingInvitation,
    create_pairing_acceptance,
    create_pairing_invitation,
    pairing_safety_code,
    verify_pairing_acceptance,
    verify_pairing_invitation,
)


class SyncPairingTests(unittest.TestCase):
    def setUp(self) -> None:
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

    def test_mutual_pairing_round_trip_and_serialization(self) -> None:
        invitation = PairingInvitation.from_json(self.invitation.to_json())
        acceptance = create_pairing_acceptance(
            invitation,
            self.receiver,
            confirmed_safety_code=self.code,
            now_ms=2_000,
        )
        restored = PairingAcceptance.from_json(acceptance.to_json())

        peer = verify_pairing_acceptance(
            invitation,
            restored,
            confirmed_safety_code=self.code,
            now_ms=3_000,
        )

        self.assertEqual(peer, self.receiver.public_identity())
        self.assertNotIn(self.receiver.signing_private_key.hex(), acceptance.to_json())

    def test_invitation_and_acceptance_expiry_fail_closed(self) -> None:
        with self.assertRaises(PairingExpiredError):
            verify_pairing_invitation(self.invitation, now_ms=61_001)
        with self.assertRaises(PairingExpiredError):
            create_pairing_acceptance(
                self.invitation,
                self.receiver,
                confirmed_safety_code=self.code,
                now_ms=61_001,
            )

    def test_invalid_ttl_types_and_bounds_are_rejected(self) -> None:
        for ttl in (True, 0, -1, 3_601, 1.5):
            with self.subTest(ttl=ttl), self.assertRaises(PairingError):
                create_pairing_invitation(self.inviter, ttl_seconds=ttl)  # type: ignore[arg-type]

    def test_wrong_safety_code_tamper_and_mismatch_are_rejected(self) -> None:
        with self.assertRaisesRegex(PairingAuthenticationError, "safety code"):
            create_pairing_acceptance(
                self.invitation,
                self.receiver,
                confirmed_safety_code="00000-00000",
                now_ms=2_000,
            )
        acceptance = create_pairing_acceptance(
            self.invitation,
            self.receiver,
            confirmed_safety_code=self.code,
            now_ms=2_000,
        )
        tampered = replace(
            acceptance,
            proof=("A" if acceptance.proof[0] != "A" else "B") + acceptance.proof[1:],
        )
        with self.assertRaisesRegex(PairingAuthenticationError, "proof"):
            verify_pairing_acceptance(
                self.invitation,
                tampered,
                confirmed_safety_code=self.code,
                now_ms=3_000,
            )
        other_invitation = create_pairing_invitation(self.inviter, now_ms=1_000)
        with self.assertRaisesRegex(PairingAuthenticationError, "another ID"):
            verify_pairing_acceptance(
                other_invitation,
                acceptance,
                confirmed_safety_code=pairing_safety_code(
                    other_invitation,
                    acceptance.receiver,
                ),
                now_ms=3_000,
            )

    def test_invitation_signature_tamper_is_rejected(self) -> None:
        tampered = replace(self.invitation, expires_at_ms=99_999)
        with self.assertRaisesRegex(PairingAuthenticationError, "signature"):
            verify_pairing_invitation(tampered, now_ms=2_000)

    def test_pairing_replay_store_is_persistent_and_rejects_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairing-state.json"
            store = PairingReplayStore(path)

            self.assertFalse(store.is_used(self.invitation.pairing_id))
            store.mark_used(self.invitation.pairing_id)

            self.assertTrue(PairingReplayStore(path).is_used(self.invitation.pairing_id))
            with self.assertRaisesRegex(SyncIdentityError, "already used"):
                store.mark_used(self.invitation.pairing_id)


if __name__ == "__main__":
    unittest.main()
