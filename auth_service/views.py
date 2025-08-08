from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from rest_framework import generics, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.models import SocialAccount
from dj_rest_auth.views import PasswordChangeView
from dj_rest_auth.registration.views import SocialLoginView

from twilio.rest import Client
from june_app.settings import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_SERVICE_SID
)

from .models import User, OTP
from .serializers import (
    UserRegisterSerializer,
    UserDetailSerializer,
    UserChangePasswordSerializer,
    UserResetPasswordSerializer
)


class UserRegisterApiView(generics.CreateAPIView):
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]


class UserDetailAPIView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = UserDetailSerializer

    def get_object(self):
        # Assuming you are using a token that maps directly to the user
        return self.request.user


class UserChangePasswordApiView(PasswordChangeView):
    serializer_class = UserChangePasswordSerializer

    def get_serializer(self, *args, **kwargs):
        kwargs['context'] = self.get_serializer_context()
        return self.serializer_class(*args, **kwargs)

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response({'detail': 'Password changed successfully'})


class UserResetPasswordAPIView(generics.GenericAPIView):
    serializer_class = UserResetPasswordSerializer
    permission_classes = [AllowAny]

    def patch(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data.get('email')
        phone = serializer.validated_data.get('phone')

        user = User.objects.filter(email=email).first() \
            if email \
            else User.objects.filter(phone=phone).first()

        if user:
            serializer.update(user, serializer.validated_data)
            return Response(
                data={'detail': 'Password has been reset successfully'},
                status=status.HTTP_200_OK
            )

        else:
            return Response(
                data={'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class GoogleLoginApiView(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter

    def get_response(self):
        response = super().get_response()
        user = self.request.user

        try:
            social_account = SocialAccount.objects.get(user=user, provider='google')
            google_data = social_account.extra_data

            user.is_verified = google_data.get('verified_email')
            user.save()

            if not user.is_verified:
                raise PermissionDenied('User email or phone is not verified')

        except SocialAccount.DoesNotExist:
            raise PermissionDenied('No associated social account found')

        refresh = RefreshToken.for_user(user)
        response.data['refresh'] = str(refresh)
        response.data['access'] = str(refresh.access_token)

        response.data['user'] = {
            'id': user.id,
            'username': user.username,
        }

        return response


@api_view(['POST'])
@permission_classes([AllowAny])
def send_otp_api(request):

    account_sid = TWILIO_ACCOUNT_SID
    auth_token = TWILIO_AUTH_TOKEN
    client = Client(account_sid, auth_token)

    payload = request.data
    to = payload.get('to')
    channel = payload.get('channel')

    try:
        User.objects.get(Q(email=to) | Q(phone=to))

        verification = (
            client.verify.v2.services(TWILIO_SERVICE_SID)
            .verifications.create(to=to, channel=channel)
        )

        verification_data = {
            'sid': verification.sid,
            'to': verification.to,
            'channel': verification.channel,
            'status': verification.status
        }

        return Response(verification_data, status=status.HTTP_200_OK)

    except User.DoesNotExist:
        return Response(
            data={'error': 'User not registered'},
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        return Response(
            data={'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_otp_api(request):

    account_sid = TWILIO_ACCOUNT_SID
    auth_token = TWILIO_AUTH_TOKEN
    client = Client(account_sid, auth_token)

    payload = request.data
    to = payload.get('to')
    code = payload.get('code')

    try:
        user = User.objects.get(Q(email=to) | Q(phone=to))

        verification_check = (
            client.verify.v2.services(TWILIO_SERVICE_SID)
            .verification_checks.create(to=to, code=code)
        )

        if verification_check.status == 'approved':
            OTP.objects.create(
                email_or_phone=to,
                code=code,
                expired_at=timezone.now() + timedelta(minutes=5)
            )

            user.is_verified = True
            user.save()

        else:
            return Response(
                data={'error': 'OTP not approved'},
                status=status.HTTP_400_BAD_REQUEST
            )

        verification_check_data = {
            'sid': verification_check.sid,
            'to': verification_check.to,
            'channel': verification_check.channel,
            'status': verification_check.status
        }

        return Response(verification_check_data, status=status.HTTP_200_OK)

    except User.DoesNotExist:
        return Response(
            data={'error': 'User not registered'},
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        return Response(
            data={'error': str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )
