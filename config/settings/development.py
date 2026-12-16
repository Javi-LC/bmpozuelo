from .base import *  # noqa: F403

DEBUG = True
SHOP_DEMO_ORDERS = True
SUPPORT_REQUIRES_PRIVACY_PAGE = False
STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}  # noqa: F405
