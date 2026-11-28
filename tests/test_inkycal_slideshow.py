"""
Slideshow test (inkycal_slideshow)
"""
import logging
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from inkycal.modules.inkycal_slideshow import Slideshow
from inkycal.utils.inky_image import Inkyimage
from tests import Config

merge = Inkyimage.merge

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

tests = [
    {
        "name": "Slideshow",
        "config": {
            "size": [400, 200],
            "palette": "bwy",
            "autoflip": True,
            "orientation": "vertical",
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "name": "Slideshow",
        "config": {
            "size": [800, 500],
            "palette": "bw",
            "autoflip": True,
            "orientation": "vertical",
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "name": "Slideshow",
        "config": {
            "size": [400, 100],
            "palette": "bwr",
            "autoflip": False,
            "orientation": "vertical",
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "name": "Slideshow",
        "config": {
            "size": [400, 100],
            "palette": "bwy",
            "autoflip": True,
            "orientation": "vertical",
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "name": "Slideshow",
        "config": {
            "size": [400, 100],
            "palette": "bwy",
            "autoflip": True,
            "orientation": "horizontal",
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "name": "Slideshow",
        "config": {
            "size": [500, 800],
            "palette": "bw",
            "autoflip": True,
            "orientation": "vertical",
            "padding_x": 0,
            "padding_y": 0,
            "fontsize": 12,
            "language": "en"
        }
    },
    {
        "position": 1,
        "name": "Slideshow",
        "config": {
            "size": [500, 800],
            "palette": "bwr",
            "autoflip": True,
            "orientation": "vertical",
            "padding_x": 20,
            "padding_y": 20,
            "fontsize": 12,
            "language": "en"
        }
    },
]


class TestSlideshow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.test_path = Path(cls.temp_dir.name)
        Image.new("RGB", (800, 600), "white").save(cls.test_path / "0.png")
        Image.new("RGB", (800, 600), "black").save(cls.test_path / "1.png")

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def make_module(self, test_case):
        config = {**test_case["config"], "path": str(self.test_path)}
        return Slideshow({**test_case, "config": config})

    def test_generate_image(self):
        for test_case in tests:
            logger.info(f'test {tests.index(test_case) + 1} generating image..')
            module = self.make_module(test_case)
            im_black, im_colour = module.generate_image()
            logger.info('OK')
            if Config.USE_PREVIEW:
                merge(im_black, im_colour).show()

    def test_switch_to_next_image(self):
        logger.info(f'testing switching to next images..')
        module = self.make_module(tests[0])
        im_black, im_colour = module.generate_image()
        if Config.USE_PREVIEW:
            merge(im_black, im_colour).show()

        im_black, im_colour = module.generate_image()
        if Config.USE_PREVIEW:
            merge(im_black, im_colour).show()

        im_black, im_colour = module.generate_image()
        if Config.USE_PREVIEW:
            merge(im_black, im_colour).show()

        logger.info('OK')
