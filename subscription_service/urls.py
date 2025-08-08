from django.urls import path

from .views import (
    create_subscription_api,
    handle_subscription_event_api,
    add_user_to_subscription_api
)


urlpatterns = [
    path('Stripe/CreateSubscription', create_subscription_api, name='create-subscription'),
    path('Stripe/HandleSubscriptionEvent', handle_subscription_event_api, name='handle-subscription-event'),
    
    path('AddUserToSubscription', add_user_to_subscription_api, name='add-user-to-subscription'),
]
