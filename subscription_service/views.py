from django.db.models import Q
from django.core.exceptions import ValidationError
from django.views.decorators.csrf import csrf_exempt
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
import stripe

from june_app.settings import STRIPE_API_KEY, STRIPE_ENDPOINT_SECRET
from auth_service.models import User

from .models import Subscription
from .utils import generate_subscription_code


@api_view(['POST'])
@permission_classes([AllowAny])
def create_subscription_api(request):
    stripe.api_key = STRIPE_API_KEY

    try:
        payload = request.data
        plan_id = payload.get('plan_id')
        email_or_phone = payload.get('email_or_phone')

        if not email_or_phone:
            return Response(
                data={'error': f'Either email or phone must be provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(Q(email=email_or_phone) | Q(phone=email_or_phone))

            if not user.is_verified:
                return Response(
                    data={'error': f'{email_or_phone} not verified'},
                    status=status.HTTP_403_FORBIDDEN
                )

            if not user.customer_id:
                stripe_customer = stripe.Customer.create(
                    name=user.username,
                    # email=user.email if user.email else str(user.phone[1:] + '@phone.com'),
                )
                user.customer_id = stripe_customer.id
                user.save()

        except User.DoesNotExist:
            return Response(
                data={'error': f'{email_or_phone} not registered'},
                status=status.HTTP_404_NOT_FOUND
            )

        #  Create the subscription. Note we're expanding the Subscription's
        #  latest invoice and that invoice's payment_intent
        #  So we can pass it to the front end to confirm the payment
        stripe_subscription = stripe.Subscription.create(
            customer=user.customer_id,
            items=[{'plan': plan_id}],
            payment_behavior='default_incomplete',
            payment_settings={'save_default_payment_method': 'on_subscription'},
            expand=['latest_invoice.payment_intent']
        )

        data = {
            "subscriptionId": stripe_subscription.id,
            "clientSecret": stripe_subscription.latest_invoice.payment_intent.client_secret
        }

        return Response(data=data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            data={"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def handle_subscription_event_api(request):

    payload = request.body
    sig_header = request.headers.get('stripe-signature')
    endpoint_secret = STRIPE_ENDPOINT_SECRET

    def create_subscription(subscription_id, customer_id, plan_id):
        try:
            ___subscription = Subscription.objects.create(
                subscription_id=subscription_id,
                customer_id=customer_id,
                plan_id=plan_id,
                subscription_code=generate_subscription_code()
            )

            data = {
                'subscription_id': ___subscription.subscription_id,
                'customer_id': ___subscription.customer_id,
                'plan_id': ___subscription.plan_id,
                'status': ___subscription.status
            }
            
            return Response(data=data, status=status.HTTP_201_CREATED)

        except ValidationError as v:
            return Response(
                data={'error': v.message_dict},
                status=status.HTTP_400_BAD_REQUEST
            )

    def add_customer_to_subscription(customer_id, subscription_id):
        try:
            user = User.objects.get(customer_id=customer_id)
            __subscription = Subscription.objects.get(subscription_id=subscription_id)

            __subscription.subscription_users.add(user)
            __subscription.status = 'active'
            __subscription.save()

            user.subscription_code = __subscription.subscription_code
            user.save()

            data = {
                'subscription_id': __subscription.subscription_id,
                'customer_id': __subscription.customer_id,
                'plan_id': __subscription.plan_id,
                'status': __subscription.status
            }

            return Response(data=data, status=status.HTTP_200_OK)

        except User.DoesNotExist:
            return Response(
                data={'error': f'{customer_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        except Subscription.DoesNotExist:
            return Response(
                data={'error': f'{subscription_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    def change_subscription_status(subscription_id, new_status):
        try:
            _subscription = Subscription.objects.get(subscription_id=subscription_id)
            _subscription.status = new_status
            _subscription.save()

            data = {
                'subscription_id': _subscription.subscription_id,
                'customer_id': _subscription.customer_id,
                'plan_id': _subscription.plan_id,
                'status': _subscription.status
            }

            return Response(data=data, status=status.HTTP_200_OK)

        except Subscription.DoesNotExist:
            return Response(
                data={'error': f'Subscription with customer ID: {customer_id} not found'},
                status=status.HTTP_400_BAD_REQUEST
            )

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )

        event_type = event.get('type')
        subscription = event['data']['object']

        if event_type == 'customer.subscription.created':
            return create_subscription(
                subscription_id=subscription['id'],
                customer_id=subscription['customer'],
                plan_id=subscription['items']['data'][0]['plan']['id']
            )

        elif event_type == 'customer.subscription.updated':
            if subscription.status == 'active':
                return add_customer_to_subscription(
                    customer_id=subscription['customer'],
                    subscription_id=subscription['id']
                )

            return change_subscription_status(
                subscription_id=subscription['id'],
                new_status=subscription['status']
            )

        elif event_type == 'customer.subscription.deleted':
            return change_subscription_status(
                subscription_id=subscription['id'],
                new_status=subscription['status']
            )

        else:
            return Response(
                data={'error': f'Unhandled event type {event['type']}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    except stripe.error.SignatureVerificationError as e:
        return Response(
            data={'error': f'Invalid signature: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        return Response(
            data={'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def add_user_to_subscription_api(request):
    try:
        payload = request.data
        email_or_phone = payload.get('email_or_phone')
        subscription_code = payload.get('subscription_code')

        if not email_or_phone:
            return Response(
                data={'error': f'Either email or phone must be provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not subscription_code:
            return Response(
                data={'error': f'Subscription code must be provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(Q(email=email_or_phone) | Q(phone=email_or_phone))

            if not user.is_verified:
                return Response(
                    data={'error': f'{email_or_phone} not verified'},
                    status=status.HTTP_403_FORBIDDEN
                )

            try:
                subscription = Subscription.objects.get(subscription_code=subscription_code)

                if not subscription.status == 'active':
                    return Response(
                        data={'error': f'Active your subscription first'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                subscription.subscription_users.add(user)
                user.subscription_code = subscription_code
                user.save()

                return Response(
                    data={'success': 'User added to the subscription successfully'},
                    status=status.HTTP_200_OK
                )

            except Subscription.DoesNotExist:
                return Response(
                    data={'error': f'Subscription code not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

        except User.DoesNotExist:
            return Response(
                data={'error': f'{email_or_phone} not registered'},
                status=status.HTTP_404_NOT_FOUND
            )

    except Exception as e:
        return Response(
            data={"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
