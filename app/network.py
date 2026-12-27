"""Automatic Windows network interface & private IPv4 discovery."""

from __future__ import annotations

import ipaddress
import os
import socket
import subprocess
import threading
import time
from dataclasses import dataclass


VIRTUAL_KEYWORDS = (
    "loopback",
    "vethernet",
    "hyper-v",
    "wsl",
    "vmware",
    "virtualbox",
    "vbox",
    "tailscale",
    "wireguard",
    "zerotier",
    "tap-windows",
    "tun",
    "bluetooth",
    "npcap",
    "pseudo",
)


@dataclass(frozen=True)
class NetworkInterface:
    name: str
    description: str
    kind: str  # "wifi", "ethernet", "other"
    ip: str
    has_gateway: bool
    is_preferred: bool = False


def is_usable_private_ipv4(ip_str: str) -> bool:
    """Return True if ip_str is a routable RFC1918 private IPv4 address (not loopback/APIPA)."""
    try:
        addr = ipaddress.IPv4Address(ip_str)
    except ValueError:
        return False
    if addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_unspecified:
        return False
    return addr.is_private


def is_virtual_adapter(name: str, description: str = "") -> bool:
    """Return True if adapter name/description matches known virtual/VPN interfaces."""
    combined = f"{name} {description}".lower()
    return any(kw in combined for kw in VIRTUAL_KEYWORDS)


def classify_adapter_kind(name: str, description: str = "") -> str:
    combined = f"{name} {description}".lower()
    if any(k in combined for k in ("wi-fi", "wifi", "wlan", "wireless", "802.11")):
        return "wifi"
    if any(k in combined for k in ("ethernet", "eth", "lan", "realtek", "intel(r) i2", "gigabit")):
        return "ethernet"
    return "other"


def rank_interfaces(candidates: list[NetworkInterface]) -> list[NetworkInterface]:
    """Filter unusable/virtual interfaces and mark the best preferred shop LAN interface."""
    usable: list[NetworkInterface] = []
    for iface in candidates:
        if not is_usable_private_ipv4(iface.ip):
            continue
        if is_virtual_adapter(iface.name, iface.description):
            continue
        usable.append(iface)

    if not usable:
        return []

    def score(iface: NetworkInterface) -> tuple[int, int, int]:
        gw_score = 100 if iface.has_gateway else 0
        kind_score = {"wifi": 20, "ethernet": 15, "other": 5}.get(iface.kind, 0)
        # Slight preference for 192.168.x.x / 10.x.x.x shop routers over 172.16-31.x.x
        subnet_score = 3 if iface.ip.startswith("192.168.") else (2 if iface.ip.startswith("10.") else 1)
        return (gw_score, kind_score, subnet_score)

    best = max(usable, key=score)
    ranked: list[NetworkInterface] = []
    for iface in sorted(usable, key=score, reverse=True):
        ranked.append(
            NetworkInterface(
                name=iface.name,
                description=iface.description,
                kind=iface.kind,
                ip=iface.ip,
                has_gateway=iface.has_gateway,
                is_preferred=(iface.ip == best.ip and iface.name == best.name),
            )
        )
    return ranked


def _parse_ipconfig_output(text: str) -> list[NetworkInterface]:
    """Parse `ipconfig` output on Windows into NetworkInterface candidates."""
    candidates: list[NetworkInterface] = []
    current_name = ""
    current_ips: list[str] = []
    has_gateway = False
    disconnected = False

    def flush() -> None:
        if current_name and current_ips and not disconnected:
            kind = classify_adapter_kind(current_name)
            for ip in current_ips:
                candidates.append(
                    NetworkInterface(
                        name=current_name,
                        description=current_name,
                        kind=kind,
                        ip=ip,
                        has_gateway=has_gateway,
                    )
                )

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line:
            continue
        if not line.startswith(" ") and line.endswith(":"):
            flush()
            current_name = line[:-1].strip()
            # Strip Windows prefix like "Wireless LAN adapter Wi-Fi" -> "Wi-Fi"
            for prefix in ("Wireless LAN adapter ", "Ethernet adapter ", "Unknown adapter "):
                if current_name.startswith(prefix):
                    current_name = current_name[len(prefix):]
            current_ips = []
            has_gateway = False
            disconnected = False
            continue

        stripped = line.strip()
        lower = stripped.lower()
        if "media disconnected" in lower:
            disconnected = True
        elif lower.startswith("ipv4 address") or lower.startswith("ip address"):
            if ":" in stripped:
                ip_part = stripped.split(":", 1)[1].strip()
                ip_clean = ip_part.split("(", 1)[0].strip()
                if ip_clean:
                    current_ips.append(ip_clean)
        elif lower.startswith("default gateway"):
            if ":" in stripped:
                gw_part = stripped.split(":", 1)[1].strip()
                if gw_part and gw_part != "::":
                    has_gateway = True

    flush()
    return candidates


def _socket_fallback_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


_NET_CACHE_LOCK = threading.Lock()
_NET_CACHE_TS = 0.0
_NET_CACHE_VALUE: list[NetworkInterface] = []
_NET_CACHE_TTL_SECONDS = 5.0


def discover_network_interfaces(force_refresh: bool = False) -> list[NetworkInterface]:
    """Discover and rank all usable private IPv4 interfaces on this Windows host (5s TTL cache)."""
    global _NET_CACHE_TS, _NET_CACHE_VALUE
    now = time.monotonic()
    with _NET_CACHE_LOCK:
        if not force_refresh and _NET_CACHE_VALUE and (now - _NET_CACHE_TS) < _NET_CACHE_TTL_SECONDS:
            return list(_NET_CACHE_VALUE)

    result: list[NetworkInterface] = []
    if os.name == "nt":
        try:
            proc = subprocess.run(
                ["ipconfig"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=0x08000000,
            )
            if proc.returncode == 0 and proc.stdout:
                result = rank_interfaces(_parse_ipconfig_output(proc.stdout))
        except Exception:
            pass

    if not result:
        fallback = _socket_fallback_ip()
        if is_usable_private_ipv4(fallback):
            result = [
                NetworkInterface(
                    name="Primary LAN",
                    description="Primary LAN",
                    kind="other",
                    ip=fallback,
                    has_gateway=True,
                    is_preferred=True,
                )
            ]

    with _NET_CACHE_LOCK:
        _NET_CACHE_TS = time.monotonic()
        _NET_CACHE_VALUE = list(result)
    return result


def get_preferred_lan_ip() -> tuple[str, str, list[NetworkInterface]]:
    """Return (preferred_ip, preferred_interface_name, all_usable_interfaces)."""
    interfaces = discover_network_interfaces()
    if not interfaces:
        return "127.0.0.1", "Loopback (Offline)", []
    pref = next((i for i in interfaces if i.is_preferred), interfaces[0])
    return pref.ip, pref.name, interfaces
