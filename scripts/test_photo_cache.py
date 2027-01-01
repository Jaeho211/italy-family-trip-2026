"""Photo caching must remain correct when sources or cache contents change."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_preview', ROOT / 'web/scripts/prepare_preview.py')
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


class PhotoCacheTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cache = self.root / 'cache'
        self.out = self.root / 'public'

    @staticmethod
    def write_photo(path, color='red'):
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (1800, 1000), color).save(path, 'JPEG')

    def test_required_cache_reuses_source_and_replaces_changed_source(self):
        def download(key, filename, dst):
            self.write_photo(dst, 'red' if filename == 'old.jpg' else 'blue')

        with patch.object(preview, 'fetch_photo', side_effect=download) as fetch, patch.object(preview.time, 'sleep') as sleep:
            self.assertFalse(preview.prepare_required_photo('sight', 'old.jpg', self.out, self.cache))
            self.assertTrue(preview.prepare_required_photo('sight', 'old.jpg', self.out, self.cache))
            self.assertTrue(preview.prepare_required_photo('another-id', 'old.jpg', self.out, self.cache))
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(sleep.call_count, 1)
            self.assertFalse(preview.prepare_required_photo('sight', 'new.jpg', self.out, self.cache))
            self.assertEqual(fetch.call_count, 2)
            with Image.open(self.out / 'sight.jpg') as image:
                self.assertGreater(image.getpixel((0, 0))[2], 200)

    def test_corrupt_thumbnail_regenerates_without_download_and_corrupt_full_downloads(self):
        with patch.object(preview, 'fetch_photo', side_effect=lambda key, filename, dst: self.write_photo(dst)) as fetch, patch.object(preview.time, 'sleep'):
            preview.prepare_required_photo('sight', 'same.jpg', self.out, self.cache)
            small = preview.photo_cache_file(self.cache, 'commons', 'same.jpg', 'small')
            small.write_bytes(b'corrupt')
            self.assertTrue(preview.prepare_required_photo('sight', 'same.jpg', self.out, self.cache))
            self.assertEqual(fetch.call_count, 1)
            self.assertTrue(preview.valid_cached_jpeg(small))
            full = preview.photo_cache_file(self.cache, 'commons', 'same.jpg', 'full')
            full.write_bytes(b'corrupt')
            self.assertFalse(preview.prepare_required_photo('sight', 'same.jpg', self.out, self.cache))
            self.assertEqual(fetch.call_count, 2)

    def test_optional_cache_uses_url_and_failed_replacement_removes_stale_output(self):
        old = 'https://example.com/old.jpg'
        new = 'https://example.com/new.jpg'
        cached = preview.photo_cache_file(self.cache, 'public-meal', old, 'small')
        self.write_photo(cached)
        target = self.out / 'sm/meal-public-demo.jpg'
        with patch.object(preview, 'MEAL_PHOTO_REGISTRY', {'publicPhotos': {'demo': {'imageUrl': old}}}), patch.object(preview.urllib.request, 'urlopen') as request:
            preview.prepare_public_meal_photos(self.out, self.cache)
            request.assert_not_called()
            self.assertTrue(preview.valid_cached_jpeg(target))
        with patch.object(preview, 'MEAL_PHOTO_REGISTRY', {'publicPhotos': {'demo': {'imageUrl': new}}}), patch.object(preview.urllib.request, 'urlopen', side_effect=OSError('unavailable')) as request:
            preview.prepare_public_meal_photos(self.out, self.cache)
            request.assert_called_once()
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
