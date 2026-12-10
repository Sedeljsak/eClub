import json
from datetime import datetime, time, timedelta

from django.test import Client, TestCase
from django.urls import reverse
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


class EClubBackendTests(TestCase):
    def setUp(self):
        self.klub = Klub.objects.create(ime='NK Test', mesto='Ljubljana')
        self.admin_nk = User.objects.create_user(
            username='admin_nk', password='pw', first_name='Jan', last_name='Admin',
            vloga=User.Vloga.ADMIN_NK, klub=self.klub,
        )
        self.trener = User.objects.create_user(
            username='trener', password='pw', first_name='Ožbej', last_name='Trener',
            vloga=User.Vloga.TRENER, klub=self.klub,
        )
        self.igralec1_user = User.objects.create_user(
            username='igralec1', password='pw', first_name='Nik', last_name='Purgar',
            vloga=User.Vloga.IGRALEC, klub=self.klub,
        )
        self.igralec1 = IgralecProfil.objects.create(
            uporabnik=self.igralec1_user, pozicija='CM', stevilka_dresa=8,
            visina_cm=179, teza_kg=71, mocna_noga='leva', status='aktiven',
        )
        self.igralec2_user = User.objects.create_user(
            username='igralec2', password='pw', first_name='Luka', last_name='Horvat',
            vloga=User.Vloga.IGRALEC, klub=self.klub,
        )
        self.igralec2 = IgralecProfil.objects.create(
            uporabnik=self.igralec2_user, pozicija='ST', stevilka_dresa=9,
        )
        self.client = Client()

    def test_role_redirect_on_home(self):
        self.client.login(username='igralec1', password='pw')
        res = self.client.get(reverse('domov'))
        self.assertRedirects(res, reverse('igralec_pogled'))

        self.client.login(username='trener', password='pw')
        res = self.client.get(reverse('domov'))
        self.assertRedirects(res, reverse('trener_pogled'))

        self.client.login(username='admin_nk', password='pw')
        res = self.client.get(reverse('domov'))
        self.assertRedirects(res, reverse('admin_nk_pogled'))

    def test_permissions_block_other_roles(self):
        self.client.login(username='igralec1', password='pw')
        self.assertEqual(self.client.get(reverse('trener_pogled')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin_nk_pogled')).status_code, 403)
        self.assertEqual(self.client.get(reverse('api_admin_dashboard')).status_code, 403)

    def test_player_sees_only_own_private_comments_and_club_schedule(self):
        Komentar.objects.create(
            igralec=self.igralec1, trener=self.trener, kontekst='trening', besedilo='Za Nika',
        )
        Komentar.objects.create(
            igralec=self.igralec2, trener=self.trener, kontekst='tekma', besedilo='Za Luko',
        )
        meal = Jedilnik.objects.create(
            klub=self.klub, avtor=self.admin_nk, naziv='Športna malica', opis='Sendvič', kalorije=500,
        )
        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        Urnik.objects.create(
            klub=self.klub, avtor=self.admin_nk, naslov='Malica', tip='obrok',
            zacetek=timezone.make_aware(datetime.combine(today, time(12, 0)), tz),
            konec=timezone.make_aware(datetime.combine(today, time(13, 0)), tz),
            lokacija='Jedilnica', jedilnik=meal,
        )

        self.client.login(username='igralec1', password='pw')
        res_c = self.client.get(reverse('api_igralec_komentarji'))
        self.assertEqual(res_c.status_code, 200)
        comments = res_c.json()['comments']
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0]['besedilo'], 'Za Nika')

        res_u = self.client.get(reverse('api_igralec_urnik'))
        self.assertEqual(res_u.status_code, 200)
        events = res_u.json()['events']
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['jedilnik']['naziv'], 'Športna malica')

    def test_coach_lineup_schedule_and_comment_apis(self):
        self.client.login(username='trener', password='pw')

        # Create lineup
        res = self.client.post(
            reverse('api_trener_postavitve'),
            data=json.dumps({'name': 'Pokal', 'formation': '4-3-3'}),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 201)
        lineup_id = res.json()['lineup']['id']

        # Save slots
        res_put = self.client.put(
            reverse('api_trener_postavitev_detail', args=[lineup_id]),
            data=json.dumps({
                'name': 'Pokal',
                'formation': '4-4-2',
                'slots': {'CM1': self.igralec1.id, 'ST1': self.igralec2.id},
            }),
            content_type='application/json',
        )
        self.assertEqual(res_put.status_code, 200)
        self.assertEqual(PostavitevIgralec.objects.filter(postavitev_id=lineup_id).count(), 2)

        # Duplicate player in slots should fail
        res_dup = self.client.put(
            reverse('api_trener_postavitev_detail', args=[lineup_id]),
            data=json.dumps({
                'formation': '4-4-2',
                'slots': {'CM1': self.igralec1.id, 'ST1': self.igralec1.id},
            }),
            content_type='application/json',
        )
        self.assertEqual(res_dup.status_code, 400)

        # Add event (trening)
        res_ev = self.client.post(
            reverse('api_trener_urnik'),
            data=json.dumps({
                'naslov': 'Taktični trening',
                'tip': 'trening',
                'datum': (timezone.localdate() + timedelta(days=1)).isoformat(),
                'ura_od': '17:00',
                'ura_do': '18:30',
                'lokacija': 'Glavno igrišče',
            }),
            content_type='application/json',
        )
        self.assertEqual(res_ev.status_code, 201)

        # Add comment
        res_cm = self.client.post(
            reverse('api_trener_komentarji'),
            data=json.dumps({
                'playerId': self.igralec1.id,
                'kontekst': 'trening',
                'besedilo': 'Super delo!',
            }),
            content_type='application/json',
        )
        self.assertEqual(res_cm.status_code, 201)
        self.assertEqual(Komentar.objects.filter(igralec=self.igralec1).count(), 1)

    def test_admin_nk_members_and_meals_apis(self):
        self.client.login(username='admin_nk', password='pw')

        # Create player
        res_m = self.client.post(
            reverse('api_admin_clani'),
            data=json.dumps({
                'first': 'Marko',
                'last': 'Novak',
                'username': 'mnovak',
                'role': 'IGRALEC',
                'pos': 'GK',
                'jersey': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(res_m.status_code, 201)
        member_id = res_m.json()['member']['id']

        # Toggle active
        res_t = self.client.post(reverse('api_admin_clan_toggle', args=[member_id]))
        self.assertEqual(res_t.status_code, 200)
        self.assertFalse(res_t.json()['active'])

        # Create meal
        res_meal = self.client.post(
            reverse('api_admin_jedilniki'),
            data=json.dumps({'name': 'Kosilo', 'kcal': 700, 'desc': 'Testenine s piščancem'}),
            content_type='application/json',
        )
        self.assertEqual(res_meal.status_code, 201)
        meal_id = res_meal.json()['meal']['id']

        # Schedule meal
        res_sm = self.client.post(
            reverse('api_admin_urnik_obrok'),
            data=json.dumps({
                'mealId': meal_id,
                'date': timezone.localdate().isoformat(),
                'time': '12:00 – 13:00',
            }),
            content_type='application/json',
        )
        self.assertEqual(res_sm.status_code, 201)
        sched_id = res_sm.json()['scheduledMeal']['id']
        self.assertTrue(Urnik.objects.filter(pk=sched_id, tip='obrok').exists())

        # Remove scheduled meal
        res_del = self.client.delete(reverse('api_admin_urnik_obrok_detail', args=[sched_id]))
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Urnik.objects.filter(pk=sched_id).exists())
