"""The local preview owns only its child processes and refuses occupied ports."""

import socket
import subprocess
from unittest.mock import Mock

import pytest
from scripts import preview_portfolio
from scripts.preview_portfolio import ensure_free, stop


def test_preview_refuses_an_occupied_port_without_killing_any_process():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        with pytest.raises(RuntimeError, match="no process was stopped"):
            ensure_free(listener.getsockname()[1])


def test_preview_does_not_signal_an_already_finished_child():
    child = Mock(spec=subprocess.Popen)
    child.poll.return_value = 0
    stop(child)
    child.send_signal.assert_not_called()
    child.wait.assert_not_called()


def test_preview_retains_a_direct_child_handle_when_tree_shutdown_times_out(monkeypatch):
    child = Mock(spec=subprocess.Popen)
    child.pid = 1234
    child.poll.return_value = None
    child.args = ["owned-preview-child"]
    child.wait.side_effect = [
        subprocess.TimeoutExpired(child.args, 8),
        subprocess.TimeoutExpired(child.args, 5),
        None,
    ]
    monkeypatch.setattr(preview_portfolio.subprocess, "run", Mock())
    monkeypatch.setattr(preview_portfolio.os, "killpg", Mock(), raising=False)
    stop(child)
    child.kill.assert_called_once()
    assert child.wait.call_count == 3
