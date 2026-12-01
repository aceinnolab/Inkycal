"""
inkycal_bring unittest
"""
import logging
import unittest

from inkycal.modules.inkycal_bring import Bring
from inkycal.utils.inky_image import Inkyimage
from tests import Config

merge = Inkyimage.merge

email = Config.BRING_EMAIL
password = Config.BRING_PASSWORD

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

tests = [
    {
        "name": "Bring",
        "config": {
            "size": [528, 343],
            "email": email,
            "password": password,
            "list_name": Config.BRING_LIST_NAME,
            "padding_x": 10,
            "padding_y": 10,
            "fontsize": 14,
            "language": "en"
        }
    },
]

sample_items = [
    {"name": "Milk", "specification": "2 Liters", "icon": None},
    {"name": "Canned tomatoes", "specification": "strained", "icon": None},
    {"name": "A custom item with a rather long name", "specification": "", "icon": None},
]


class TestBring(unittest.TestCase):

    def test_icon_key(self):
        self.assertEqual(Bring._icon_key("Crème fraîche"), "creme_fraiche")
        self.assertEqual(Bring._icon_key("Kürbis"), "kuerbis")
        self.assertEqual(Bring._icon_key("WC-Reiniger"), "wc_reiniger")
        self.assertEqual(Bring._icon_key("../../etc/passwd"), "etcpasswd")

    def test_missing_credentials(self):
        config = {"config": {**tests[0]["config"], "email": "", "password": ""}}
        with self.assertRaises(Exception):
            Bring(config)

    def test_generate_image_offline(self):
        """Render with sample data, no Bring! account required"""
        for count in (0, 3, 40):
            config = {"config": {**tests[0]["config"], "email": "a@example.com", "password": "x"}}
            module = Bring(config)
            module._fetch_sync = lambda: {
                "list_name": "Home", "items": (sample_items * 14)[:count]}
            im_black, im_colour = module.generate_image()
            self.assertEqual(im_black.size, (508, 323))
            self.assertEqual(im_colour.size, (508, 323))

    def test_generate_image(self):
        if email and password:
            for test in tests:
                print(f'test {tests.index(test) + 1} generating image..')
                module = Bring(test)
                im_black, im_colour = module.generate_image()
                print('OK')
                if Config.USE_PREVIEW:
                    merge(im_black, im_colour).show()
        else:
            print('No Bring! credentials given, omitting test')
