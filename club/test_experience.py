from unittest.mock import patch

from django.test import TestCase

from .experience import youtube_id


class ExperienceTests(TestCase):
    @patch.dict("os.environ", EXPERIENCIA_YOUTUBE_URL="")
    def test_isolated_demo(self):
        response = self.client.get("/experiencia/")
        self.assertContains(response, "Reproductor de demostración")
        self.assertNotContains(response, "<iframe")
        self.assertNotContains(response, "site.css")

    @patch.dict("os.environ", EXPERIENCIA_YOUTUBE_URL="https://youtu.be/0123456789A")
    def test_video_requires_interaction(self):
        response = self.client.get("/experiencia/")
        self.assertContains(response, 'data-video="0123456789A"')
        self.assertNotContains(response, "<iframe")

    def test_overlay(self):
        response = self.client.get("/experiencia/?marcador=1")
        self.assertContains(response, 'id="score"')
        self.assertNotContains(response, "<nav")

    def test_video_allowlist(self):
        for url in [
            "https://youtu.be/0123456789A",
            "https://www.youtube.com/watch?v=0123456789A",
            "https://youtube.com/live/0123456789A?feature=share",
        ]:
            self.assertEqual(youtube_id(url), "0123456789A")
        self.assertFalse(youtube_id("https://youtu.be.example/0123456789A"))
        self.assertFalse(youtube_id("https://youtube.com/@club"))
