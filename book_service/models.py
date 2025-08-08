from django.db import models


class DateModels(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(DateModels):
    name_en = models.CharField(max_length=20)
    name_fr = models.CharField(max_length=20)
    name_de = models.CharField(max_length=20)
    name_ar = models.CharField(max_length=20)

    def __str__(self):
        return self.name_en


class Subject(DateModels):
    name_en = models.CharField(max_length=20)
    name_fr = models.CharField(max_length=20)
    name_de = models.CharField(max_length=20)
    name_ar = models.CharField(max_length=20)

    def __str__(self):
        return self.name_en


class Book(DateModels):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    subjects = models.ManyToManyField(Subject, related_name='books')

    image_url = models.URLField(max_length=5000, default="")
    pdf_url = models.URLField(max_length=5000, default="")

    title_en = models.CharField(max_length=255, blank=True, null=True)
    title_fr = models.CharField(max_length=255, blank=True, null=True)
    title_de = models.CharField(max_length=255, blank=True, null=True)
    title_ar = models.CharField(max_length=255, blank=True, null=True)

    description_en = models.TextField(blank=True, null=True)
    description_fr = models.TextField(blank=True, null=True)
    description_de = models.TextField(blank=True, null=True)
    description_ar = models.TextField(blank=True, null=True)

    rate = models.IntegerField(default=5)

    def __str__(self):
        return self.title_en or _('Untitled Book')
