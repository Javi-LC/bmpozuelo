from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Punto de extensión estable desde la primera migración; sin registro público."""
