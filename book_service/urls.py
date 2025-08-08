from django.urls import path

from .views import (
    BookListApiView,
    BookRetrieveAPIView,
    BookCreateAPIView,
    BookUpdateAPIView,
    BookDeleteAPIView
)


urlpatterns = [
    path('GetAll', BookListApiView.as_view(), name='get-books'),
    path('GetById/<int:pk>', BookRetrieveAPIView.as_view(), name='get-book'),
    path('Create', BookCreateAPIView.as_view(), name='create-book'),
    path('Update/<int:pk>', BookUpdateAPIView.as_view(), name='update-book'),
    path('Delete/<int:pk>', BookDeleteAPIView.as_view(), name='delete-book'),
]
