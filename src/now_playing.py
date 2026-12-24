"""Now Playing data: what Plex is playing, read from a Home Assistant media player."""

from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, Optional

from PIL import Image

from utils.logger import get_logger


@dataclass
class NowPlaying:
    """What is playing, ready for display."""
    key: tuple                    # Identifies the title; changes with each episode
    title: str                    # Movie title or series name
    episode: str = ''             # e.g. "S2 E5" (TV only)
    episode_title: str = ''       # TV only
    details: list = field(default_factory=list)  # e.g. ["PG-13", "2 h 25 min"] (movies only)
    summary: str = ''
    poster: Optional[Any] = None  # PIL image, or None if unavailable


def parse_now_playing(state_data):
    """
    Build a NowPlaying from a media player's state.

    Args:
        state_data: Entity state dict from the Home Assistant API

    Returns:
        NowPlaying: Without its poster, or None if there are no usable details
    """
    attrs = state_data.get('attributes') or {}
    title = attrs.get('media_title')
    if not title:
        return None

    key = (attrs.get('media_content_id'), title)
    summary = ' '.join((attrs.get('media_summary') or '').split())

    if attrs.get('media_content_type') == 'tvshow':
        season, number = attrs.get('media_season'), attrs.get('media_episode')
        parts = []
        if season is not None:
            parts.append(f"S{season}")
        if number is not None:
            parts.append(f"E{number}")
        return NowPlaying(
            key=key,
            title=attrs.get('media_series_title') or title,
            episode=' '.join(parts),
            episode_title=title if attrs.get('media_series_title') else '',
            summary=summary,
        )

    details = []
    if attrs.get('media_content_rating'):
        details.append(str(attrs['media_content_rating']))
    if attrs.get('media_duration'):
        details.append(format_runtime(attrs['media_duration']))
    return NowPlaying(key=key, title=title, details=details, summary=summary)


def format_runtime(seconds):
    """Format a duration in seconds, e.g. 8700 -> '2 h 25 min'."""
    hours, minutes = divmod(max(1, round(seconds / 60)), 60)
    if not hours:
        return f"{minutes} min"
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


class NowPlayingSource:
    """Decides whether Now Playing should replace the calendar, and with what."""

    def __init__(self, config, ha_client):
        self.config = config
        self.ha_client = ha_client
        self.logger = get_logger()

    def is_active(self):
        """Return True if the Home Assistant helper says Now Playing should show."""
        settings = self.config.get('now_playing')
        if not settings:
            self.logger.info("Now Playing is off: now_playing is not set in config.yaml")
            return False

        missing = [k for k in ('active_entity_id', 'media_player_entity_id') if not settings.get(k)]
        if missing:
            self.logger.warning(f"Now Playing is off: now_playing.{missing[0]} is missing from config.yaml")
            return False

        if (self.config.get('view_selector') or {}).get('override_view'):
            self.logger.info("Now Playing is off: view_selector.override_view is set")
            return False

        entity_id = settings['active_entity_id']
        try:
            state = self.ha_client.get_state(entity_id).get('state')
        except Exception as e:
            self.logger.warning(f"Now Playing is off: could not read {entity_id}: {e}")
            return False
        if state not in ('on', 'off'):
            self.logger.warning(f"Now Playing is off: {entity_id} is {state}")
        return state == 'on'

    def fetch(self):
        """Return the current NowPlaying, or None if its details are unavailable."""
        entity_id = self.config['now_playing']['media_player_entity_id']
        try:
            state_data = self.ha_client.get_state(entity_id)
            now_playing = parse_now_playing(state_data)
        except Exception as e:
            self.logger.warning(f"Could not read Now Playing details from {entity_id}: {e}")
            return None
        if now_playing is None:
            self.logger.warning(f"No Now Playing details on {entity_id} (state: {state_data.get('state')})")
            return None
        now_playing.poster = self._fetch_poster(state_data)
        return now_playing

    def _fetch_poster(self, state_data):
        picture = (state_data.get('attributes') or {}).get('entity_picture')
        if not picture:
            self.logger.warning("No poster available for the current title")
            return None
        try:
            poster = Image.open(BytesIO(self.ha_client.get_image(picture)))
            return poster.convert('RGB')
        except Exception as e:
            # The picture URL holds an access token, and request errors quote
            # the URL, so log only the error type
            self.logger.warning(f"Failed to load poster: {type(e).__name__}")
            return None
