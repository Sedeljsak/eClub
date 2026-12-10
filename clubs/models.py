from django.conf import settings
from django.db import models
from django.db.models import Q


class Klub(models.Model):
    ime = models.CharField(max_length=100, unique=True, verbose_name='Ime kluba')
    mesto = models.CharField(max_length=100, blank=True, verbose_name='Mesto')
    ustvarjen = models.DateTimeField(auto_now_add=True, verbose_name='Ustvarjen')

    class Meta:
        db_table = 'klub'
        verbose_name = 'Klub'
        verbose_name_plural = 'Klubi'
        ordering = ['ime']

    def __str__(self):
        return self.ime


class IgralecProfil(models.Model):
    class Pozicija(models.TextChoices):
        GK = 'GK', 'GK (Vratar)'
        CB = 'CB', 'CB (Osrednji branilec)'
        LB = 'LB', 'LB (Levi bočni)'
        RB = 'RB', 'RB (Desni bočni)'
        CDM = 'CDM', 'CDM (Defenzivni vezist)'
        CM = 'CM', 'CM (Vezist)'
        LM = 'LM', 'LM (Levi vezist)'
        RM = 'RM', 'RM (Desni vezist)'
        LW = 'LW', 'LW (Levo krilo)'
        RW = 'RW', 'RW (Desno krilo)'
        ST = 'ST', 'ST (Napadalec)'

    class MocnaNoga(models.TextChoices):
        LEVA = 'leva', 'Leva'
        DESNA = 'desna', 'Desna'
        OBE = 'obe', 'Obe'

    class Status(models.TextChoices):
        AKTIVEN = 'aktiven', 'Aktiven'
        POSKODOVAN = 'poskodovan', 'Poškodovan'
        ODSOTEN = 'odsoten', 'Odsoten'

    uporabnik = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='igralec_profil',
        verbose_name='Uporabnik',
    )
    pozicija = models.CharField(
        max_length=10,
        choices=Pozicija.choices,
        default=Pozicija.CM,
        verbose_name='Glavna pozicija',
    )
    stevilka_dresa = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Številka dresa')
    datum_rojstva = models.DateField(null=True, blank=True, verbose_name='Datum rojstva')
    visina_cm = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Višina (cm)')
    teza_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Teža (kg)')
    mocna_noga = models.CharField(
        max_length=10,
        choices=MocnaNoga.choices,
        default=MocnaNoga.DESNA,
        blank=True,
        verbose_name='Močna noga',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AKTIVEN,
        verbose_name='Status',
    )

    class Meta:
        db_table = 'igralec_profil'
        verbose_name = 'Profil igralca'
        verbose_name_plural = 'Profili igralcev'
        ordering = ['stevilka_dresa', 'uporabnik__last_name']

    def __str__(self):
        dres = f"#{self.stevilka_dresa} " if self.stevilka_dresa is not None else ""
        return f"{dres}{self.uporabnik.polno_ime} ({self.pozicija})"


class Jedilnik(models.Model):
    klub = models.ForeignKey(
        Klub,
        on_delete=models.CASCADE,
        related_name='jedilniki',
        verbose_name='Klub',
    )
    avtor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='jedilniki',
        verbose_name='Avtor',
    )
    naziv = models.CharField(max_length=100, verbose_name='Naziv')
    opis = models.TextField(verbose_name='Opis')
    kalorije = models.PositiveIntegerField(null=True, blank=True, verbose_name='Kalorije (kcal)')

    class Meta:
        db_table = 'jedilnik'
        verbose_name = 'Jedilnik'
        verbose_name_plural = 'Jedilniki'
        ordering = ['-id']

    def __str__(self):
        return f"{self.naziv} ({self.klub.ime})"


class Urnik(models.Model):
    class Tip(models.TextChoices):
        TRENING = 'trening', 'Trening'
        TEKMA = 'tekma', 'Tekma'
        OBROK = 'obrok', 'Obrok'
        OSTALO = 'ostalo', 'Ostalo'

    klub = models.ForeignKey(
        Klub,
        on_delete=models.CASCADE,
        related_name='urnik_dogodki',
        verbose_name='Klub',
    )
    avtor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ustvarjeni_dogodki',
        verbose_name='Avtor',
    )
    naslov = models.CharField(max_length=100, verbose_name='Naslov')
    tip = models.CharField(
        max_length=20,
        choices=Tip.choices,
        default=Tip.TRENING,
        verbose_name='Tip dogodka',
    )
    zacetek = models.DateTimeField(verbose_name='Začetek')
    konec = models.DateTimeField(verbose_name='Konec')
    lokacija = models.CharField(max_length=150, blank=True, verbose_name='Lokacija')
    opis = models.TextField(blank=True, verbose_name='Opis')
    jedilnik = models.ForeignKey(
        Jedilnik,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dogodki',
        verbose_name='Jedilnik',
    )

    class Meta:
        db_table = 'urnik'
        verbose_name = 'Dogodek na urniku'
        verbose_name_plural = 'Urnik'
        ordering = ['zacetek']

    def __str__(self):
        return f"{self.naslov} ({self.get_tip_display()} · {self.zacetek:%d.%m.%Y %H:%M})"


class Komentar(models.Model):
    class Kontekst(models.TextChoices):
        TRENING = 'trening', 'Trening'
        TEKMA = 'tekma', 'Tekma'

    igralec = models.ForeignKey(
        IgralecProfil,
        on_delete=models.CASCADE,
        related_name='komentarji',
        verbose_name='Igralec',
    )
    trener = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='napisani_komentarji',
        verbose_name='Trener',
    )
    dogodek = models.ForeignKey(
        Urnik,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='komentarji',
        verbose_name='Dogodek',
    )
    kontekst = models.CharField(
        max_length=20,
        choices=Kontekst.choices,
        default=Kontekst.TRENING,
        verbose_name='Kontekst',
    )
    besedilo = models.TextField(verbose_name='Besedilo')
    datum_cas = models.DateTimeField(auto_now_add=True, verbose_name='Datum in čas')

    class Meta:
        db_table = 'komentar'
        verbose_name = 'Komentar'
        verbose_name_plural = 'Komentarji'
        ordering = ['-datum_cas']

    def __str__(self):
        return f"{self.trener.polno_ime} -> {self.igralec.uporabnik.polno_ime} ({self.kontekst})"


class Postavitev(models.Model):
    class Formacija(models.TextChoices):
        F_4_3_3 = '4-3-3', '4-3-3'
        F_4_4_2 = '4-4-2', '4-4-2'
        F_3_5_2 = '3-5-2', '3-5-2'

    klub = models.ForeignKey(
        Klub,
        on_delete=models.CASCADE,
        related_name='postavitve',
        verbose_name='Klub',
    )
    trener = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='postavitve',
        verbose_name='Trener',
    )
    dogodek = models.ForeignKey(
        Urnik,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='postavitve',
        verbose_name='Dogodek',
    )
    naziv = models.CharField(max_length=100, verbose_name='Naziv')
    formacija = models.CharField(
        max_length=20,
        choices=Formacija.choices,
        default=Formacija.F_4_3_3,
        verbose_name='Formacija',
    )
    ustvarjeno = models.DateTimeField(auto_now_add=True, verbose_name='Ustvarjeno')

    class Meta:
        db_table = 'postavitev'
        verbose_name = 'Postavitev'
        verbose_name_plural = 'Postavitve'
        ordering = ['-ustvarjeno']

    def __str__(self):
        return f"{self.naziv} ({self.formacija})"


class PostavitevIgralec(models.Model):
    class VlogaVEkipi(models.TextChoices):
        ZACETNA_11 = 'zacetna_11', 'Začetna 11'
        REZERVA = 'rezerva', 'Rezerva'

    postavitev = models.ForeignKey(
        Postavitev,
        on_delete=models.CASCADE,
        related_name='igralci',
        verbose_name='Postavitev',
    )
    igralec = models.ForeignKey(
        IgralecProfil,
        on_delete=models.CASCADE,
        related_name='postavitve',
        verbose_name='Igralec',
    )
    vloga_v_ekipi = models.CharField(
        max_length=20,
        choices=VlogaVEkipi.choices,
        default=VlogaVEkipi.ZACETNA_11,
        verbose_name='Vloga v ekipi',
    )
    mesto_v_postavitvi = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='Mesto v postavitvi',
    )

    class Meta:
        db_table = 'postavitev_igralec'
        verbose_name = 'Igralec v postavitvi'
        verbose_name_plural = 'Igralci v postavitvi'
        constraints = [
            models.UniqueConstraint(
                fields=['postavitev', 'igralec'],
                name='unique_igralec_v_postavitvi',
            ),
            models.UniqueConstraint(
                fields=['postavitev', 'mesto_v_postavitvi'],
                condition=Q(mesto_v_postavitvi__isnull=False),
                name='unique_mesto_v_postavitvi',
            ),
        ]

    def __str__(self):
        mesto = self.mesto_v_postavitvi or 'Rezerva'
        return f"{self.postavitev.naziv}: {self.igralec.uporabnik.polno_ime} ({mesto})"
