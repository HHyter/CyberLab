# CyberLab network topology

**Status:** Reference inventory; the addresses below are from supplied diagrams/configuration and have not all been verified inside guests. Do not change a VM NIC, route, NAT, firewall, or host adapter from this document alone.

## Unresolved Metasploitable2 address

This file and the supplied topology image place Metasploitable2 at `192.168.184.30` on VMnet1. `docs/02-architecture.md` specifies `192.168.200.10` on an isolated VMware LAN segment with no gateway. These descriptions conflict. Keep both as recorded evidence and obtain the user's decision before any lab setup; the security specification favors isolation.

## Address plan

| Segment | Host adapter | VM address | Role |
|---|---|---|---|
| VirtualBox Host-only `192.168.250.0/24` | Windows Host `192.168.250.1` | Kali Linux `192.168.250.10` | Attack Simulator |
| VMware VMnet1 `192.168.184.0/24` | Windows Host `192.168.184.1` | Ubuntu/Wazuh `192.168.184.10` | Wazuh Manager |
| VMware VMnet1 `192.168.184.0/24` | Windows Host `192.168.184.1` | CentOS `192.168.184.20` | Monitored Server |
| VMware VMnet1 `192.168.184.0/24` | Windows Host `192.168.184.1` | Metasploitable2 `192.168.184.30` | Vulnerable Server |

Internet/Wi-Fi is the Windows Host uplink. Do not bridge the vulnerable guest network to the physical LAN as part of this design.

## Current host observations

- VirtualBox Host-Only Ethernet Adapter #2 is Up at `192.168.250.1/24`; DHCP is disabled.
- VMware `vmnet1` is a host-only network on `192.168.184.0/24`; Windows Host is at `192.168.184.1`.
- VMware reports DHCP enabled on VMnet1. Check the lease pool before assigning static guest addresses.
- The two host-only networks are separate and have no direct route configured by CyberLab Manager.
- Guest addresses above follow the supplied topology diagram; they have not been queried inside each guest.

## Security integration direction

The legacy push procedure in `docs/wazuh-ingest.md` is not an approved network configuration guide. The target integration is a host-initiated read-only collector; the backend remains local and is not exposed to guest networks. Any Wazuh/VM/network change requires explicit approval.

Kali is on a different subnet. It cannot directly reach CentOS or Metasploitable2 in the supplied design. Any controlled lab route requires a separately approved plan and verified isolation. CyberLab Manager does not create that route.
