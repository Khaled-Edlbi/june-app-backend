from django.db.models import Q
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination

from .models import Book
from .serializers import BookSerializer, BookCreateSerializer


class PageSetPagination(PageNumberPagination):
    page_size = 10


class BookListApiView(generics.ListAPIView):
    pagination_class = PageSetPagination
    serializer_class = BookSerializer

    def get_queryset(self):
        queryset = Book.objects.all()

        category_param = self.request.query_params.get('category')
        search_param = self.request.query_params.get('search')

        if category_param:
            if category_param == 'favourite':
                fav_books = self.request.user.fav_books.all()
                queryset = queryset.filter(
                    id__in=fav_books.values_list('id', flat=True)
                )

            else:
                queryset = queryset.filter(category__name_en__icontains=category_param)

        if search_param:
            search_conditions = (
                Q(subjects__name_en__icontains=search_param) |
                Q(subjects__name_fr__icontains=search_param) |
                Q(subjects__name_de__icontains=search_param) |
                Q(subjects__name_ar__icontains=search_param) |
                Q(title_en__icontains=search_param) |
                Q(title_fr__icontains=search_param) |
                Q(title_de__icontains=search_param) |
                Q(title_ar__icontains=search_param) |
                Q(description_en__icontains=search_param) |
                Q(description_fr__icontains=search_param) |
                Q(description_de__icontains=search_param) |
                Q(description_ar__icontains=search_param)
            )
            queryset = queryset.filter(search_conditions)

        return queryset.order_by('-updated')


class BookRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer


class BookCreateAPIView(generics.CreateAPIView):
    queryset = Book.objects.all()
    serializer_class = BookCreateSerializer


class BookUpdateAPIView(generics.UpdateAPIView):
    queryset = Book.objects.all()
    serializer_class = BookCreateSerializer


class BookDeleteAPIView(generics.DestroyAPIView):
    queryset = Book.objects.all()
