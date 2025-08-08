from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/Auth/', include('auth_service.urls')),
    path('api/v1/Book/', include('book_service.urls')),
    path('api/v1/Subscription/', include('subscription_service.urls')),
]
