from django.urls import path

from . import views

urlpatterns = [
    path("", views.main, name="main"),
    path("events/", views.event_list, name="event_list"),
    path("events/<int:event_id>/", views.details, name="details"),
    path("<int:event_id>/reg/", views.reg, name="reg"),
    path("about/", views.about, name="about"),
    path("contacts/", views.contacts, name="contacts"),
    path("confirm/<str:token>/", views.confirm, name="confirm")
]