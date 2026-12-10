from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Vloga(models.TextChoices):
        GLAVNI_ADMIN = 'GLAVNI_ADMIN', 'Glavni admin'
        ADMIN_NK = 'ADMIN_NK', 'Admin NK'
        TRENER = 'TRENER', 'Trener'
        IGRALEC = 'IGRALEC', 'Igralec'

    vloga = models.CharField(
        max_length=20,
        choices=Vloga.choices,
        default=Vloga.IGRALEC,
        verbose_name='Vloga',
    )
    klub = models.ForeignKey(
        'clubs.Klub',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uporabniki',
        verbose_name='Klub',
    )

    class Meta:
        db_table = 'uporabnik'
        verbose_name = 'Uporabnik'
        verbose_name_plural = 'Uporabniki'

    @property
    def polno_ime(self):
        ime = f"{self.first_name} {self.last_name}".strip()
        return ime or self.username

    @property
    def inicialke(self):
        parts = [p for p in [self.first_name, self.last_name] if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        if parts:
            return parts[0][:2].upper()
        return self.username[:2].upper()

    def __str__(self):
        return f"{self.polno_ime} ({self.get_vloga_display()})"
