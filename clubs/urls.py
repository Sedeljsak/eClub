from django.urls import path

from . import views

urlpatterns = [
    # Pogledi (HTML)
    path('igralec/', views.igralec_pogled, name='igralec_pogled'),
    path('trener/', views.trener_pogled, name='trener_pogled'),
    path('admin-nk/', views.admin_nk_pogled, name='admin_nk_pogled'),

    # API za igralca
    path('api/igralec/urnik/', views.api_igralec_urnik, name='api_igralec_urnik'),
    path('api/igralec/komentarji/', views.api_igralec_komentarji, name='api_igralec_komentarji'),

    # API za trenerja
    path('api/trener/dashboard/', views.api_trener_dashboard, name='api_trener_dashboard'),
    path('api/trener/postavitve/', views.api_trener_postavitve, name='api_trener_postavitve'),
    path('api/trener/postavitve/<int:pk>/', views.api_trener_postavitev_detail, name='api_trener_postavitev_detail'),
    path('api/trener/urnik/', views.api_trener_urnik, name='api_trener_urnik'),
    path('api/trener/urnik/<int:pk>/', views.api_trener_urnik_detail, name='api_trener_urnik_detail'),
    path('api/trener/komentarji/', views.api_trener_komentarji, name='api_trener_komentarji'),

    # API za Admina NK
    path('api/admin-nk/dashboard/', views.api_admin_dashboard, name='api_admin_dashboard'),
    path('api/admin-nk/clani/', views.api_admin_clani, name='api_admin_clani'),
    path('api/admin-nk/clani/<int:pk>/', views.api_admin_clan_detail, name='api_admin_clan_detail'),
    path('api/admin-nk/clani/<int:pk>/toggle-active/', views.api_admin_clan_toggle, name='api_admin_clan_toggle'),
    path('api/admin-nk/jedilniki/', views.api_admin_jedilniki, name='api_admin_jedilniki'),
    path('api/admin-nk/jedilniki/<int:pk>/', views.api_admin_jedilnik_detail, name='api_admin_jedilnik_detail'),
    path('api/admin-nk/urnik-obrok/', views.api_admin_urnik_obrok, name='api_admin_urnik_obrok'),
    path('api/admin-nk/urnik-obrok/<int:pk>/', views.api_admin_urnik_obrok_detail, name='api_admin_urnik_obrok_detail'),
]
