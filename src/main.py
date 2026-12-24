"""Main entry point for HA-Calendar e-ink display."""

import sys
import os
import signal
import threading
import time
import yaml
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import setup_logger, get_logger
from utils.color_manager import ColorManager
from utils.network import is_network_up
from utils.state_manager import save_state
from ha_client import HomeAssistantClient
from calendar_data import CalendarDataProcessor
from weather_data import WeatherDataProcessor
from now_playing import NowPlayingSource
from display.epaper_driver import EPaperDisplay
from renderer.two_week_renderer import TwoWeekRenderer

RETRY_INTERVAL = 300    # seconds between retries when HA is unreachable
REFRESH_INTERVAL = 3600  # seconds between normal display updates


# The NowPlaying currently on the display, or None if it shows anything else.
# Lets a refresh skip redrawing a title that is already on screen.
_now_playing_on_screen = None


def load_config():
    config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
    if not config_path.exists():
        print(f"ERROR: Configuration file not found: {config_path}")
        print("Please copy config/config.example.yaml to config/config.yaml and configure it.")
        sys.exit(1)
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"ERROR: Failed to load configuration: {e}")
        sys.exit(1)


def select_renderer(view_name, config, color_manager):
    logger = get_logger()
    if view_name == 'two_week':
        return TwoWeekRenderer(config, color_manager)
    renderer_map = {
        'four_day': ('renderer.four_day_renderer', 'FourDayRenderer'),
        'month':    ('renderer.month_renderer',    'MonthRenderer'),
        'week':     ('renderer.week_renderer',     'WeekRenderer'),
        'agenda':   ('renderer.agenda_renderer',   'AgendaRenderer'),
    }
    if view_name not in renderer_map:
        logger.warning(f"Unknown view '{view_name}', using TwoWeekRenderer")
        return TwoWeekRenderer(config, color_manager)
    module_name, class_name = renderer_map[view_name]
    try:
        import importlib
        module = importlib.import_module(module_name)
        return getattr(module, class_name)(config, color_manager)
    except (ImportError, AttributeError):
        logger.warning(f"{class_name} not available, using TwoWeekRenderer")
        return TwoWeekRenderer(config, color_manager)


def _log_missing_weather_summary(config, summary_state):
    """Log why the agenda view has no weather summary to show.

    Args:
        config: Configuration dictionary
        summary_state: Raw state of the summary entity, or None if it was not
            fetched (a failed fetch is logged where it happens)
    """
    logger = get_logger()
    summary_config = config.get('weather_summary_sensor')
    if not summary_config or 'entity_id' not in summary_config:
        logger.warning(
            "Agenda view has no weather summary: weather_summary_sensor.entity_id "
            "is missing from config.yaml (set it to null to disable the summary)"
        )
    elif summary_config['entity_id'] and summary_state is not None:
        logger.warning(
            f"Agenda view has no weather summary: {summary_config['entity_id']} "
            f"is {summary_state or 'empty'}"
        )


def _update_now_playing(config, ha_client, color_manager, display):
    """Show the Now Playing screen if Plex is active.

    Returns:
        bool: True if Now Playing is on the display, False to show the calendar
    """
    global _now_playing_on_screen
    logger = get_logger()

    source = NowPlayingSource(config, ha_client)
    if not source.is_active():
        return False

    shown = _now_playing_on_screen
    now_playing = source.fetch()
    if now_playing is None:
        # The player can drop out briefly during playback. Home Assistant turns
        # the helper off, and triggers a refresh, if it doesn't come back.
        if shown:
            logger.info("Keeping the current Now Playing screen")
        return shown is not None

    if shown and shown.key == now_playing.key and (shown.poster or not now_playing.poster):
        logger.info("Now Playing title unchanged, skipping redraw")
        return True

    from renderer.now_playing_renderer import NowPlayingRenderer
    logger.info("Rendering Now Playing view...")
    image = NowPlayingRenderer(config, color_manager).render(now_playing)

    logger.info("Updating display...")
    _now_playing_on_screen = None
    display.init_display()
    display.display_image(image)
    display.sleep()
    _now_playing_on_screen = now_playing
    return True


def _render_offline_screen(config, network_up):
    """Build a PIL image explaining why the calendar can't be updated.

    Args:
        config: Configuration dictionary
        network_up: False if the local network is down. True or None (could not
            be checked) blames Home Assistant, which is known to be unreachable
    """
    from PIL import Image, ImageDraw, ImageFont

    if network_up is False:
        title = "Network Unavailable"
        detail = "The display has lost its network connection"
    else:
        title = "Home Assistant Unreachable"
        detail = f"Can't connect to {config['home_assistant']['url']}"

    w = config['display']['width']
    h = config['display']['height']
    image = Image.new('RGB', (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(image)

    font_bold = font_normal = None
    for path in [
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        'C:/Windows/Fonts/arialbd.ttf',
    ]:
        if os.path.exists(path):
            try:
                font_bold = ImageFont.truetype(path, 36)
                font_normal = ImageFont.truetype(path, 20)
            except Exception:
                pass
            break
    if not font_bold:
        font_bold = font_normal = ImageFont.load_default()

    now_str = datetime.now().strftime("%I:%M %p  •  %b %d, %Y")
    lines = [
        (title, font_bold, (0, 0, 0)),
        (detail, font_normal, (0, 0, 0)),
        (now_str, font_normal, (100, 100, 100)),
        (f"Retrying every {RETRY_INTERVAL // 60} minutes", font_normal, (100, 100, 100)),
    ]

    line_gap = 14
    line_heights = [draw.textbbox((0, 0), t, font=f)[3] - draw.textbbox((0, 0), t, font=f)[1]
                    for t, f, _ in lines]
    total_h = sum(line_heights) + line_gap * len(lines)
    y = max(0, (h - total_h) // 2)

    for (text, font, color), lh in zip(lines, line_heights):
        bbox = draw.textbbox((0, 0), text, font=font)
        x = max(0, (w - (bbox[2] - bbox[0])) // 2)
        draw.text((x, y), text, font=font, fill=color)
        y += lh + line_gap

    return image


def main():
    """Run one display update cycle. Returns False if HA was unreachable."""
    global _now_playing_on_screen
    start_time = datetime.now()
    config = load_config()
    logger = setup_logger(config)
    logger.info("=" * 60)
    logger.info("HA-Calendar Display Update Starting")
    logger.info("=" * 60)

    display = None
    try:
        color_manager = ColorManager(config)
        color_manager.assign_calendar_colors(config['calendars'])
        ha_client = HomeAssistantClient(config)
        calendar_processor = CalendarDataProcessor(color_manager)
        weather_processor = WeatherDataProcessor()

        if not ha_client.is_reachable():
            network_up = is_network_up()
            reason = "Network down" if network_up is False else "Home Assistant unreachable"
            logger.warning(f"{reason} — showing offline screen")
            _now_playing_on_screen = None
            display = EPaperDisplay(config)
            display.init_display()
            display.display_image(_render_offline_screen(config, network_up))
            display.sleep()
            logger.info("=" * 60)
            return False

        display = EPaperDisplay(config)

        if _update_now_playing(config, ha_client, color_manager, display):
            # Saved even when the redraw was skipped: the webhook server waits
            # for this to know the refresh finished
            save_state(last_updated=datetime.now().isoformat(), current_view='now_playing')
            logger.info("=" * 60)
            return True

        footer_sensor_text = None
        sensor_entity_id = None
        sensor_label = 'Sensor'
        override_entity_id = 'input_select.outdoor_scene_override'
        footer_sensor_config = config.get('footer_sensor')
        if footer_sensor_config:
            sensor_entity_id = footer_sensor_config.get('entity_id')
            sensor_label = footer_sensor_config.get('label', 'Sensor')

        weather_summary_entity_id = None
        weather_summary_config = config.get('weather_summary_sensor')
        if weather_summary_config:
            weather_summary_entity_id = weather_summary_config.get('entity_id')

        logger.info("Fetching data from Home Assistant...")
        with ThreadPoolExecutor(max_workers=6) as executor:
            futures = {
                'view':     executor.submit(ha_client.get_current_view),
                'weather':  executor.submit(ha_client.get_weather),
                'forecast': executor.submit(ha_client.get_weather_forecast),
            }
            if sensor_entity_id:
                futures['footer'] = executor.submit(ha_client.get_state, sensor_entity_id)
                if sensor_entity_id == 'sensor.outdoor_scene':
                    futures['override'] = executor.submit(ha_client.get_state, override_entity_id)
            if weather_summary_entity_id:
                futures['weather_summary'] = executor.submit(ha_client.get_state, weather_summary_entity_id)

            current_view = futures['view'].result()
            logger.info(f"Current view: {current_view}")

            weather_data = futures['weather'].result()
            forecast_data = futures['forecast'].result()
            weather_info = weather_processor.parse_weather(weather_data, forecast_data)

            sensor_value = None
            if 'footer' in futures:
                try:
                    sensor_data = futures['footer'].result()
                    sensor_value = sensor_data.get('state', 'Unknown')
                except Exception as e:
                    logger.warning(f"Failed to fetch footer sensor {sensor_entity_id}: {e}")

            override_active = False
            if 'override' in futures:
                try:
                    override_data = futures['override'].result()
                    override_state = str(override_data.get('state', '')).strip().lower()
                    override_active = override_state not in {'', 'auto', 'none', 'off', 'unknown', 'unavailable'}
                except Exception as e:
                    logger.warning(f"Failed to fetch outdoor scene override: {e}")

            if sensor_value is not None:
                display_value = sensor_value
                if sensor_entity_id == 'sensor.outdoor_scene' and override_active:
                    display_value = f"{sensor_value} (Overridden)"
                footer_sensor_text = f"{sensor_label}: {display_value}"

            weather_summary = None
            summary_state = None
            if 'weather_summary' in futures:
                try:
                    summary_data = futures['weather_summary'].result()
                    summary_state = (summary_data.get('state') or '').strip()
                    if summary_state.lower() not in {'unknown', 'unavailable', ''}:
                        weather_summary = summary_state
                except Exception as e:
                    logger.warning(f"Failed to fetch weather summary: {e}")

            if current_view == 'agenda' and not weather_summary:
                _log_missing_weather_summary(config, summary_state)

        today = datetime.now().date()
        if current_view == 'month':
            start_date = datetime(today.year, today.month, 1)
            end_date = (
                datetime(today.year + 1, 1, 1) if today.month == 12
                else datetime(today.year, today.month + 1, 1)
            )
        else:
            start_date = datetime.combine(today, datetime.min.time())
            end_date = start_date + timedelta(days=14)

        logger.info(f"Fetching calendar events {start_date.date()} to {end_date.date()}...")
        all_events = ha_client.get_all_calendar_events(start_date, end_date)
        parsed_events = calendar_processor.parse_all_events(all_events)

        if current_view == 'two_week':
            max_per_day = config['views']['two_week'].get('max_events_per_day', 3)
            events_by_day = calendar_processor.get_events_for_range(parsed_events, days_ahead=14, max_per_day=max_per_day)
        elif current_view == 'week':
            max_per_day = config['views']['week'].get('max_events_per_day', 5)
            events_by_day = calendar_processor.get_events_for_range(parsed_events, days_ahead=7, max_per_day=max_per_day)
        elif current_view == 'month':
            max_per_day = config['views']['month'].get('max_events_per_day', 2)
            events_by_day = calendar_processor.get_events_for_month(parsed_events, today.year, today.month)
            events_by_day = calendar_processor.limit_events_per_day(events_by_day, max_per_day)
        elif current_view == 'agenda':
            days_ahead = config['views']['agenda'].get('days_ahead', 14)
            events_by_day = calendar_processor.get_events_for_range(parsed_events, days_ahead=days_ahead, max_per_day=None)
        else:
            events_by_day = calendar_processor.get_events_for_range(parsed_events, days_ahead=14)

        logger.info(f"Rendering {current_view} view...")
        renderer = select_renderer(current_view, config, color_manager)
        image = renderer.render(events_by_day, weather_info, footer_sensor_text, weather_summary=weather_summary)

        logger.info("Updating display...")
        _now_playing_on_screen = None
        display.init_display()
        display.display_image(image)
        display.sleep()

        save_state(last_updated=datetime.now().isoformat(), current_view=current_view)

        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info(f"Update completed in {elapsed:.2f}s")
        logger.info("=" * 60)
        return True

    except KeyboardInterrupt:
        logger.info("Update interrupted by user")
        return None
    except Exception as e:
        logger.error(f"Fatal error during update: {e}", exc_info=True)
        try:
            from PIL import Image, ImageDraw, ImageFont
            w = config['display']['width']
            h = config['display']['height']
            err_img = Image.new('RGB', (w, h), (255, 255, 255))
            draw = ImageDraw.Draw(err_img)
            font = ImageFont.load_default()
            draw.text((20, 20), f"ERROR: {str(e)[:120]}", font=font, fill=(0, 0, 0))
            draw.text((20, 40), "Check logs for details.", font=font, fill=(0, 0, 0))
            if display is None:
                display = EPaperDisplay(config)
            display.init_display()
            display.display_image(err_img)
            display.sleep()
        except Exception:
            pass
        return None  # Let __main__ decide the exit code; don't kill the retry loop


def _acquire_lock(lock_file):
    lock_fd = open(lock_file, 'a+')
    try:
        if fcntl:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        elif os.name == 'nt':
            import msvcrt
            lock_fd.write('1')
            lock_fd.flush()
            msvcrt.locking(lock_fd.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        lock_fd.close()
        raise
    return lock_fd


def _release_lock(lock_fd):
    try:
        if fcntl:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        elif os.name == 'nt':
            import msvcrt
            msvcrt.locking(lock_fd.fileno(), msvcrt.LK_UNLCK, 1)
    except Exception:
        pass
    finally:
        lock_fd.close()


# Woken by SIGUSR1 (sent by webhook_server.py) to trigger an immediate
# refresh instead of waiting out the rest of the current sleep interval.
_wake_event = threading.Event()

# Set by SIGUSR2 (sent by webhook_server.py's /pics easter egg) to show a
# random picture before the next refresh, using the daemon's own display
# ownership rather than spawning a competing process.
_show_picture_event = threading.Event()


def _handle_wake_signal(signum, frame):
    _wake_event.set()


def _handle_show_picture_signal(signum, frame):
    _show_picture_event.set()
    _wake_event.set()


def _show_picture_if_requested(config):
    global _now_playing_on_screen
    if not _show_picture_event.is_set():
        return
    _show_picture_event.clear()
    _now_playing_on_screen = None

    from show_pic import show_random_picture

    logger = get_logger()
    try:
        display = EPaperDisplay(config)
        display.init_display()
        show_random_picture(config, display)
    except Exception as e:
        logger.error(f"Failed to display picture: {e}", exc_info=True)


if __name__ == '__main__':
    if hasattr(signal, 'SIGUSR1'):
        signal.signal(signal.SIGUSR1, _handle_wake_signal)
    if hasattr(signal, 'SIGUSR2'):
        signal.signal(signal.SIGUSR2, _handle_show_picture_signal)

    lock_file = os.path.join(tempfile.gettempdir(), 'ha-calendar.lock')
    attempt = 0

    # In mock mode (development) run a single update and exit instead of
    # looping like the on-device daemon.
    mock_mode = load_config().get('display', {}).get('mock_mode', False)

    while True:
        try:
            lock_fd = _acquire_lock(lock_file)
        except OSError:
            print("Another calendar update is already running. Exiting.")
            sys.exit(0)

        # Cleared before the update rather than before the wait below, so a
        # refresh requested while an update is running triggers another one
        _wake_event.clear()

        try:
            _show_picture_if_requested(load_config())
            result = main()
        finally:
            _release_lock(lock_fd)

        if mock_mode:
            get_logger().info("Mock mode: exiting after a single update.")
            sys.exit(0 if result is True else 1)

        if result is True:
            attempt = 0  # reset retry counter after a successful update
            get_logger().info(f"Next update in {REFRESH_INTERVAL // 60} minutes.")
            _wake_event.wait(timeout=REFRESH_INTERVAL)
            continue
        if result is None:
            sys.exit(1)  # Fatal non-network error — don't retry

        # result is False: HA or the network is down, keep retrying indefinitely
        attempt += 1
        get_logger().info(
            f"HA unreachable — retrying in {RETRY_INTERVAL // 60} minutes "
            f"(attempt {attempt})..."
        )
        _wake_event.wait(timeout=RETRY_INTERVAL)
