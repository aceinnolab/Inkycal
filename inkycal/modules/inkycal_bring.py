"""
Inkycal Bring! module
Shows the items of a Bring! shopping list as tiles, like the Bring! mobile app.

Uses the unofficial bring-api package: https://github.com/miaucl/bring-api
"""
import asyncio
import concurrent.futures
import json
import logging
import os
import unicodedata
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from inkycal.modules.template import InkycalModule
from inkycal.settings import Settings
from inkycal.utils.canvas import Canvas
from inkycal.utils.enums import FONTS

logger = logging.getLogger(__name__)

ICON_BASE_URL = "https://web.getbring.com/assets/images/items/"

# Upper bound for one complete refresh (login + list + icons)
FETCH_TIMEOUT = 90
# Per-request bound
REQUEST_TIMEOUT = 20


class Bring(InkycalModule):
    """Bring! shopping list module.

    Fetches the items of a Bring! shopping list and renders them as a grid of
    tiles (icon, name, description), mimicking the look of the Bring! app.
    """

    name = "Bring! - show the items of a Bring! shopping list"

    requires = {
        "email": {
            "label": "E-mail address of your Bring! account",
        },
        "password": {
            "label": "Password of your Bring! account",
        },
    }

    optional = {
        "list_name": {
            "label": "Name of the shopping list to show. Leave empty to show "
                     "your first list",
        },
        "columns": {
            "label": "Number of tiles per row. Leave empty to choose "
                     "automatically",
        },
        "tile_colour": {
            "label": "Colour of the tiles. 'colour' uses the accent colour on "
                     "colour displays (black on black-white displays)",
            "options": ["colour", "black"],
            "default": "colour",
        },
    }

    def __init__(self, config):
        """Initialize inkycal_bring module"""

        super().__init__(config)

        config = config["config"]

        # Check if all required parameters are present
        for param in self.requires:
            if not config.get(param):
                raise Exception(f"config is missing {param}")

        self.email = config["email"]
        self.password = config["password"]
        self.list_name = (config.get("list_name") or "").strip()

        columns = config.get("columns")
        try:
            self.columns = int(columns) if columns else None
        except (TypeError, ValueError):
            raise Exception(f"columns has to be a number, got: {columns!r}")
        if self.columns is not None and self.columns < 1:
            raise Exception("columns has to be 1 or higher")

        self.tile_colour = config.get("tile_colour") or "colour"
        if self.tile_colour not in ("colour", "black"):
            raise Exception("tile_colour has to be 'colour' or 'black'")

        # Icons are cached on disk, so they are only downloaded once
        self.icon_cache = os.path.join(Settings.CACHE_PATH, "bring_icons")
        os.makedirs(self.icon_cache, exist_ok=True)

        logger.debug(f"{__name__} loaded")

    def _validate(self):
        """Validate module-specific parameters"""
        if not isinstance(self.email, str):
            print("email has to be a string")
        if not isinstance(self.password, str):
            print("password has to be a string")

    # ------------------------------------------------------------------
    # Data fetching
    # ------------------------------------------------------------------

    @staticmethod
    def _icon_key(item_id: str) -> str:
        """Convert a Bring! article id to the file name of its icon,
        e.g. 'Crème fraîche' -> 'creme_fraiche', 'Kürbis' -> 'kuerbis'."""
        key = item_id.strip().lower()
        for src, dst in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
            key = key.replace(src, dst)
        # strip remaining accents (é -> e)
        key = unicodedata.normalize("NFKD", key)
        key = "".join(c for c in key if not unicodedata.combining(c))
        key = key.replace(" ", "_").replace("-", "_")
        # never let an item name escape the cache folder / url path
        return "".join(c for c in key if c.isalnum() or c in "_!&.").strip(".")

    @staticmethod
    def _reverse_translations(locale: str) -> dict:
        """Map translated article names back to the Bring! article ids
        (which the icons are named after)."""
        try:
            import bring_api
            path = os.path.join(
                os.path.dirname(bring_api.__file__), "locales", f"articles.{locale}.json")
            with open(path, encoding="utf-8") as handle:
                return {value: key for key, value in json.load(handle).items()}
        except Exception as e:
            logger.debug(f"No translations available for locale {locale}: {e}")
            return {}

    async def _get_icon(self, session, key: str) -> Optional[str]:
        """Return the path of the icon with the given key. Downloads it
        if it is not cached yet. Returns None if no such icon exists."""
        if not key:
            return None
        path = os.path.join(self.icon_cache, f"{key}.png")
        if os.path.exists(path):
            return path
        try:
            async with session.get(f"{ICON_BASE_URL}{key}.png") as response:
                if response.status != 200:
                    return None
                data = await response.read()
        except Exception as e:
            logger.warning(f"Could not download Bring! icon '{key}': {e}")
            return None
        if not data.startswith(b"\x89PNG"):
            return None
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    async def _resolve_icon(self, session, candidates) -> Optional[str]:
        """Return the first icon that exists for the given article ids."""
        seen = set()
        for candidate in candidates:
            key = self._icon_key(candidate) if candidate else ""
            if not key or key in seen:
                continue
            seen.add(key)
            path = await self._get_icon(session, key)
            if path:
                return path
        return None

    async def _fetch(self) -> dict:
        """Login to Bring! and fetch the items (and icons) of the list."""
        try:
            import aiohttp
            from bring_api import Bring as BringApi
            from bring_api.exceptions import BringAuthException
        except ImportError as e:
            raise Exception(
                "The Bring! module requires the bring-api package (python 3.11+). "
                "Install it with: pip install bring-api") from e

        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            bring = BringApi(session, self.email, self.password)
            try:
                await bring.login()
            except BringAuthException as e:
                raise Exception(
                    "Bring! login failed. Please check email and password.") from e

            lists = (await bring.load_lists()).lists
            if not lists:
                raise Exception("No shopping lists found in this Bring! account")

            if self.list_name:
                wanted = self.list_name.casefold()
                matches = [
                    _ for _ in lists
                    if _.name.casefold() == wanted or _.listUuid.casefold() == wanted]
                if not matches:
                    available = ", ".join(f"'{_.name}'" for _ in lists)
                    raise Exception(
                        f"Bring! list '{self.list_name}' not found. "
                        f"Available lists: {available}")
                shopping_list = matches[0]
            else:
                shopping_list = lists[0]

            purchases = (await bring.get_list(shopping_list.listUuid)).items.purchase

            # User-defined items can have an icon of another article assigned
            user_icons = {}
            try:
                details = await bring.get_all_item_details(shopping_list.listUuid)
                user_icons = {
                    _.itemId: _.userIconItemId for _ in details.items if _.userIconItemId}
            except Exception as e:
                logger.debug(f"Could not load Bring! item details: {e}")

            # Item names are translated to the list's language, but the icons
            # are named after the original (german) article ids
            locale = bring.user_list_settings.get(shopping_list.listUuid, {}).get(
                "listArticleLanguage", bring.user_locale)
            article_ids = self._reverse_translations(locale)

            async def build(purchase):
                name = purchase.itemId.strip()
                icon = await self._resolve_icon(session, (
                    user_icons.get(name),
                    article_ids.get(name),
                    name,
                    name[:1],  # Bring! shows the first letter for unknown items
                ))
                return {
                    "name": name,
                    "specification": (purchase.specification or "").strip(),
                    "icon": icon,
                }

            items = await asyncio.gather(*(build(_) for _ in purchases))

        return {"list_name": shopping_list.name, "items": list(items)}

    def _fetch_sync(self) -> dict:
        """Run the async fetch from sync code. A separate thread is used since
        Inkycal itself may already be running an event loop in this thread."""
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, self._fetch()).result(timeout=FETCH_TIMEOUT)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    @staticmethod
    def _truncate(text: str, font, max_width: int) -> str:
        """Shorten text with an ellipsis so it fits in max_width."""
        if font.getlength(text) <= max_width:
            return text
        while text and font.getlength(text + "…") > max_width:
            text = text[:-1]
        return text.rstrip() + "…"

    def _wrap(self, text: str, font, max_width: int, max_lines: int) -> list:
        """Wrap text to at most max_lines lines, truncating the last one."""
        lines, current = [], ""
        words = text.split()
        for index, word in enumerate(words):
            proposed = f"{current} {word}".strip()
            if not current or font.getlength(proposed) <= max_width:
                current = proposed
                continue
            if len(lines) == max_lines - 1:
                current = " ".join([current] + words[index:])
                break
            lines.append(current)
            current = word
        if current:
            lines.append(current)
        return [self._truncate(_, font, max_width) for _ in lines]

    def _render_tile(self, size, item, name_font, spec_font) -> Image.Image:
        """Render a single tile as greyscale mask: 0 = tile, 255 = cut out
        (background, icon and text)."""
        width, height = size
        tile = Image.new("L", size, 255)
        draw = ImageDraw.Draw(tile)
        radius = max(2, min(width, height) // 20)
        draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=0)

        pad = max(3, width // 16)
        inner_width = width - 2 * pad

        # --- text block, anchored to the bottom of the tile ---
        name_height = sum(name_font.getmetrics())
        spec_height = sum(spec_font.getmetrics())

        name_lines = self._wrap(item["name"], name_font, inner_width, 2)
        spec = item.get("specification")
        spec_line = self._truncate(spec, spec_font, inner_width) if spec else None

        text_height = len(name_lines) * name_height + (spec_height if spec_line else 0)
        # reserve space so that single-line tiles look the same as others
        text_top = height - pad - max(text_height, name_height + spec_height)
        text_top = max(text_top, height // 2)

        y = text_top + (height - pad - text_top - text_height) // 2
        for line in name_lines:
            draw.text((width // 2, y), line, fill=255, font=name_font, anchor="ma")
            y += name_height
        if spec_line:
            draw.text((width // 2, y), spec_line, fill=255, font=spec_font, anchor="ma")

        # --- icon, centred in the space above the text ---
        box_width, box_height = inner_width, text_top - 2 * pad
        if box_width < 8 or box_height < 8:
            return tile

        icon = None
        if item.get("icon"):
            try:
                icon = Image.open(item["icon"]).convert("RGBA").getchannel("A")
                icon = icon.crop(icon.getbbox() or (0, 0) + icon.size)
            except Exception as e:
                logger.warning(f"Could not open icon {item['icon']}: {e}")
                icon = None

        if icon:
            scale = min(box_width / icon.width, box_height / icon.height)
            icon = icon.resize(
                (max(1, int(icon.width * scale)), max(1, int(icon.height * scale))),
                Image.LANCZOS)
            # boost thin outlines, they would vanish on the e-paper otherwise
            icon = icon.point(lambda value: 255 if value > 70 else 0)
            x = (width - icon.width) // 2
            y = pad + (box_height - icon.height) // 2
            tile.paste(255, (x, y), icon)
        elif item.get("badge") or item["name"]:
            # no icon available: show a big letter (or the "+N" badge)
            text = item.get("badge") or item["name"][0].upper()
            font = ImageFont.truetype(name_font.path, max(8, int(box_height * 0.8)))
            while font.size > 8 and font.getlength(text) > box_width:
                font = ImageFont.truetype(name_font.path, font.size - 2)
            draw.text(
                (width // 2, pad + box_height // 2), text, fill=255, font=font, anchor="mm")

        return tile

    def generate_image(self):
        """Generate image for this module"""

        # Define new image size with respect to padding
        im_width = int(self.width - (2 * self.padding_left))
        im_height = int(self.height - (2 * self.padding_top))
        im_size = im_width, im_height
        logger.debug(f"Image size: {im_size}")

        canvas = Canvas(im_size=im_size, font=self.font, font_size=self.fontsize)

        data = self._fetch_sync()
        items = data["items"]
        logger.info(f"Bring! list '{data['list_name']}': {len(items)} item(s)")

        if not items:
            canvas.write(
                xy=(0, 0), box_size=im_size,
                text=f"{data['list_name']}: nothing to buy")
            return canvas.image_black, canvas.image_colour

        name_font = ImageFont.truetype(
            FONTS.noto_sans_semicondensed_semibold.value, self.fontsize)
        spec_font = ImageFont.truetype(
            FONTS.noto_sans_semicondensed.value, max(8, int(self.fontsize * 0.85)))

        # --- grid layout ---
        gap = max(2, self.fontsize // 4)
        columns = self.columns or max(1, round(im_width / (self.fontsize * 9)))
        tile_width = (im_width - gap * (columns - 1)) // columns

        # tiles in the app are slightly wider than high
        rows = max(1, round((im_height + gap) / (tile_width * 0.9 + gap)))
        tile_height = (im_height - gap * (rows - 1)) // rows

        capacity = rows * columns
        if len(items) > capacity:
            hidden = len(items) - (capacity - 1)
            items = items[:capacity - 1] + [
                {"name": "more", "specification": "", "icon": None, "badge": f"+{hidden}"}]
            logger.info(f"{hidden} item(s) do not fit on the module")

        target = canvas.image_black if self.tile_colour == "black" else canvas.image_colour

        for index, item in enumerate(items):
            row, column = divmod(index, columns)
            x = column * (tile_width + gap)
            y = row * (tile_height + gap)
            tile = self._render_tile((tile_width, tile_height), item, name_font, spec_font)
            # crisp black/white, the e-paper can not show greys
            tile = tile.point(lambda value: 255 if value > 110 else 0)
            target.paste(tile.convert("RGB"), (x, y))

        return canvas.image_black, canvas.image_colour
