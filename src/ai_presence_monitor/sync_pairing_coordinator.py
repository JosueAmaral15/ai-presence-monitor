from __future__ import annotations

import os
import stat
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Protocol

from .sync_crypto import DevicePrivateIdentity, DevicePublicIdentity
from .sync_errors import SyncConfigurationError
from .sync_identity import (
    PendingPairingCommit,
    TrustedPeer,
)
from .sync_pairing import (
    PairingAcceptance,
    PairingInvitation,
    verify_pairing_acceptance,
)


class PairingCoordinatorError(SyncConfigurationError):
    pass


class PeerRegistry(Protocol):
    def approve(
        self,
        identity: DevicePublicIdentity,
        *,
        display_name: str,
        now_ms: int | None = None,
    ) -> TrustedPeer:
        ...


class ReplayRegistry(Protocol):
    def is_used(self, pairing_id: str) -> bool:
        ...

    def mark_used(self, pairing_id: str) -> None:
        ...


class PendingCommitRegistry(Protocol):
    def load(self) -> PendingPairingCommit | None:
        ...

    def stage(self, pending: PendingPairingCommit) -> PendingPairingCommit:
        ...

    def clear(self, pairing_id: str) -> None:
        ...


class PairingCommitCoordinator:
    def __init__(
        self,
        *,
        peers: PeerRegistry,
        replay: ReplayRegistry,
        pending: PendingCommitRegistry,
        lock_path: Path,
    ):
        self.peers = peers
        self.replay = replay
        self.pending = pending
        self.lock_path = lock_path.expanduser()

    def approve_inviter(
        self,
        invitation: PairingInvitation,
        acceptance: PairingAcceptance,
        *,
        local_receiver: DevicePrivateIdentity,
        confirmed_safety_code: str,
        display_name: str,
        now_ms: int | None = None,
    ) -> TrustedPeer:
        verified_receiver = verify_pairing_acceptance(
            invitation,
            acceptance,
            confirmed_safety_code=confirmed_safety_code,
            now_ms=now_ms,
        )
        if verified_receiver != local_receiver.public_identity():
            raise PairingCoordinatorError(
                "Pairing acceptance does not belong to the local receiver."
            )
        if invitation.inviter.device_id == local_receiver.device_id:
            raise PairingCoordinatorError("A device cannot pair with itself.")
        return self._commit(
            pairing_id=invitation.pairing_id,
            role="inviter",
            peer_identity=invitation.inviter,
            display_name=display_name,
            approved_at_ms=_timestamp(now_ms),
        )

    def approve_receiver(
        self,
        invitation: PairingInvitation,
        acceptance: PairingAcceptance,
        *,
        local_inviter: DevicePrivateIdentity,
        confirmed_safety_code: str,
        display_name: str,
        now_ms: int | None = None,
    ) -> TrustedPeer:
        if invitation.inviter != local_inviter.public_identity():
            raise PairingCoordinatorError(
                "Pairing invitation does not belong to the local inviter."
            )
        receiver = verify_pairing_acceptance(
            invitation,
            acceptance,
            confirmed_safety_code=confirmed_safety_code,
            now_ms=now_ms,
        )
        if receiver.device_id == local_inviter.device_id:
            raise PairingCoordinatorError("A device cannot pair with itself.")
        return self._commit(
            pairing_id=invitation.pairing_id,
            role="receiver",
            peer_identity=receiver,
            display_name=display_name,
            approved_at_ms=_timestamp(now_ms),
        )

    def recover_pending(self) -> TrustedPeer | None:
        with _exclusive_lock(self.lock_path):
            pending = self.pending.load()
            if pending is None:
                return None
            return self._finish_locked(pending)

    def _commit(
        self,
        *,
        pairing_id: str,
        role: str,
        peer_identity: DevicePublicIdentity,
        display_name: str,
        approved_at_ms: int,
    ) -> TrustedPeer:
        pending = PendingPairingCommit(
            pairing_id=pairing_id,
            role=role,
            peer_identity=peer_identity,
            display_name=display_name,
            approved_at_ms=approved_at_ms,
        )
        with _exclusive_lock(self.lock_path):
            if self.pending.load() is not None:
                raise PairingCoordinatorError(
                    "A pending pairing commit must be recovered first."
                )
            if self.replay.is_used(pairing_id):
                raise PairingCoordinatorError("Pairing invitation was already completed.")
            self.pending.stage(pending)
            return self._finish_locked(pending)

    def _finish_locked(self, pending: PendingPairingCommit) -> TrustedPeer:
        peer = self.peers.approve(
            pending.peer_identity,
            display_name=pending.display_name,
            now_ms=pending.approved_at_ms,
        )
        if not self.replay.is_used(pending.pairing_id):
            self.replay.mark_used(pending.pairing_id)
        self.pending.clear(pending.pairing_id)
        return peer


@contextmanager
def _exclusive_lock(path: Path) -> Iterator[None]:
    try:
        import fcntl
    except ImportError as exc:  # pragma: no cover - current product target is Linux
        raise PairingCoordinatorError(
            "Pairing serialization is unavailable on this platform."
        ) from exc
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent.is_symlink() or path.is_symlink():
        raise PairingCoordinatorError("Pairing lock path is unsafe.")
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    except OSError as exc:
        raise PairingCoordinatorError("Unable to open the pairing lock.") from exc
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) & 0o077:
            raise PairingCoordinatorError("Pairing lock permissions are unsafe.")
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)


def _timestamp(value: int | None) -> int:
    timestamp = int(time.time() * 1000) if value is None else value
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise PairingCoordinatorError("Pairing approval timestamp is invalid.")
    return timestamp
