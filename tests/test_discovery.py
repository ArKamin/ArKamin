import ipaddress

from arkamin import discovery


def test_default_network_is_a_24(monkeypatch):
    monkeypatch.setattr(discovery, "local_ipv4", lambda: "192.168.7.42")
    assert discovery.default_network() == "192.168.7.0/24"


def test_default_network_handles_no_ip(monkeypatch):
    monkeypatch.setattr(discovery, "local_ipv4", lambda: None)
    assert discovery.default_network() is None


def test_scan_network_collects_open_ports(monkeypatch):
    # Pretend only 192.168.0.5:80 and :443 are open.
    open_set = {("192.168.0.5", 80), ("192.168.0.5", 443)}
    monkeypatch.setattr(
        discovery, "tcp_probe",
        lambda ip, port, timeout: (ip, port) in open_set,
    )
    # 192.168.0.4/30 has usable hosts .5 and .6.
    results = discovery.scan_network(
        "192.168.0.4/30", ports=(80, 443), timeout=0.1, workers=4,
    )
    assert len(results) == 1
    assert results[0].ip == "192.168.0.5"
    assert results[0].open_ports == [80, 443]


def test_scan_network_validates_cidr():
    # /30 has exactly 2 usable hosts — sanity check our test assumptions.
    net = ipaddress.ip_network("192.168.0.4/30")
    assert len(list(net.hosts())) == 2
