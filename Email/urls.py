from django.contrib import admin
from django.urls import path, include
from EmailApp import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Home page
    path('', views.index, name='index'),

    # Include EmailApp URLs
    path('', include('EmailApp.urls')),
]