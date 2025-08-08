from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.utils import timezone
from phonenumber_field.modelfields import PhoneNumberField

from book_service.models import Book


class CustomUserManager(BaseUserManager):
    def create_user(self, username, email=None, phone=None, password=None, **extra_fields):
        if not email and not phone:
            raise ValueError('The Email or Phone number must be set')
        email = self.normalize_email(email) if email else None
        user = self.model(username=username, email=email, phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, phone=None, password=None, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        return self.create_user(username, email, phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=255, unique=True)
    email = models.EmailField(max_length=255, unique=True, null=True, blank=True)
    phone = PhoneNumberField(unique=True, null=True, blank=True)
    profile_pic = models.FileField(default='http://127.0.0.1:8000/')
    fav_books = models.ManyToManyField(Book, related_name='users')

    is_active = models.BooleanField(default=True)
    is_superuser = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    customer_id = models.CharField(max_length=255, unique=True, null=True)
    subscription_code = models.CharField(max_length=255, default='sub_code')

    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(blank=True, null=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    def get_full_name(self):
        return self.username

    def __str__(self):
        return f"{self.username}"


class OTP(models.Model):
    email_or_phone = models.CharField(max_length=255)
    code = models.CharField(max_length=6)
    expired_at = models.DateTimeField()

    def __str__(self):
        return f"{self.email_or_phone} - {self.code}"
