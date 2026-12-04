import socket

from scripts.dev_api import port_in_use


def test_port_preflight_detects_existing_owner_and_releases_probe() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", 0))
        port = occupied.getsockname()[1]
        assert port_in_use(port)
    assert not port_in_use(port)
    # The preflight must release its own probe for the actual API to bind.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", port))
