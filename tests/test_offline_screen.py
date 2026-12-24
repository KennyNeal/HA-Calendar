"""Check the network test's outcomes and save both offline screens as PNGs."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from main import _render_offline_screen
from utils.network import is_network_up

ROUTE = 'default via 192.168.1.1 dev wlan0 proto dhcp\n'


def check(route_output, ping_code):
    def fake_run(cmd, **kwargs):
        if cmd[0] == 'ip':
            return subprocess.CompletedProcess(cmd, 0, stdout=route_output)
        assert cmd[-1] == '192.168.1.1'
        return subprocess.CompletedProcess(cmd, ping_code)
    with patch('subprocess.run', fake_run):
        return is_network_up()


assert check(ROUTE, 0) is True
assert check(ROUTE, 1) is False
assert check('', 0) is False
with patch('subprocess.run', side_effect=FileNotFoundError('ip')):
    assert is_network_up() is None
print("Network check: OK")

config = {
    'display': {'width': 800, 'height': 480},
    'home_assistant': {'url': 'http://homeassistant.local:8123'},
}
_render_offline_screen(config, True).save('offline_ha_preview.png')
_render_offline_screen(config, False).save('offline_network_preview.png')
print("Saved offline_ha_preview.png and offline_network_preview.png")
