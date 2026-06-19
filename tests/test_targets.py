import pytest

from arkamin.targets import order_ports, parse_ports, parse_targets


def test_single_ip():
    assert parse_targets("192.168.1.10") == ["192.168.1.10"]


def test_localhost_alias():
    assert parse_targets("localhost") == ["127.0.0.1"]


def test_last_octet_range():
    ips = parse_targets("192.168.1.1-3")
    assert ips == ["192.168.1.1", "192.168.1.2", "192.168.1.3"]


def test_full_ip_range_across_octet():
    ips = parse_targets("192.168.1.254-192.168.2.1")
    assert ips == ["192.168.1.254", "192.168.1.255",
                   "192.168.2.0", "192.168.2.1"]


def test_cidr_and_dedup():
    ips = parse_targets("192.168.1.0/30, 192.168.1.1")
    assert ips == ["192.168.1.1", "192.168.1.2"]  # /30 hosts, dup dropped


def test_comma_combo():
    ips = parse_targets("10.0.0.1, 10.0.0.5-6")
    assert ips == ["10.0.0.1", "10.0.0.5", "10.0.0.6"]


def test_empty_target_raises():
    with pytest.raises(ValueError):
        parse_targets("   ")


def test_reversed_range_raises():
    with pytest.raises(ValueError):
        parse_targets("192.168.1.10-5")


def test_ports_default():
    assert parse_ports("") == [80]
    assert parse_ports(None) == [80]


def test_ports_list_and_range():
    assert parse_ports("80,443,8000-8002") == [80, 443, 8000, 8001, 8002]


def test_ports_dedup_and_reversed_range():
    assert parse_ports("90-88,90") == [88, 89, 90]


def test_ports_out_of_range():
    with pytest.raises(ValueError):
        parse_ports("70000")


def test_order_ports_puts_80_then_443_first():
    assert order_ports([22, 443, 8080, 80]) == [80, 443, 22, 8080]
