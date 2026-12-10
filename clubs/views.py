import json
from datetime import date, datetime, time, timedelta
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from accounts.models import User
from .models import (
    IgralecProfil,
    Jedilnik,
    Komentar,
    Postavitev,
    PostavitevIgralec,
    Urnik,
)

SL_MONTHS = [
    'jan', 'feb', 'mar', 'apr', 'maj', 'jun',
    'jul', 'avg', 'sep', 'okt', 'nov', 'dec',
]
SL_DAYS = ['Pon', 'Tor', 'Sre', 'Čet', 'Pet', 'Sob', 'Ned']


def vloga_zahtevana(*dovoljene_vloge, api=False):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                if api:
                    return JsonResponse({'error': 'Zahtevana je prijava.'}, status=401)
                return login_required(view_func)(request, *args, **kwargs)
            if request.user.is_superuser or request.user.vloga == User.Vloga.GLAVNI_ADMIN:
                return view_func(request, *args, **kwargs)
            if request.user.vloga not in dovoljene_vloge:
                if api:
                    return JsonResponse({'error': 'Nimaš dovoljenja za to dejanje.'}, status=403)
                return HttpResponseForbidden('Nimaš dovoljenja za dostop do te strani.')
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def _parse_json(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}'), None
    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse({'error': 'Neveljaven JSON format.'}, status=400)


def _format_sl_date(d):
    return f"{d.day}. {SL_MONTHS[d.month - 1]} {d.year}"


def _format_sl_datetime(dt):
    local_dt = timezone.localtime(dt)
    day_name = SL_DAYS[local_dt.weekday()]
    return f"{day_name}, {local_dt.day}. {local_dt.month}. · {local_dt:%H:%M}"


def _format_event_range(zacetek, konec):
    z = timezone.localtime(zacetek)
    k = timezone.localtime(konec)
    day_name = SL_DAYS[z.weekday()]
    return f"{day_name}, {z.day}. {z.month}. · {z:%H:%M} – {k:%H:%M}"


def _format_relative_time(dt):
    local_dt = timezone.localtime(dt)
    now = timezone.localtime(timezone.now())
    diff = now - local_dt
    if diff.total_seconds() < 60:
        return 'Pravkar'
    if diff.total_seconds() < 3600:
        mins = int(diff.total_seconds() // 60)
        return f'Pred {mins} min'
    if diff.days == 0:
        return f'Danes, {local_dt:%H:%M}'
    if diff.days == 1:
        return f'Včeraj, {local_dt:%H:%M}'
    if diff.days < 7:
        return f'Pred {diff.days} dnevi'
    return _format_sl_date(local_dt.date())


def _parse_time_str(val):
    parts = val.strip().split(':')
    if len(parts) != 2:
        raise ValueError('Neveljavna ura')
    return time(int(parts[0]), int(parts[1]))


def _parse_time_range(datum_str, start_str, end_str):
    d = date.fromisoformat(datum_str)
    t_start = _parse_time_str(start_str)
    t_end = _parse_time_str(end_str)
    tz = timezone.get_current_timezone()
    zacetek = timezone.make_aware(datetime.combine(d, t_start), tz)
    konec = timezone.make_aware(datetime.combine(d, t_end), tz)
    if konec <= zacetek:
        raise ValueError('Ura zaključka mora biti po uri začetka.')
    return zacetek, konec


def _serialize_player(profil):
    u = profil.uporabnik
    return {
        'id': profil.id,
        'user_id': u.id,
        'num': profil.stevilka_dresa if profil.stevilka_dresa is not None else 0,
        'name': u.polno_ime,
        'username': u.username,
        'pos': profil.pozicija,
        'visina': profil.visina_cm or 0,
        'teza': float(profil.teza_kg) if profil.teza_kg is not None else 0,
        'noga': profil.get_mocna_noga_display() if profil.mocna_noga else '—',
        'noga_code': profil.mocna_noga or 'desna',
        'status': profil.get_status_display(),
        'status_code': profil.status,
        'active': u.is_active,
    }


def _serialize_lineup(postavitev):
    slots = {}
    for pi in postavitev.igralci.select_related('igralec').all():
        if pi.mesto_v_postavitvi:
            slots[pi.mesto_v_postavitvi] = pi.igralec_id
    return {
        'id': postavitev.id,
        'name': postavitev.naziv,
        'formation': postavitev.formacija,
        'slots': slots,
    }


def _serialize_meal(jedilnik):
    return {
        'id': jedilnik.id,
        'name': jedilnik.naziv,
        'kcal': jedilnik.kalorije or 0,
        'desc': jedilnik.opis,
    }


# ============================================================================
# POGLED ZA IGRALCA (IGRALEC)
# ============================================================================

@vloga_zahtevana(User.Vloga.IGRALEC)
def igralec_pogled(request):
    profil = getattr(request.user, 'igralec_profil', None)
    return render(request, 'clubs/igralec.html', {
        'profil': profil,
        'klub': request.user.klub,
    })


@vloga_zahtevana(User.Vloga.IGRALEC, api=True)
@require_http_methods(['GET'])
def api_igralec_urnik(request):
    klub = request.user.klub
    today = timezone.localdate()

    week_start_param = request.GET.get('week_start')
    if week_start_param:
        try:
            week_start = date.fromisoformat(week_start_param)
        except ValueError:
            return JsonResponse({'error': 'Neveljaven format datuma week_start.'}, status=400)
    else:
        week_start = today - timedelta(days=today.weekday())

    week_end = week_start + timedelta(days=6)
    tz = timezone.get_current_timezone()
    range_start = timezone.make_aware(datetime.combine(week_start, time.min), tz)
    range_end = timezone.make_aware(datetime.combine(week_end, time.max), tz)

    events_data = []
    if klub:
        qs = (
            Urnik.objects.filter(klub=klub, zacetek__gte=range_start, zacetek__lte=range_end)
            .select_related('jedilnik')
            .order_by('zacetek')
        )
        for ev in qs:
            z = timezone.localtime(ev.zacetek)
            k = timezone.localtime(ev.konec)
            item = {
                'id': ev.id,
                'day': (z.date() - week_start).days,
                'start': round(z.hour + z.minute / 60.0, 2),
                'end': round(k.hour + k.minute / 60.0, 2),
                'tip': ev.tip,
                'naslov': ev.naslov,
                'lokacija': ev.lokacija or '—',
                'opis': ev.opis or '',
                'jedilnik': None,
            }
            if ev.jedilnik:
                item['jedilnik'] = {
                    'naziv': ev.jedilnik.naziv,
                    'opis': ev.jedilnik.opis,
                    'kalorije': ev.jedilnik.kalorije or 0,
                }
            events_data.append(item)

    today_idx = (today - week_start).days if week_start <= today <= week_end else -1
    week_label = (
        f"{week_start.day}. {SL_MONTHS[week_start.month - 1]} – "
        f"{week_end.day}. {SL_MONTHS[week_end.month - 1]} {week_end.year}"
    )

    return JsonResponse({
        'week_start': week_start.isoformat(),
        'week_end': week_end.isoformat(),
        'week_label': week_label,
        'today_idx': today_idx,
        'events': events_data,
    })


@vloga_zahtevana(User.Vloga.IGRALEC, api=True)
@require_http_methods(['GET'])
def api_igralec_komentarji(request):
    profil = getattr(request.user, 'igralec_profil', None)
    if not profil:
        return JsonResponse({'comments': []})

    qs = (
        Komentar.objects.filter(igralec=profil)
        .select_related('trener', 'dogodek')
        .order_by('-datum_cas')
    )
    comments = [
        {
            'id': k.id,
            'kontekst': k.kontekst,
            'trener': k.trener.polno_ime,
            'cas': _format_relative_time(k.datum_cas),
            'dogodek': k.dogodek.naslov if k.dogodek else 'Splošno',
            'besedilo': k.besedilo,
        }
        for k in qs
    ]
    return JsonResponse({'comments': comments})


# ============================================================================
# POGLED ZA TRENERJA (TRENER)
# ============================================================================

@vloga_zahtevana(User.Vloga.TRENER)
def trener_pogled(request):
    return render(request, 'clubs/trener.html', {
        'klub': request.user.klub,
        'today_iso': timezone.localdate().isoformat(),
    })


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['GET'])
def api_trener_dashboard(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'players': [], 'lineups': [], 'events': [], 'comments': []})

    players_qs = (
        IgralecProfil.objects.filter(uporabnik__klub=klub, uporabnik__is_active=True)
        .select_related('uporabnik')
        .order_by('stevilka_dresa', 'uporabnik__last_name')
    )
    lineups_qs = (
        Postavitev.objects.filter(klub=klub)
        .prefetch_related('igralci')
        .order_by('-ustvarjeno')
    )
    events_qs = (
        Urnik.objects.filter(klub=klub)
        .select_related('avtor', 'jedilnik')
        .order_by('-zacetek')[:50]
    )
    comments_qs = (
        Komentar.objects.filter(igralec__uporabnik__klub=klub)
        .select_related('igralec__uporabnik', 'trener', 'dogodek')
        .order_by('-datum_cas')[:50]
    )

    events = []
    for ev in events_qs:
        naslov = ev.naslov
        lokacija = ev.lokacija or '—'
        if ev.tip == Urnik.Tip.OBROK and ev.jedilnik:
            naslov = f"{ev.naslov} ({ev.jedilnik.naziv})"
            lokacija = f"{lokacija} · dodal Admin NK"
        events.append({
            'id': ev.id,
            'naslov': naslov,
            'tip': ev.tip,
            'cas': _format_event_range(ev.zacetek, ev.konec),
            'lokacija': lokacija,
            'opis': ev.opis or '',
            'can_delete': ev.tip in (Urnik.Tip.TRENING, Urnik.Tip.TEKMA),
        })

    comments = [
        {
            'id': c.id,
            'playerId': c.igralec_id,
            'playerName': c.igralec.uporabnik.polno_ime,
            'kontekst': c.kontekst,
            'dogodek': c.dogodek.naslov if c.dogodek else '',
            'cas': _format_relative_time(c.datum_cas),
            'besedilo': c.besedilo,
        }
        for c in comments_qs
    ]

    return JsonResponse({
        'players': [_serialize_player(p) for p in players_qs],
        'lineups': [_serialize_lineup(l) for l in lineups_qs],
        'events': events,
        'comments': comments,
    })


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['POST'])
def api_trener_postavitve(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'error': 'Trener ni dodeljen nobenemu klubu.'}, status=400)

    data, err = _parse_json(request)
    if err:
        return err

    naziv = (data.get('name') or '').strip()
    formacija = (data.get('formation') or Postavitev.Formacija.F_4_3_3).strip()
    if not naziv:
        return JsonResponse({'error': 'Vnesi naziv postavitve.'}, status=400)
    if formacija not in dict(Postavitev.Formacija.choices):
        return JsonResponse({'error': 'Neveljavna formacija.'}, status=400)

    postavitev = Postavitev.objects.create(
        klub=klub,
        trener=request.user,
        naziv=naziv,
        formacija=formacija,
    )
    return JsonResponse({'lineup': _serialize_lineup(postavitev)}, status=201)


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['PUT', 'DELETE'])
def api_trener_postavitev_detail(request, pk):
    postavitev = get_object_or_404(Postavitev, pk=pk, klub=request.user.klub)

    if request.method == 'DELETE':
        postavitev.delete()
        return JsonResponse({'deleted': True})

    data, err = _parse_json(request)
    if err:
        return err

    formacija = (data.get('formation') or postavitev.formacija).strip()
    naziv = (data.get('name') or postavitev.naziv).strip()
    slots = data.get('slots', {})

    if formacija not in dict(Postavitev.Formacija.choices):
        return JsonResponse({'error': 'Neveljavna formacija.'}, status=400)
    if not isinstance(slots, dict):
        return JsonResponse({'error': 'Polje slots mora biti slovar.'}, status=400)

    player_ids = [int(pid) for pid in slots.values() if pid is not None]
    if len(player_ids) != len(set(player_ids)):
        return JsonResponse({'error': 'Isti igralec ne sme biti na več pozicijah hkrati.'}, status=400)

    valid_players = set(
        IgralecProfil.objects.filter(
            id__in=player_ids,
            uporabnik__klub=request.user.klub,
        ).values_list('id', flat=True)
    )
    if len(valid_players) != len(player_ids):
        return JsonResponse({'error': 'Izbrani igralec ne pripada temu klubu.'}, status=400)

    with transaction.atomic():
        postavitev.naziv = naziv
        postavitev.formacija = formacija
        postavitev.save(update_fields=['naziv', 'formacija'])

        postavitev.igralci.all().delete()
        PostavitevIgralec.objects.bulk_create([
            PostavitevIgralec(
                postavitev=postavitev,
                igralec_id=int(player_id),
                vloga_v_ekipi=PostavitevIgralec.VlogaVEkipi.ZACETNA_11,
                mesto_v_postavitvi=str(slot_id),
            )
            for slot_id, player_id in slots.items()
            if player_id is not None
        ])

    return JsonResponse({'lineup': _serialize_lineup(postavitev)})


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['POST'])
def api_trener_urnik(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'error': 'Trener ni dodeljen nobenemu klubu.'}, status=400)

    data, err = _parse_json(request)
    if err:
        return err

    naslov = (data.get('naslov') or '').strip()
    tip = (data.get('tip') or Urnik.Tip.TRENING).strip()
    datum = (data.get('datum') or '').strip()
    ura_od = (data.get('ura_od') or '').strip()
    ura_do = (data.get('ura_do') or '').strip()
    lokacija = (data.get('lokacija') or 'Glavno igrišče').strip()
    opis = (data.get('opis') or '').strip()

    if not naslov or not datum or not ura_od or not ura_do:
        return JsonResponse({'error': 'Izpolni naslov, datum ter uro začetka in konca.'}, status=400)
    if tip not in (Urnik.Tip.TRENING, Urnik.Tip.TEKMA):
        return JsonResponse({'error': 'Trener lahko dodaja samo treninge in tekme.'}, status=400)

    try:
        zacetek, konec = _parse_time_range(datum, ura_od, ura_do)
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    ev = Urnik.objects.create(
        klub=klub,
        avtor=request.user,
        naslov=naslov,
        tip=tip,
        zacetek=zacetek,
        konec=konec,
        lokacija=lokacija,
        opis=opis,
    )
    return JsonResponse({
        'event': {
            'id': ev.id,
            'naslov': ev.naslov,
            'tip': ev.tip,
            'cas': _format_event_range(ev.zacetek, ev.konec),
            'lokacija': ev.lokacija,
            'opis': ev.opis,
            'can_delete': True,
        }
    }, status=201)


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['DELETE'])
def api_trener_urnik_detail(request, pk):
    ev = get_object_or_404(Urnik, pk=pk, klub=request.user.klub)
    if ev.tip not in (Urnik.Tip.TRENING, Urnik.Tip.TEKMA):
        return JsonResponse({'error': 'Obroke na urniku lahko briše samo Admin NK.'}, status=403)
    ev.delete()
    return JsonResponse({'deleted': True})


@vloga_zahtevana(User.Vloga.TRENER, api=True)
@require_http_methods(['POST'])
def api_trener_komentarji(request):
    data, err = _parse_json(request)
    if err:
        return err

    player_id = data.get('playerId')
    kontekst = (data.get('kontekst') or Komentar.Kontekst.TRENING).strip()
    besedilo = (data.get('besedilo') or '').strip()
    dogodek_id = data.get('dogodekId')

    if not player_id or not besedilo:
        return JsonResponse({'error': 'Izberi igralca in vnesi besedilo komentarja.'}, status=400)
    if kontekst not in dict(Komentar.Kontekst.choices):
        return JsonResponse({'error': 'Neveljaven kontekst komentarja.'}, status=400)

    igralec = get_object_or_404(IgralecProfil, pk=player_id, uporabnik__klub=request.user.klub)
    dogodek = None
    if dogodek_id:
        dogodek = Urnik.objects.filter(pk=dogodek_id, klub=request.user.klub).first()

    komentar = Komentar.objects.create(
        igralec=igralec,
        trener=request.user,
        dogodek=dogodek,
        kontekst=kontekst,
        besedilo=besedilo,
    )
    return JsonResponse({
        'comment': {
            'id': komentar.id,
            'playerId': komentar.igralec_id,
            'playerName': igralec.uporabnik.polno_ime,
            'kontekst': komentar.kontekst,
            'dogodek': dogodek.naslov if dogodek else '',
            'cas': _format_relative_time(komentar.datum_cas),
            'besedilo': komentar.besedilo,
        }
    }, status=201)


# ============================================================================
# POGLED ZA ADMINA NK (ADMIN_NK)
# ============================================================================

@vloga_zahtevana(User.Vloga.ADMIN_NK)
def admin_nk_pogled(request):
    return render(request, 'clubs/admin_nk.html', {
        'klub': request.user.klub,
        'today_iso': timezone.localdate().isoformat(),
    })


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['GET'])
def api_admin_dashboard(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'members': [], 'meals': [], 'scheduledMeals': []})

    users_qs = (
        User.objects.filter(klub=klub, vloga__in=[User.Vloga.TRENER, User.Vloga.IGRALEC])
        .select_related('igralec_profil')
        .order_by('-id')
    )
    members = []
    for u in users_qs:
        profil = getattr(u, 'igralec_profil', None)
        members.append({
            'id': u.id,
            'first': u.first_name,
            'last': u.last_name,
            'username': u.username,
            'role': u.vloga,
            'pos': profil.pozicija if profil else '—',
            'jersey': profil.stevilka_dresa if profil else None,
            'visina': profil.visina_cm if profil else None,
            'teza': float(profil.teza_kg) if (profil and profil.teza_kg is not None) else None,
            'noga': profil.mocna_noga if profil else 'desna',
            'status': profil.status if profil else 'aktiven',
            'active': u.is_active,
        })

    meals_qs = Jedilnik.objects.filter(klub=klub).order_by('-id')
    scheduled_qs = (
        Urnik.objects.filter(klub=klub, tip=Urnik.Tip.OBROK, jedilnik__isnull=False)
        .select_related('jedilnik')
        .order_by('-zacetek')[:30]
    )
    scheduled_meals = []
    for ev in scheduled_qs:
        z = timezone.localtime(ev.zacetek)
        k = timezone.localtime(ev.konec)
        scheduled_meals.append({
            'id': ev.id,
            'mealId': ev.jedilnik_id,
            'date': z.date().isoformat(),
            'time': f"{z:%H:%M} – {k:%H:%M}",
        })

    return JsonResponse({
        'members': members,
        'meals': [_serialize_meal(m) for m in meals_qs],
        'scheduledMeals': scheduled_meals,
    })


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['POST'])
def api_admin_clani(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'error': 'Admin NK ni dodeljen nobenemu klubu.'}, status=400)

    data, err = _parse_json(request)
    if err:
        return err

    first = (data.get('first') or '').strip()
    last = (data.get('last') or '').strip()
    username = (data.get('username') or '').strip()
    role = (data.get('role') or User.Vloga.IGRALEC).strip()
    password = (data.get('password') or '').strip() or 'eclub1234'

    if not first or not last or not username:
        return JsonResponse({'error': 'Izpolni ime, priimek in uporabniško ime.'}, status=400)
    if role not in (User.Vloga.TRENER, User.Vloga.IGRALEC):
        return JsonResponse({'error': 'Admin NK lahko dodaja samo trenerje in igralce.'}, status=400)

    try:
        with transaction.atomic():
            u = User.objects.create_user(
                username=username,
                password=password,
                first_name=first,
                last_name=last,
                vloga=role,
                klub=klub,
                is_active=True,
            )
            profil = None
            if role == User.Vloga.IGRALEC:
                profil = IgralecProfil.objects.create(
                    uporabnik=u,
                    pozicija=(data.get('pos') or IgralecProfil.Pozicija.CM),
                    stevilka_dresa=data.get('jersey') or None,
                    visina_cm=data.get('visina') or None,
                    teza_kg=data.get('teza') or None,
                    mocna_noga=data.get('noga') or IgralecProfil.MocnaNoga.DESNA,
                    status=data.get('status') or IgralecProfil.Status.AKTIVEN,
                )
    except IntegrityError:
        return JsonResponse({'error': f'Uporabniško ime "{username}" je že zasedeno.'}, status=400)

    return JsonResponse({
        'member': {
            'id': u.id,
            'first': u.first_name,
            'last': u.last_name,
            'username': u.username,
            'role': u.vloga,
            'pos': profil.pozicija if profil else '—',
            'jersey': profil.stevilka_dresa if profil else None,
            'visina': profil.visina_cm if profil else None,
            'teza': float(profil.teza_kg) if (profil and profil.teza_kg is not None) else None,
            'noga': profil.mocna_noga if profil else 'desna',
            'status': profil.status if profil else 'aktiven',
            'active': u.is_active,
        }
    }, status=201)


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['PUT'])
def api_admin_clan_detail(request, pk):
    u = get_object_or_404(
        User,
        pk=pk,
        klub=request.user.klub,
        vloga__in=[User.Vloga.TRENER, User.Vloga.IGRALEC],
    )
    data, err = _parse_json(request)
    if err:
        return err

    first = (data.get('first') or '').strip()
    last = (data.get('last') or '').strip()
    username = (data.get('username') or '').strip()
    role = (data.get('role') or u.vloga).strip()
    password = (data.get('password') or '').strip()

    if not first or not last or not username:
        return JsonResponse({'error': 'Izpolni ime, priimek in uporabniško ime.'}, status=400)
    if role not in (User.Vloga.TRENER, User.Vloga.IGRALEC):
        return JsonResponse({'error': 'Neveljavna vloga.'}, status=400)

    try:
        with transaction.atomic():
            u.first_name = first
            u.last_name = last
            u.username = username
            u.vloga = role
            if password:
                u.set_password(password)
            u.save()

            profil = getattr(u, 'igralec_profil', None)
            if role == User.Vloga.IGRALEC:
                if not profil:
                    profil = IgralecProfil(uporabnik=u)
                profil.pozicija = data.get('pos') or IgralecProfil.Pozicija.CM
                profil.stevilka_dresa = data.get('jersey') or None
                if 'visina' in data:
                    profil.visina_cm = data.get('visina') or None
                if 'teza' in data:
                    profil.teza_kg = data.get('teza') or None
                if 'noga' in data and data.get('noga'):
                    profil.mocna_noga = data.get('noga')
                if 'status' in data and data.get('status'):
                    profil.status = data.get('status')
                profil.save()
    except IntegrityError:
        return JsonResponse({'error': f'Uporabniško ime "{username}" je že zasedeno.'}, status=400)

    profil = getattr(u, 'igralec_profil', None)
    return JsonResponse({
        'member': {
            'id': u.id,
            'first': u.first_name,
            'last': u.last_name,
            'username': u.username,
            'role': u.vloga,
            'pos': profil.pozicija if (u.vloga == User.Vloga.IGRALEC and profil) else '—',
            'jersey': profil.stevilka_dresa if (u.vloga == User.Vloga.IGRALEC and profil) else None,
            'visina': profil.visina_cm if profil else None,
            'teza': float(profil.teza_kg) if (profil and profil.teza_kg is not None) else None,
            'noga': profil.mocna_noga if profil else 'desna',
            'status': profil.status if profil else 'aktiven',
            'active': u.is_active,
        }
    })


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['POST'])
def api_admin_clan_toggle(request, pk):
    u = get_object_or_404(
        User,
        pk=pk,
        klub=request.user.klub,
        vloga__in=[User.Vloga.TRENER, User.Vloga.IGRALEC],
    )
    u.is_active = not u.is_active
    u.save(update_fields=['is_active'])
    return JsonResponse({'id': u.id, 'active': u.is_active})


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['POST'])
def api_admin_jedilniki(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'error': 'Admin NK ni dodeljen nobenemu klubu.'}, status=400)

    data, err = _parse_json(request)
    if err:
        return err

    naziv = (data.get('name') or '').strip()
    opis = (data.get('desc') or '').strip()
    kalorije = data.get('kcal')

    if not naziv or not opis:
        return JsonResponse({'error': 'Vnesi naziv in opis obroka.'}, status=400)

    meal = Jedilnik.objects.create(
        klub=klub,
        avtor=request.user,
        naziv=naziv,
        opis=opis,
        kalorije=int(kalorije) if kalorije not in (None, '') else None,
    )
    return JsonResponse({'meal': _serialize_meal(meal)}, status=201)


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['PUT', 'DELETE'])
def api_admin_jedilnik_detail(request, pk):
    meal = get_object_or_404(Jedilnik, pk=pk, klub=request.user.klub)

    if request.method == 'DELETE':
        meal.delete()
        return JsonResponse({'deleted': True})

    data, err = _parse_json(request)
    if err:
        return err

    naziv = (data.get('name') or '').strip()
    opis = (data.get('desc') or '').strip()
    kalorije = data.get('kcal')

    if not naziv or not opis:
        return JsonResponse({'error': 'Vnesi naziv in opis obroka.'}, status=400)

    meal.naziv = naziv
    meal.opis = opis
    meal.kalorije = int(kalorije) if kalorije not in (None, '') else None
    meal.save(update_fields=['naziv', 'opis', 'kalorije'])
    return JsonResponse({'meal': _serialize_meal(meal)})


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['POST'])
def api_admin_urnik_obrok(request):
    klub = request.user.klub
    if not klub:
        return JsonResponse({'error': 'Admin NK ni dodeljen nobenemu klubu.'}, status=400)

    data, err = _parse_json(request)
    if err:
        return err

    meal_id = data.get('mealId')
    datum = (data.get('date') or '').strip()
    ura_od = (data.get('startTime') or '').strip()
    ura_do = (data.get('endTime') or '').strip()

    # Podpora tudi za format "12:00 – 13:00" ali "12:00 - 13:00"
    if not ura_od and data.get('time'):
        raw = data.get('time').replace('–', '-').replace('—', '-')
        parts = [p.strip() for p in raw.split('-')]
        if len(parts) == 2:
            ura_od, ura_do = parts[0], parts[1]

    if not meal_id or not datum or not ura_od or not ura_do:
        return JsonResponse({'error': 'Izberi obrok, datum in čas (od – do).'}, status=400)

    meal = get_object_or_404(Jedilnik, pk=meal_id, klub=klub)
    try:
        zacetek, konec = _parse_time_range(datum, ura_od, ura_do)
    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=400)

    ev = Urnik.objects.create(
        klub=klub,
        avtor=request.user,
        naslov='Malica',
        tip=Urnik.Tip.OBROK,
        zacetek=zacetek,
        konec=konec,
        lokacija='Klubska jedilnica',
        opis=meal.opis,
        jedilnik=meal,
    )
    z = timezone.localtime(ev.zacetek)
    k = timezone.localtime(ev.konec)
    return JsonResponse({
        'scheduledMeal': {
            'id': ev.id,
            'mealId': meal.id,
            'date': z.date().isoformat(),
            'time': f"{z:%H:%M} – {k:%H:%M}",
        }
    }, status=201)


@vloga_zahtevana(User.Vloga.ADMIN_NK, api=True)
@require_http_methods(['DELETE'])
def api_admin_urnik_obrok_detail(request, pk):
    ev = get_object_or_404(Urnik, pk=pk, klub=request.user.klub, tip=Urnik.Tip.OBROK)
    ev.delete()
    return JsonResponse({'deleted': True})
