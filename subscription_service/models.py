from django.db import models
from django.core.exceptions import ValidationError

from auth_service.models import User


class CommonModels(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Subscription(CommonModels):

    plans = (
        ('price_1Pr3pMP3RlQw06N71fC9IlhG', '1 Month'),
        ('price_1Pr3rYP3RlQw06N7FRDEIOxl', '6 Months'),
        ('price_1Pr3syP3RlQw06N7qRLxPbfB', '12 Months')
    )

    statuses = (
        ('incomplete', 'incomplete'),
        ('incomplete_expired', 'incomplete_expired'),
        ('active', 'active'),
        ('canceled', 'canceled'),
        ('paused', 'paused'),
    )

    subscription_id = models.CharField(primary_key=True, max_length=255, unique=True)
    customer_id = models.CharField(max_length=255)
    plan_id = models.CharField(max_length=255, choices=plans)
    status = models.CharField(max_length=20, choices=statuses, default='incomplete')

    subscription_code = models.CharField(max_length=255, null=True)
    subscription_users = models.ManyToManyField(User, related_name='subscriptions')

    def add_user(self, user):
        """Custom method to enforce the two-user limit."""
        if self.subscription_users.count() >= 2:
            raise ValidationError('Subscription has reached its limit of 2 users.')
        self.subscription_users.add(user)

    def remove_user(self, user):
        """Custom method to remove a user."""
        self.subscription_users.remove(user)

    # def clean(self):
    #     """Ensure the subscription does not have more than 2 users."""
    #     if self.subscription_users.count() > 2:
    #         raise ValidationError('Subscription cannot have more than 2 users.')

    def __str__(self):
        return f'{self.subscription_id} - {self.status}'
