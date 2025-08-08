from django.utils.translation import get_language
from rest_framework import serializers

from .models import Category, Subject, Book


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name_en', 'name_fr', 'name_de', 'name_ar']

    def to_representation(self, instance):
        # Get the default representation (dict of the instance)
        representation = super().to_representation(instance)

        # Get the current language from the Accept-Language header
        lang = get_language()

        # Map the language to the appropriate field suffix
        name_field = f"name_{lang}"

        # Filter the fields based on the language
        if name_field in representation:
            representation['name'] = getattr(instance, name_field)

        # Remove other language-specific fields from the representation
        for field in [
            'name_en', 'name_fr', 'name_de', 'name_ar'
        ]:
            representation.pop(field, None)

        return representation


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ['id', 'name_en', 'name_fr', 'name_de', 'name_ar']

    def to_representation(self, instance):
        # Get the default representation (dict of the instance)
        representation = super().to_representation(instance)

        # Get the current language from the Accept-Language header
        lang = get_language()

        # Map the language to the appropriate field suffix
        name_field = f"name_{lang}"

        # Filter the fields based on the language
        if name_field in representation:
            representation['name'] = getattr(instance, name_field)

        # Remove other language-specific fields from the representation
        for field in [
            'name_en', 'name_fr', 'name_de', 'name_ar'
        ]:
            representation.pop(field, None)

        return representation


class BookSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    subjects = SubjectSerializer(read_only=True, many=True)

    class Meta:
        model = Book
        fields = '__all__'

    def to_representation(self, instance):
        # Get the default representation (dict of the instance)
        representation = super().to_representation(instance)

        # Get the current language from the Accept-Language header
        lang = get_language()

        # Map the language to the appropriate field suffix
        title_field = f"title_{lang}"
        description_field = f"description_{lang}"

        # Filter the fields based on the language
        if title_field in representation:
            representation['title'] = getattr(instance, title_field)
        if description_field in representation:
            representation['description'] = getattr(instance, description_field)

        # Remove other language-specific fields from the representation
        for field in [
            'title_en', 'title_fr', 'title_de', 'title_ar',
            'description_en', 'description_fr', 'description_de', 'description_ar'
        ]:
            representation.pop(field, None)

        return representation


class BookCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = '__all__'
