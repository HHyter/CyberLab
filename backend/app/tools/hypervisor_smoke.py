"""Run a read-only local hypervisor detection and inventory smoke check."""

import asyncio
from collections import Counter

from ..integrations.hypervisor_adapters import create_adapters

_SAFE_VMWARE_STATE_REASONS = frozenset(
    {
        "listed-running",
        "powered-off-no-lock-or-suspend-state",
        "suspend-state-file-present",
        "not-in-running-list",
        "vmware-lock-marker-present",
        "suspend-state-file-missing",
        "suspend-state-path-invalid",
        "unreferenced-suspend-state-present",
        "provider-inventory-incomplete",
        "vm-state-probe-inaccessible",
        "vm-state-probe-incomplete",
        "vmx-identity-unverified",
    }
)


async def smoke() -> None:
    for provider, adapter in create_adapters().items():
        info = await adapter.detect()
        if not info.available:
            print(f"{provider.value}: unavailable ({info.reason or 'provider_unavailable'})")
            continue
        snapshot = await adapter.discover()
        states = Counter(item.state.value for item in snapshot.observations)
        state_summary = ", ".join(f"{state}={count}" for state, count in sorted(states.items())) or "no configured VMs"
        evidence_summary = ""
        if provider.value == "vmware" and snapshot.observations:
            reasons = Counter(
                item.raw_state if item.raw_state in _SAFE_VMWARE_STATE_REASONS else "other"
                for item in snapshot.observations
            )
            evidence_summary = "; state-evidence=" + ", ".join(
                f"{reason}={count}" for reason, count in sorted(reasons.items())
            )
        print(
            f"{provider.value}: available version={info.version}; "
            f"inventory={len(snapshot.observations)}; complete={snapshot.complete}; "
            f"{state_summary}{evidence_summary}"
        )


def main() -> None:
    # The standalone diagnostics command must use the same ignored local
    # provider settings as the backend process.
    from ..core.config import load_dotenv

    load_dotenv()
    asyncio.run(smoke())


if __name__ == "__main__":
    main()
