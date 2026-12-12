from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.core.management import call_command
from django.test import TestCase
from PIL import Image
from wagtail.models import Site

from .instagram import InstagramClient, InstagramSyncError, sync_instagram
from .models import ClubSettings, InstagramFeedPost


def remote_post(number):
    return {
        "id": str(number),
        "media_type": "IMAGE",
        "media_url": "https://scontent.cdninstagram.com/photo",
        "permalink": f"https://www.instagram.com/p/TEST_{number}/",
        "timestamp": f"2026-11-{number:02}T10:00:00+00:00",
    }


class InstagramSyncTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap_club", stdout=StringIO())
        site = Site.objects.get(is_default_site=True)
        config = ClubSettings.for_site(site)
        config.instagram_url = "https://www.instagram.com/bmpozuelocva/"
        config.instagram_sync_reference = "PRUEBA-LOCAL"
        config.save()

    def setUp(self):
        self.config = ClubSettings.for_site(Site.objects.get(is_default_site=True))

    def test_reads_all_graph_pages_using_cursors(self):
        client = InstagramClient("example-token", "v25.0")
        with patch.object(
            client,
            "get",
            side_effect=[
                {"username": "bmpozuelocva"},
                {
                    "data": [remote_post(1)],
                    "paging": {"next": "https://example.invalid", "cursors": {"after": "a"}},
                },
                {"data": [remote_post(2)]},
            ],
        ) as request:
            self.assertEqual(list(client.posts("bmpozuelocva")), [remote_post(1), remote_post(2)])
        self.assertEqual(request.call_args.args, ("me/media",))
        self.assertEqual(request.call_args.kwargs["after"], "a")

    def test_serves_six_items_and_links_to_older_posts(self):
        client = Mock()
        client.posts.return_value = iter(remote_post(number) for number in range(1, 10))
        with patch("club.instagram.thumbnail", return_value=None):
            self.assertEqual(sync_instagram(self.config, client), (9, 9))
        response = self.client.get("/")
        self.assertContains(response, "data-instagram-link", count=6)
        self.assertContains(response, "?instagram_page=2#instagram")
        self.assertNotContains(response, "TEST_1/")
        older = self.client.get("/?instagram_page=2")
        self.assertContains(older, "data-instagram-link", count=3)
        self.assertContains(older, "TEST_1/")
        self.assertNotContains(older, "TEST_9/")
        self.assertNotContains(older, "data-instagram-more")

    def test_failed_sync_keeps_posts_and_successfully_removed_images_are_revoked(self):
        content = BytesIO()
        Image.new("RGB", (20, 20)).save(content, "WEBP")
        client = Mock()
        client.posts.return_value = iter([remote_post(1), remote_post(2)])
        with (
            TemporaryDirectory() as media,
            self.settings(MEDIA_ROOT=media),
            patch("club.instagram.thumbnail", return_value=content.getvalue()) as image,
        ):
            sync_instagram(self.config, client)
            self.assertEqual(image.call_count, 2)
            client.posts.side_effect = InstagramSyncError("Simulación de error")
            with self.assertRaises(InstagramSyncError):
                sync_instagram(self.config, client)
            self.assertEqual(InstagramFeedPost.objects.filter(is_listed=True).count(), 2)

            client.posts.side_effect = None
            client.posts.return_value = iter([remote_post(2)])
            sync_instagram(self.config, client)
            self.assertEqual(image.call_count, 2)
            removed = InstagramFeedPost.objects.get(remote_id="1")
            self.assertFalse(removed.is_listed)
            self.assertFalse(removed.image.approved_for_publication)
