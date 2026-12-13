from .base import *  # noqa: F403

DEBUG = True
SHOP_DEMO_ORDERS = True
STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}  # noqa: F405
