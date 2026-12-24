"""Now Playing renderer: header bar, poster on the left, title details on the right."""

from PIL import Image

from renderer.base_renderer import BaseRenderer


class NowPlayingRenderer(BaseRenderer):
    """Renders the movie or TV episode that is currently playing."""

    HEADER_HEIGHT = 50
    MARGIN = 24

    def render(self, now_playing):
        """
        Render the Now Playing screen.

        Args:
            now_playing: NowPlaying object

        Returns:
            PIL.Image: Rendered image
        """
        image, draw = self.create_canvas()

        # Blue header bar, matching the agenda view
        self.draw_box(draw, 0, 0, self.width, self.HEADER_HEIGHT, fill=self.blue)
        self.draw_text(
            draw, "Now Playing", self.width // 2, 12, self.fonts['large'], self.white, align='center'
        )

        content_top = self.HEADER_HEIGHT + self.MARGIN
        content_height = self.height - content_top - self.MARGIN

        text_x = self.MARGIN
        if now_playing.poster:
            poster = self._fit_poster(now_playing.poster, content_height)
            image.paste(poster, (self.MARGIN, content_top + (content_height - poster.height) // 2))
            text_x += poster.width + self.MARGIN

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
            room = (content_height - used) // summary_height
            lines = self.wrap_text(
                now_playing.summary, text_width, summary_font, draw, max_lines=min(8, max(1, room))
            )
            blocks.append((lines, summary_font, summary_height, self.black, 0))
            used += len(lines) * summary_height

        y = content_top + max(0, (content_height - used) // 2)
        for lines, font, height, color, gap in blocks:
            for line in lines:
                self.draw_text(draw, line, text_x, y, font, color)
                y += height
            y += gap

        self.logger.info("Rendered Now Playing view")
        return image

    def _fit_poster(self, poster, height):
        """Scale the poster to the given height, uncropped, using at most half the width."""
        scale = min(height / poster.height, (self.width // 2) / poster.width)
        size = (max(1, round(poster.width * scale)), max(1, round(poster.height * scale)))
        return poster.resize(size, Image.Resampling.LANCZOS)

    def _sized(self, name, size):
        """Return a loaded font at another size, or unchanged if it can't be resized."""
        font = self.fonts[name]
        try:
            return font.font_variant(size=size)
        except (AttributeError, OSError):
            return font
