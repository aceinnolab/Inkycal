"""
inkycal_image unittest
"""
import logging
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from inkycal.modules.inkycal_image import Inkyimage as Module
from inkycal.utils.inky_image import Inkyimage
from tests import Config

merge = Inkyimage.merge

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

tests = [
    {
        "name": "Inkyimage",
        "config": {
            "size": [800, 600],
            "palette": "16gray",
            "autoflip": True,
            "dither": True,
            "orientation": "vertical",
            "padding_x": 10, "padding_y": 10, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [800, 500],
            "palette": "bwy",
            "autoflip": True,
            "dither": False,
            "orientation": "vertical",
            "padding_x": 10, "padding_y": 10, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [400, 100],
            "palette": "bw",
            "autoflip": False,
            "dither": True,
            "orientation": "vertical",
            "padding_x": 10, "padding_y": 10, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [400, 100],
            "palette": "bwr",
            "autoflip": True,
            "dither": True,
            "orientation": "vertical",
            "padding_x": 10, "padding_y": 10, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [400, 100],
            "palette": "bwy",
            "autoflip": True,
            "dither": True,
            "orientation": "horizontal",
            "padding_x": 10, "padding_y": 10, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [500, 800],
            "palette": "bw",
            "autoflip": True,
            "dither": True,
            "orientation": "vertical",
            "padding_x": 0, "padding_y": 0, "fontsize": 12, "language": "en"
        }
    },
    {
        "name": "Inkyimage",
        "config": {
            "size": [500, 800],
            "palette": "bwr",
            "autoflip": True,
            "dither": True,
            "orientation": "vertical",
            "padding_x": 20, "padding_y": 20, "fontsize": 12, "language": "en"
        }
    },
]


class TestInkyImage(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.test_path = Path(cls.temp_dir.name) / "test.png"
        Image.new("RGB", (800, 600), "white").save(cls.test_path, "PNG")

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def test_generate_image(self):
        for test_case in tests:
            logger.info(f'test {tests.index(test_case) + 1} generating image..')
            config = {**test_case["config"], "path": str(self.test_path)}
            module = Module({**test_case, "config": config})
            im_black, im_colour = module.generate_image()
            logger.info('OK')
            if Config.USE_PREVIEW:
                merge(im_black, im_colour).show()
