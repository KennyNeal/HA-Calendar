"""Now Playing renderer: poster on the left, title details on the right."""

from PIL import Image

from renderer.base_renderer import BaseRenderer


class NowPlayingRenderer(BaseRenderer):
    """Renders the movie or TV episode that is currently playing."""

    MARGIN = 28

    def render(self, now_playing):
        """
        Render the Now Playing screen.

        Args:
            now_playing: NowPlaying object

        Returns:
            PIL.Image: Rendered image
        """
        image, draw = self.create_canvas()

        text_x = self.MARGIN
        if now_playing.poster:
            poster = self._fit_poster(now_playing.poster)
            image.paste(poster, (0, (self.height - poster.height) // 2))
            text_x += poster.width

        text_width = self.width - text_x - self.MARGIN
        title_font = self._sized('xlarge', 38)
        subtitle_font = self._sized('xlarge', 24)
        summary_font = self._sized('medium', 20)

        # (lines, font, line height, color, gap below) from top to bottom
        blocks = [(
            self.wrap_text(now_playing.title, text_width, title_font, draw, max_lines=3),
            title_font, 44, self.black, 14,
        )]
        if now_playing.episode:
            blocks.append(([now_playing.episode], subtitle_font, 30, self.red, 4))
        if now_playing.episode_title:
            blocks.append((
                self.wrap_text(now_playing.episode_title, text_width, subtitle_font, draw, max_lines=2),
                subtitle_font, 30, self.black, 14,
            ))
        if now_playing.details:
            blocks.append((['  |  '.join(now_playing.details)], subtitle_font, 30, self.red, 14))

        used = sum(len(lines) * height + gap for lines, _, height, _, gap in blocks)
        if now_playing.summary:
            summary_height = 27
            room = (self.height - 2 * self.MARGIN - used) // summary_height
            lines = self.wrap_text(
                now_playing.summary, text_width, summary_font, draw, max_lines=min(8, max(1, room))
            )
            blocks.append((lines, summary_font, summary_height, self.black, 0))
            used += len(lines) * summary_height

        y = max(self.MARGIN, (self.height - used) // 2)
        for lines, font, height, color, gap in blocks:
            for line in lines:
                self.draw_text(draw, line, text_x, y, font, color)
                y += height
            y += gap

        self.logger.info("Rendered Now Playing view")
        return image

    def _fit_poster(self, poster):
        """Scale the poster to full height, uncropped, using at most half the width."""
        scale = min(self.height / poster.height, (self.width // 2) / poster.width)
        size = (max(1, round(poster.width * scale)), max(1, round(poster.height * scale)))
        return poster.resize(size, Image.Resampling.LANCZOS)

    def _sized(self, name, size):
        """Return a loaded font at another size, or unchanged if it can't be resized."""
        font = self.fonts[name]
        try:
            return font.font_variant(size=size)
        except (AttributeError, OSError):
            return font
