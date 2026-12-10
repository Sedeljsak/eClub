from django.contrib import admin

from .models import (
    IgralecProfil,
    Jedilnik,
    Klub,
    Komentar,
    Postavitev,
    PostavitevIgralec,
    Urnik,
)


@admin.register(Klub)
class KlubAdmin(admin.ModelAdmin):
    list_display = ('ime', 'mesto', 'ustvarjen')
    search_fields = ('ime', 'mesto')


@admin.register(IgralecProfil)
class IgralecProfilAdmin(admin.ModelAdmin):
    list_display = ('uporabnik', 'pozicija', 'stevilka_dresa', 'visina_cm', 'teza_kg', 'mocna_noga', 'status')
    list_filter = ('pozicija', 'mocna_noga', 'status', 'uporabnik__klub')
    search_fields = ('uporabnik__username', 'uporabnik__first_name', 'uporabnik__last_name')


@admin.register(Jedilnik)
class JedilnikAdmin(admin.ModelAdmin):
    list_display = ('naziv', 'klub', 'kalorije', 'avtor')
    list_filter = ('klub',)
    search_fields = ('naziv', 'opis')


@admin.register(Urnik)
class UrnikAdmin(admin.ModelAdmin):
    list_display = ('naslov', 'tip', 'klub', 'zacetek', 'konec', 'lokacija', 'jedilnik')
    list_filter = ('tip', 'klub')
    search_fields = ('naslov', 'lokacija', 'opis')


@admin.register(Komentar)
class KomentarAdmin(admin.ModelAdmin):
    list_display = ('igralec', 'trener', 'kontekst', 'dogodek', 'datum_cas')
    list_filter = ('kontekst', 'igralec__uporabnik__klub')
    search_fields = ('besedilo', 'igralec__uporabnik__first_name', 'igralec__uporabnik__last_name')


class PostavitevIgralecInline(admin.TabularInline):
    model = PostavitevIgralec
    extra = 0


@admin.register(Postavitev)
class PostavitevAdmin(admin.ModelAdmin):
    list_display = ('naziv', 'formacija', 'klub', 'trener', 'ustvarjeno')
    list_filter = ('formacija', 'klub')
    inlines = [PostavitevIgralecInline]
