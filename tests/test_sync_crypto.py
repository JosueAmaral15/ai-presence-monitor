from __future__ import annotations

import json
import unittest
from dataclasses import replace

from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    DevicePublicIdentity,
    EncryptedSyncEnvelope,
    InvalidSyncEnvelopeError,
    SyncAuthenticationError,
    SyncReplayError,
    derive_sync_record_id,
    open_sync_record,
    seal_sync_record,
)


class SyncCryptoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.record_id = derive_sync_record_id(self.sender.device_id, "message-1")

    def test_public_identity_round_trip_is_strict(self) -> None:
        public = self.sender.public_identity()

        restored = DevicePublicIdentity.from_dict(public.to_dict())

        self.assertEqual(restored, public)
        with self.assertRaisesRegex(InvalidSyncEnvelopeError, "fields"):
            DevicePublicIdentity.from_dict({**public.to_dict(), "private": "no"})

    def test_envelope_round_trip_and_json_are_deterministic(self) -> None:
        plaintext = json.dumps(
            {
                "conversation": "session-one",
                "content": "continue with the task",
            },
            sort_keys=True,
        ).encode()
        envelope = seal_sync_record(
            plaintext,
            record_id=self.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=123456,
        )

        restored = EncryptedSyncEnvelope.from_json(envelope.to_json())
        opened = open_sync_record(
            restored,
            recipient=self.recipient,
            trusted_sender=self.sender.public_identity(),
        )

        self.assertEqual(opened, plaintext)
        self.assertNotIn("continue with the task", envelope.to_json())
        self.assertEqual(restored.to_json(), envelope.to_json())

    def test_wrong_recipient_and_unapproved_sender_fail_closed(self) -> None:
        envelope = seal_sync_record(
            b"secret",
            record_id=self.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
        )

        with self.assertRaisesRegex(SyncAuthenticationError, "another device"):
            open_sync_record(
                envelope,
                recipient=DevicePrivateIdentity.generate(),
                trusted_sender=self.sender.public_identity(),
            )
        with self.assertRaisesRegex(SyncAuthenticationError, "approved device"):
            open_sync_record(
                envelope,
                recipient=self.recipient,
                trusted_sender=DevicePrivateIdentity.generate().public_identity(),
            )

    def test_signed_metadata_and_ciphertext_tampering_are_rejected(self) -> None:
        envelope = seal_sync_record(
            b"secret",
            record_id=self.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
        )
        changed_record = replace(envelope, record_id="0" * 64)
        changed_ciphertext = replace(
            envelope,
            ciphertext=("A" if envelope.ciphertext[0] != "A" else "B")
            + envelope.ciphertext[1:],
        )

        for changed in (changed_record, changed_ciphertext):
            with self.subTest(field=changed):
                with self.assertRaisesRegex(SyncAuthenticationError, "signature"):
                    open_sync_record(
                        changed,
                        recipient=self.recipient,
                        trusted_sender=self.sender.public_identity(),
                    )

    def test_duplicate_record_is_rejected_before_decryption(self) -> None:
        envelope = seal_sync_record(
            b"secret",
            record_id=self.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
        )

        with self.assertRaisesRegex(SyncReplayError, "already imported"):
            open_sync_record(
                envelope,
                recipient=self.recipient,
                trusted_sender=self.sender.public_identity(),
                known_record_ids={self.record_id},
            )

    def test_invalid_versions_encodings_and_plaintext_bounds_are_rejected(self) -> None:
        envelope = seal_sync_record(
            b"secret",
            record_id=self.record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
        )

        with self.assertRaisesRegex(InvalidSyncEnvelopeError, "version"):
            EncryptedSyncEnvelope.from_dict({**envelope.to_dict(), "version": 2})
        with self.assertRaisesRegex(InvalidSyncEnvelopeError, "nonce encoding"):
            EncryptedSyncEnvelope.from_dict({**envelope.to_dict(), "nonce": "***"})
        with self.assertRaisesRegex(InvalidSyncEnvelopeError, "plaintext"):
            seal_sync_record(
                b"",
                record_id=self.record_id,
                sender=self.sender,
                recipient=self.recipient.public_identity(),
            )


if __name__ == "__main__":
    unittest.main()
