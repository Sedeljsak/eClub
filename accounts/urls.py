from django.urls import path

from . import views

urlpatterns = [
    path('', views.domov, name='domov'),
    path('prijava/', views.prijava, name='prijava'),
    path('odjava/', views.odjava, name='odjava'),
]
