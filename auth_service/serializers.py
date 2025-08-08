from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, OTP
from subscription_service.models import Subscription


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'password', 'is_verified']

    def validate(self, data):
        email = data.get('email', None)
        phone = data.get('phone', None)
        password = data.get('password')

        if not email and not phone:
            raise serializers.ValidationError(
                {'error': 'Either email or phone number must be provided.'}
            )

        try:
            validate_password(password)
        except ValidationError as e:
            raise serializers.ValidationError({'password': list(e.messages)})

        return data

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'phone',
            'profile_pic',
            'subscription_code'
        ]


class UserChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password1 = serializers.CharField(write_only=True)
    new_password2 = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Old password is not correct')
        return value

    def validate(self, data):
        if data['new_password1'] != data['new_password2']:
            raise serializers.ValidationError({'error': 'The two password fields did not match'})

        try:
            validate_password(data['new_password1'])
        except serializers.ValidationError as e:
            raise serializers.ValidationError({'error': list(e.messages)})

        return data

    def save(self, user):
        user.set_password(self.validated_data['new_password1'])
        user.save()


class UserResetPasswordSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False)
    code = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'phone', 'code', 'password']

    def validate(self, data):
        email = data.get('email')
        phone = data.get('phone')
        code = data.get('code')

        if not email and not phone:
            raise serializers.ValidationError('Either email or phone must be provided')

        try:
            validate_password(data.get('password'))
        except serializers.ValidationError as e:
            raise serializers.ValidationError({'error': list(e.messages)})

        otp_query = OTP.objects.filter(email_or_phone=email if email else phone, code=code)
        otp = otp_query.last()

        if not otp:
            raise serializers.ValidationError({'error': 'Invalid code'})

        if otp.expired_at < timezone.now():
            raise serializers.ValidationError({'error': 'This code has expired'})

        return data

    def update(self, instance, validated_data):
        password = validated_data.get('password', None)
        if password:
            # Hash the password before saving
            instance.password = make_password(password)
        instance.save()
        return instance


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user

        if not user.is_verified:
            raise serializers.ValidationError(
                {'verification_error': 'User email or phone is not verified'}
            )

        if not user.subscription_code:
            raise serializers.ValidationError(
                {'subscription_error': 'You do not have a subscription code'}
            )

        try:
            subscription = Subscription.objects.get(subscription_code=user.subscription_code)
            if subscription.status != 'active':
                raise serializers.ValidationError(
                    {'subscription_error': 'Your subscription not active'}
                )

        except Subscription.DoesNotExist:
            raise serializers.ValidationError(
                {'subscription_error': 'subscription not found'}
            )

        refresh = RefreshToken.for_user(user)
        data['refresh'] = str(refresh)
        data['access'] = str(refresh.access_token)
        data['user'] = {'id': user.id, 'username': user.username}
        return data


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        refresh_token = attrs['refresh']

        try:
            refresh = RefreshToken(refresh_token)
            user_id = refresh.payload.get('user_id')
        except Exception:
            raise serializers.ValidationError(
                {'error': 'Invalid refresh token'}
            )

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {'error': 'User not found'}
            )

        if not user.is_verified:
            raise serializers.ValidationError(
                {'verification_error': 'User email or phone is not verified'}
            )

        if not user.subscription_code:
            raise serializers.ValidationError(
                {'subscription_error': 'You do not have a subscription code'}
            )

        try:
            subscription = Subscription.objects.get(subscription_code=user.subscription_code)
            if subscription.status != 'active':
                raise serializers.ValidationError(
                    {'subscription_error': 'Your subscription is not active'}
                )

        except Subscription.DoesNotExist:
            raise serializers.ValidationError(
                {'subscription_error': 'Subscription not found'}
            )

        data = super().validate(attrs)
        return data
