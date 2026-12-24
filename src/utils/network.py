"""Local network check, used to explain why Home Assistant is unreachable."""

import subprocess
from utils.logger import get_logger


def is_network_up():
    """
    Check whether the default gateway answers a ping.

    Uses the same test as scripts/network-watchdog.sh, where a missing default
    route also counts as the network being down.

    Returns:
        bool or None: None if the check could not run (e.g. on Windows)
    """
    logger = get_logger()
    try:
        routes = subprocess.run(
            ['ip', '-4', 'route', 'show', 'default'],
            capture_output=True, text=True, timeout=5, check=True,
        ).stdout.split()
        if 'via' not in routes:
            logger.warning("Network check: no default gateway")
            return False
        gateway = routes[routes.index('via') + 1]

        # Exits 0 if any of the pings is answered, so one lost packet is fine
        ping = subprocess.run(
            ['ping', '-c', '3', '-W', '2', gateway],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as e:
        logger.warning(f"Network check could not run: {e}")
        return None

    up = ping.returncode == 0
    logger.info(f"Network check: gateway {gateway} {'answered' if up else 'did not answer'}")
    return up
