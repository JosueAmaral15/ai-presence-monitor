from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import user_config_dir, user_state_dir
from .store import PresenceStore
from .sync_engine import SyncEngine
from .sync_errors import SyncConfigurationError
from .sync_identity import EncryptedDeviceIdentityStore, TrustedPeerStore
from .sync_journal import SyncJournal
from .sync_relay_http_client import RelayHttpTransport
from .sync_relay_profile import EncryptedRelayProfileStore
from .sync_service import SyncApplicationService


class SyncRuntimeError(SyncConfigurationError):
    pass


@dataclass(frozen=True)
class SyncRuntimePaths:
    identity: Path
    peers: Path
    pairing_replay: Path
    pairing_pending: Path
    pairing_lock: Path
    relay_profile: Path
    journal: Path

    @classmethod
    def for_user(
        cls,
        *,
        config_dir: Path | None = None,
        state_dir: Path | None = None,
    ) -> SyncRuntimePaths:
        config_root = (config_dir or user_config_dir()) / "sync"
        state_root = (state_dir or user_state_dir()) / "sync"
        return cls(
            identity=config_root / "device-identity.json",
            peers=config_root / "trusted-peers.json",
            pairing_replay=config_root / "pairing-replay.json",
            pairing_pending=config_root / "pairing-pending.json",
            pairing_lock=state_root / "pairing.lock",
            relay_profile=config_root / "relay-profile.json",
            journal=state_root / "journal.db",
        )


class SyncRuntimeFactory:
    def __init__(self, paths: SyncRuntimePaths):
        self.paths = paths

    def build(
        self,
        *,
        chat_store: PresenceStore,
        identity_passphrase: str,
        relay_profile_passphrase: str,
    ) -> SyncApplicationService:
        identity = EncryptedDeviceIdentityStore(self.paths.identity).load(
            identity_passphrase
        )
        profile = EncryptedRelayProfileStore(self.paths.relay_profile).load(
            relay_profile_passphrase
        )
        if identity.device_id != profile.device_id:
            raise SyncRuntimeError(
                "Relay profile device ID does not match the local identity."
            )
        peers = TrustedPeerStore(self.paths.peers)
        journal = SyncJournal(self.paths.journal)
        relay = RelayHttpTransport(
            profile.origin,
            profile.token,
            device_id=profile.device_id,
        )
        engine = SyncEngine(
            identity=identity,
            peers=peers,
            journal=journal,
            relay=relay,
        )
        return SyncApplicationService(
            engine=engine,
            journal=journal,
            chat_store=chat_store,
        )
