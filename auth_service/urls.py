from django.urls import path, include
from rest_framework_simplejwt.views import (TokenObtainPairView, TokenRefreshView)

from .views import (
    UserRegisterApiView,
    UserDetailAPIView,
    UserChangePasswordApiView,
    UserResetPasswordAPIView,
    GoogleLoginApiView,
    send_otp_api,
    verify_otp_api,
)


urlpatterns = [
    path('Register', UserRegisterApiView.as_view(), name='user-register'),
    path('Login', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('RefreshToken', TokenRefreshView.as_view(), name='token_refresh'),
    path('GoogleLogin', GoogleLoginApiView.as_view(), name='google_login'),

    path('User/GetBySession', UserDetailAPIView.as_view(), name='user-detail'),
    path('User/ChangePassword', UserChangePasswordApiView.as_view(), name='change-password'),
    path('User/ResetPassword', UserResetPasswordAPIView.as_view(), name='reset-password'),

    path('dj-rest-auth/', include('dj_rest_auth.urls')),
    path('dj-rest-auth/registration/', include('dj_rest_auth.registration.urls')),
    path('accounts/', include('allauth.urls')),

    path('Send-Otp', send_otp_api, name='send-otp'),
    path('Verify-Otp', verify_otp_api, name='verify-otp')
]
