from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from clubs.models import (
    IgralecProfil,
    Jedilnik,
    Klub,
    Komentar,
    Postavitev,
    PostavitevIgralec,
    Urnik,
)


class Command(BaseCommand):
    help = 'Napolni bazo z začetnimi testnimi podatki za eClub (NK eClub, igralci, trener, admin, urnik, jedilniki, postavitve, komentarji).'

    def handle(self, *args, **options):
        klub, _ = Klub.objects.get_or_create(
            ime='NK eClub',
            defaults={'mesto': 'Ljubljana'},
        )

        # Glavni admin (superuser)
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@eclub.si',
                password='admin1234',
                first_name='Glavni',
                last_name='Admin',
                vloga=User.Vloga.GLAVNI_ADMIN,
            )

        # Admin NK
        admin_nk, created = User.objects.get_or_create(
            username='jstrbelj_admin',
            defaults={
                'first_name': 'Jan',
                'last_name': 'Štrbelj',
                'email': 'admin.nk@eclub.si',
                'vloga': User.Vloga.ADMIN_NK,
                'klub': klub,
            },
        )
        if created:
            admin_nk.set_password('eclub1234')
            admin_nk.save()

        # Trener
        trener, created = User.objects.get_or_create(
            username='osedeljsak',
            defaults={
                'first_name': 'Ožbej',
                'last_name': 'Sedeljšak',
                'email': 'trener@eclub.si',
                'vloga': User.Vloga.TRENER,
                'klub': klub,
            },
        )
        if created:
            trener.set_password('eclub1234')
            trener.save()

        # 12 igralcev iz prototipa
        players_spec = [
            ('lnovak', 'Luka', 'Novak', 'GK', 1, 190, 85, 'desna', 'aktiven'),
            ('tkovac', 'Tilen', 'Kovač', 'RB', 2, 178, 73, 'desna', 'aktiven'),
            ('zkranjc', 'Žan', 'Kranjc', 'CB', 4, 187, 81, 'desna', 'aktiven'),
            ('apirc', 'Anže', 'Pirc', 'CB', 5, 186, 80, 'leva', 'aktiven'),
            ('mvidmar', 'Miha', 'Vidmar', 'LB', 3, 177, 72, 'leva', 'aktiven'),
            ('rzupan', 'Rok', 'Zupan', 'CM', 6, 181, 75, 'desna', 'aktiven'),
            ('npurgar', 'Nik', 'Purgar', 'CM', 8, 179, 71, 'leva', 'aktiven'),
            ('nkos', 'Nejc', 'Kos', 'CM', 14, 180, 74, 'obe', 'aktiven'),
            ('jstrbelj', 'Jan', 'Štrbelj', 'LW', 7, 182, 76, 'desna', 'aktiven'),
            ('lhorvat', 'Luka', 'Horvat', 'ST', 9, 188, 82, 'desna', 'aktiven'),
            ('amlakar', 'Aljaž', 'Mlakar', 'RW', 11, 176, 70, 'leva', 'aktiven'),
            ('dgolob', 'David', 'Golob', 'ST', 19, 184, 79, 'desna', 'poskodovan'),
        ]

        profiles_by_user = {}
        for uname, first, last, pos, num, h, w, foot, status in players_spec:
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'first_name': first,
                    'last_name': last,
                    'vloga': User.Vloga.IGRALEC,
                    'klub': klub,
                },
            )
            if u_created:
                u.set_password('eclub1234')
                u.save()
            profil, _ = IgralecProfil.objects.get_or_create(
                uporabnik=u,
                defaults={
                    'pozicija': pos,
                    'stevilka_dresa': num,
                    'visina_cm': h,
                    'teza_kg': w,
                    'mocna_noga': foot,
                    'status': status,
                },
            )
            profiles_by_user[uname] = profil

        # Jedilniki
        m1, _ = Jedilnik.objects.get_or_create(
            klub=klub,
            naziv='Športna malica',
            defaults={
                'avtor': admin_nk,
                'opis': 'Polnozrnati kruh, piščančja prsa, banana, voda.',
                'kalorije': 520,
            },
        )
        m2, _ = Jedilnik.objects.get_or_create(
            klub=klub,
            naziv='Kosilo po treningu',
            defaults={
                'avtor': admin_nk,
                'opis': 'Rižota s piščancem, mešana solata, sveže sadje.',
                'kalorije': 650,
            },
        )
        m3, _ = Jedilnik.objects.get_or_create(
            klub=klub,
            naziv='Zajtrk pred tekmo',
            defaults={
                'avtor': admin_nk,
                'opis': 'Ovseni kosmiči z grškim jogurtom, borovnicami in medom.',
                'kalorije': 540,
            },
        )

        # Urnik za tekoči teden
        today = timezone.localdate()
        monday = today - timedelta(days=today.weekday())
        tz = timezone.get_current_timezone()

        def mk_dt(day_offset, hour, minute=0):
            return timezone.make_aware(
                datetime.combine(monday + timedelta(days=day_offset), time(hour, minute)),
                tz,
            )

        if not Urnik.objects.filter(klub=klub).exists():
            ev_kond = Urnik.objects.create(
                klub=klub, avtor=trener, naslov='Kondicijski trening', tip=Urnik.Tip.TRENING,
                zacetek=mk_dt(0, 9, 0), konec=mk_dt(0, 10, 30),
                lokacija='Glavno igrišče', opis='Intervalni teki in delo z žogo.',
            )
            Urnik.objects.create(
                klub=klub, avtor=admin_nk, naslov='Malica', tip=Urnik.Tip.OBROK,
                zacetek=mk_dt(0, 12, 0), konec=mk_dt(0, 13, 0),
                lokacija='Klubska jedilnica', opis=m1.opis, jedilnik=m1,
            )
            Urnik.objects.create(
                klub=klub, avtor=trener, naslov='Regeneracijski trening', tip=Urnik.Tip.TRENING,
                zacetek=mk_dt(1, 9, 0), konec=mk_dt(1, 10, 30),
                lokacija='Telovadnica / Igrišče', opis='Raztezanje, lahki teki in tehnika podaj.',
            )
            Urnik.objects.create(
                klub=klub, avtor=admin_nk, naslov='Malica', tip=Urnik.Tip.OBROK,
                zacetek=mk_dt(2, 12, 0), konec=mk_dt(2, 13, 0),
                lokacija='Klubska jedilnica', opis=m1.opis, jedilnik=m1,
            )
            ev_maribor = Urnik.objects.create(
                klub=klub, avtor=trener, naslov='Tekma vs NK Maribor', tip=Urnik.Tip.TEKMA,
                zacetek=mk_dt(2, 15, 0), konec=mk_dt(2, 16, 30),
                lokacija='Glavni stadion', opis='Prvenstvena tekma proti NK Maribor.',
            )
            ev_takt = Urnik.objects.create(
                klub=klub, avtor=trener, naslov='Taktična analiza', tip=Urnik.Tip.TRENING,
                zacetek=mk_dt(2, 17, 30), konec=mk_dt(2, 19, 0),
                lokacija='Klubska soba', opis='Video analiza in postavitev 4-3-3.',
            )
            Urnik.objects.create(
                klub=klub, avtor=admin_nk, naslov='Malica', tip=Urnik.Tip.OBROK,
                zacetek=mk_dt(4, 12, 0), konec=mk_dt(4, 13, 0),
                lokacija='Klubska jedilnica', opis=m2.opis, jedilnik=m2,
            )
            Urnik.objects.create(
                klub=klub, avtor=trener, naslov='Tekma (Doma)', tip=Urnik.Tip.TEKMA,
                zacetek=mk_dt(4, 15, 0), konec=mk_dt(4, 16, 30),
                lokacija='Glavni stadion', opis='Pokalna tekma – zbor ob 14:00.',
            )

            # Zasebni komentarji trenerja
            Komentar.objects.create(
                igralec=profiles_by_user['npurgar'],
                trener=trener,
                dogodek=ev_kond,
                kontekst=Komentar.Kontekst.TRENING,
                besedilo='Odlično delo na današnjem kondicijskem treningu, opazen napredek pri hitrosti in prvem dotiku!',
            )
            Komentar.objects.create(
                igralec=profiles_by_user['npurgar'],
                trener=trener,
                dogodek=ev_maribor,
                kontekst=Komentar.Kontekst.TEKMA,
                besedilo='Dobra komunikacija in hitro postavljanje v obrambi med tekmo proti Mariboru. Nadaljuj z agresivnim pokrivanjem sredine.',
            )
            Komentar.objects.create(
                igralec=profiles_by_user['npurgar'],
                trener=trener,
                dogodek=ev_takt,
                kontekst=Komentar.Kontekst.TRENING,
                besedilo='Pri menjavi strani hitreje išči krilnega napadalca (LW) z dolgo podajo.',
            )
            Komentar.objects.create(
                igralec=profiles_by_user['lhorvat'],
                trener=trener,
                dogodek=ev_maribor,
                kontekst=Komentar.Kontekst.TEKMA,
                besedilo='Zelo dobro odkrivanje v prazen prostor in mirna realizacija.',
            )

        # Postavitve
        if not Postavitev.objects.filter(klub=klub).exists():
            p1 = Postavitev.objects.create(
                klub=klub,
                trener=trener,
                naziv='Tekma vs NK Maribor',
                formacija=Postavitev.Formacija.F_4_3_3,
            )
            slots_433 = {
                'GK': 'lnovak',
                'LB': 'mvidmar',
                'CB1': 'zkranjc',
                'CB2': 'apirc',
                'RB': 'tkovac',
                'CM1': 'rzupan',
                'CM2': 'npurgar',
                'CM3': 'nkos',
                'LW': 'jstrbelj',
                'ST': 'lhorvat',
                'RW': 'amlakar',
            }
            for slot_id, uname in slots_433.items():
                PostavitevIgralec.objects.create(
                    postavitev=p1,
                    igralec=profiles_by_user[uname],
                    vloga_v_ekipi=PostavitevIgralec.VlogaVEkipi.ZACETNA_11,
                    mesto_v_postavitvi=slot_id,
                )

            p2 = Postavitev.objects.create(
                klub=klub,
                trener=trener,
                naziv='Obrambna taktika (gostovanje)',
                formacija=Postavitev.Formacija.F_4_4_2,
            )
            slots_442 = {
                'GK': 'lnovak',
                'LB': 'mvidmar',
                'CB1': 'zkranjc',
                'CB2': 'apirc',
                'RB': 'tkovac',
                'LM': 'jstrbelj',
                'CM1': 'rzupan',
                'CM2': 'npurgar',
                'RM': 'amlakar',
                'ST1': 'lhorvat',
            }
            for slot_id, uname in slots_442.items():
                PostavitevIgralec.objects.create(
                    postavitev=p2,
                    igralec=profiles_by_user[uname],
                    vloga_v_ekipi=PostavitevIgralec.VlogaVEkipi.ZACETNA_11,
                    mesto_v_postavitvi=slot_id,
                )

        self.stdout.write(self.style.SUCCESS('eClub demo podatki so uspešno ustvarjeni!'))
