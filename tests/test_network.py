"""Unit tests for automatic Windows network & private IPv4 discovery."""

from __future__ import annotations

from app.network import (
    NetworkInterface,
    _parse_ipconfig_output,
    is_usable_private_ipv4,
    is_virtual_adapter,
    rank_interfaces,
)


SAMPLE_IPCONFIG = """
Windows IP Configuration

Ethernet adapter vEthernet (Default Switch):

   Connection-specific DNS Suffix  . :
   Link-local IPv6 Address . . . . . : fe80::1
   IPv4 Address. . . . . . . . . . . : 172.25.160.1(Preferred)
   Subnet Mask . . . . . . . . . . . : 255.255.240.0
   Default Gateway . . . . . . . . . :

Ethernet adapter Ethernet:

   Media State . . . . . . . . . . . : Media disconnected
   Connection-specific DNS Suffix  . :

Wireless LAN adapter Wi-Fi:

   Connection-specific DNS Suffix  . : home
   IPv4 Address. . . . . . . . . . . : 192.168.2.5(Preferred)
   Subnet Mask . . . . . . . . . . . : 255.255.255.0
   Default Gateway . . . . . . . . . : 192.168.2.1

Unknown adapter Tailscale:

   IPv4 Address. . . . . . . . . . . : 100.64.10.2(Preferred)
   Default Gateway . . . . . . . . . :
"""


def test_ip_filtering_and_virtual_detection():
    assert is_usable_private_ipv4("192.168.2.5") is True
    assert is_usable_private_ipv4("10.0.0.15") is True
    assert is_usable_private_ipv4("172.16.5.20") is True
    assert is_usable_private_ipv4("127.0.0.1") is False
    assert is_usable_private_ipv4("169.254.10.5") is False
    assert is_usable_private_ipv4("8.8.8.8") is False

    assert is_virtual_adapter("vEthernet (WSL)") is True
    assert is_virtual_adapter("Wi-Fi") is False


def test_parse_and_rank_prefers_active_wifi_with_gateway():
    parsed = _parse_ipconfig_output(SAMPLE_IPCONFIG)
    ranked = rank_interfaces(parsed)
    assert len(ranked) == 1
    assert ranked[0].name == "Wi-Fi"
    assert ranked[0].ip == "192.168.2.5"
    assert ranked[0].kind == "wifi"
    assert ranked[0].is_preferred is True


def test_rank_prefers_gateway_adapter_over_isolated_adapter():
    candidates = [
        NetworkInterface("Ethernet 2", "", "ethernet", "192.168.56.1", has_gateway=False),
        NetworkInterface("Wi-Fi", "", "wifi", "192.168.1.42", has_gateway=True),
    ]
    ranked = rank_interfaces(candidates)
    assert ranked[0].ip == "192.168.1.42"
    assert ranked[0].is_preferred is True
    assert ranked[1].is_preferred is False
