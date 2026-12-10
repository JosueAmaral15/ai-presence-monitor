from __future__ import annotations

import unittest

from ai_presence_monitor.sync_crypto import (
    DevicePrivateIdentity,
    derive_sync_record_id,
    seal_sync_record,
)
from ai_presence_monitor.sync_relay import (
    InMemoryRelayRepository,
    RelayAuthorizationError,
    RelayConflictError,
    RelayError,
    RelayPolicy,
    RelayQuotaError,
    RelayService,
)


class SyncRelayTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sender = DevicePrivateIdentity.generate()
        self.recipient = DevicePrivateIdentity.generate()
        self.other = DevicePrivateIdentity.generate()
        self.repository = InMemoryRelayRepository()
        self.service = RelayService(self.repository)

    def envelope(self, suffix: str, content: bytes | None = None):
        record_id = derive_sync_record_id(self.sender.device_id, f"message-{suffix}")
        return seal_sync_record(
            content or f"private relay message {suffix}".encode(),
            record_id=record_id,
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=1_000,
        )

    def test_authenticated_ownership_and_recipient_scope(self) -> None:
        envelope = self.envelope("one")
        with self.assertRaisesRegex(RelayAuthorizationError, "not the sender"):
            self.service.upload(
                authenticated_device_id=self.other.device_id,
                envelope=envelope,
                now_ms=2_000,
            )

        stored = self.service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=envelope,
            now_ms=2_000,
        )

        self.assertEqual(
            self.service.pull(
                authenticated_device_id=self.recipient.device_id,
                now_ms=3_000,
            ).items,
            (stored,),
        )
        self.assertEqual(
            self.service.pull(
                authenticated_device_id=self.other.device_id,
                now_ms=3_000,
            ).items,
            (),
        )
        self.assertFalse(
            self.service.acknowledge(
                authenticated_device_id=self.other.device_id,
                record_id=envelope.record_id,
                now_ms=3_000,
            )
        )

    def test_duplicate_is_idempotent_but_conflicting_ciphertext_fails(self) -> None:
        first = self.envelope("one")
        duplicate = self.service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=first,
            now_ms=2_000,
        )

        repeated = self.service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=first,
            now_ms=3_000,
        )
        conflicting = self.envelope("one")

        self.assertEqual(repeated, duplicate)
        self.assertNotEqual(conflicting, first)
        with self.assertRaisesRegex(RelayConflictError, "different ciphertext"):
            self.service.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=conflicting,
                now_ms=3_000,
            )

    def test_pull_pagination_is_stable_and_recipient_scoped(self) -> None:
        uploaded = [
            self.service.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=self.envelope(str(index)),
                now_ms=2_000 + index,
            )
            for index in range(3)
        ]

        first = self.service.pull(
            authenticated_device_id=self.recipient.device_id,
            limit=2,
            now_ms=3_000,
        )
        second = self.service.pull(
            authenticated_device_id=self.recipient.device_id,
            cursor=first.next_cursor,
            limit=2,
            now_ms=3_000,
        )

        self.assertEqual(first.items, tuple(uploaded[:2]))
        self.assertIsNotNone(first.next_cursor)
        self.assertEqual(second.items, (uploaded[2],))
        self.assertIsNone(second.next_cursor)
        with self.assertRaisesRegex(RelayError, "cursor"):
            self.service.pull(
                authenticated_device_id=self.recipient.device_id,
                cursor="not-a-cursor",
            )

    def test_quota_acknowledgement_retention_and_purge(self) -> None:
        service = RelayService(
            self.repository,
            policy=RelayPolicy(
                max_pending_per_recipient=1,
                retention_seconds=1,
            ),
        )
        first = self.envelope("one")
        second = self.envelope("two")
        service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=first,
            now_ms=2_000,
        )
        with self.assertRaisesRegex(RelayQuotaError, "quota"):
            service.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=second,
                now_ms=2_100,
            )

        self.assertTrue(
            service.acknowledge(
                authenticated_device_id=self.recipient.device_id,
                record_id=first.record_id,
                now_ms=2_200,
            )
        )
        self.assertTrue(
            service.acknowledge(
                authenticated_device_id=self.recipient.device_id,
                record_id=first.record_id,
                now_ms=2_300,
            )
        )
        service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=second,
            now_ms=2_400,
        )
        self.assertEqual(
            [item.envelope.record_id for item in service.pull(
                authenticated_device_id=self.recipient.device_id,
                now_ms=2_500,
            ).items],
            [second.record_id],
        )
        self.assertEqual(service.purge_expired(now_ms=3_500), 2)
        retried = service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=first,
            now_ms=3_600,
        )
        self.assertEqual(retried.sequence, 3)

    def test_relay_repository_never_receives_plaintext(self) -> None:
        marker = b"PLAINTEXT-MUST-NOT-REACH-RELAY"
        envelope = self.envelope("private", marker)
        self.service.upload(
            authenticated_device_id=self.sender.device_id,
            envelope=envelope,
            now_ms=2_000,
        )

        serialized = "\n".join(self.repository.serialized_envelopes())

        self.assertNotIn(marker.decode(), serialized)

    def test_invalid_policy_future_clock_and_size_fail_closed(self) -> None:
        with self.assertRaises(RelayError):
            RelayPolicy(retention_seconds=31 * 24 * 60 * 60)
        future = seal_sync_record(
            b"future",
            record_id=derive_sync_record_id(self.sender.device_id, "future-message"),
            sender=self.sender,
            recipient=self.recipient.public_identity(),
            created_at_ms=300_001,
        )
        with self.assertRaisesRegex(RelayError, "future"):
            self.service.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=future,
                now_ms=0,
            )
        tiny = RelayService(
            InMemoryRelayRepository(),
            policy=RelayPolicy(max_envelope_bytes=1),
        )
        with self.assertRaisesRegex(RelayQuotaError, "size"):
            tiny.upload(
                authenticated_device_id=self.sender.device_id,
                envelope=self.envelope("large"),
                now_ms=2_000,
            )


if __name__ == "__main__":
    unittest.main()
