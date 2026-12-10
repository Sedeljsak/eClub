from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render

from .models import User


def domov(request):
    if not request.user.is_authenticated:
        return redirect('prijava')

    vloga = request.user.vloga
    if vloga == User.Vloga.IGRALEC:
        return redirect('igralec_pogled')
    if vloga == User.Vloga.TRENER:
        return redirect('trener_pogled')
    if vloga == User.Vloga.ADMIN_NK:
        return redirect('admin_nk_pogled')
    return redirect('/admin/')


def prijava(request):
    if request.user.is_authenticated:
        return redirect('domov')

    napaka = None
    username_val = ''
    if request.method == 'POST':
        username_val = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username_val, password=password)
        if user is not None:
            login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('domov')
        else:
            existing = User.objects.filter(username=username_val).first()
            if existing and not existing.is_active:
                napaka = 'Ta uporabniški račun je trenutno onemogočen. Obrni se na Admina NK.'
            else:
                napaka = 'Napačno uporabniško ime ali geslo.'

    return render(request, 'accounts/login.html', {
        'napaka': napaka,
        'username_val': username_val,
        'next': request.GET.get('next', ''),
    })


def odjava(request):
    logout(request)
    return redirect('prijava')
