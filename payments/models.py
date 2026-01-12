"""
Payment and Subscription models for Stripe integration.
"""
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class SubscriptionPlan(models.Model):
    """Subscription plan model."""
    name = models.CharField(max_length=100)
    stripe_price_id = models.CharField(max_length=200, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='usd')
    interval = models.CharField(max_length=20, choices=[
        ('month', 'Monthly'),
        ('year', 'Yearly'),
    ], default='month')
    
    # Features
    max_images_per_month = models.IntegerField(default=0)  # 0 = unlimited
    max_image_size_mb = models.IntegerField(default=10)
    watermark = models.BooleanField(default=True)
    priority_processing = models.BooleanField(default=False)
    api_access = models.BooleanField(default=False)
    
    # Display
    is_active = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    features = models.JSONField(default=list, help_text="List of feature strings")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['price']
    
    def __str__(self):
        return f"{self.name} - ${self.price}/{self.interval}"


class Subscription(models.Model):
    """User subscription model."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True)
    stripe_subscription_id = models.CharField(max_length=200, unique=True, null=True, blank=True)
    stripe_customer_id = models.CharField(max_length=200, null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=[
        ('active', 'Active'),
        ('canceled', 'Canceled'),
        ('past_due', 'Past Due'),
        ('trialing', 'Trialing'),
        ('incomplete', 'Incomplete'),
    ], default='incomplete')
    
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    
    # Usage tracking
    images_processed_this_month = models.IntegerField(default=0)
    last_reset_date = models.DateTimeField(auto_now_add=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.email} - {self.plan.name if self.plan else 'Free'}"
    
    def is_active(self):
        """Check if subscription is currently active."""
        if self.status not in ['active', 'trialing']:
            return False
        if self.current_period_end and self.current_period_end < timezone.now():
            return False
        return True
    
    def can_process_image(self):
        """Check if user can process an image based on their plan."""
        if not self.is_active():
            return False
        
        if not self.plan:
            # Free tier - limit to 5 images/month
            return self.images_processed_this_month < 5
        
        # Paid plans
        if self.plan.max_images_per_month == 0:
            return True  # Unlimited
        
        return self.images_processed_this_month < self.plan.max_images_per_month
    
    def reset_monthly_usage(self):
        """Reset monthly usage counter."""
        now = timezone.now()
        if self.last_reset_date.month != now.month or self.last_reset_date.year != now.year:
            self.images_processed_this_month = 0
            self.last_reset_date = now
            self.save()
    
    def increment_usage(self):
        """Increment image processing counter."""
        self.reset_monthly_usage()
        self.images_processed_this_month += 1
        self.save()


class Payment(models.Model):
    """Payment transaction model."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True, related_name='payments')
    stripe_payment_intent_id = models.CharField(max_length=200, unique=True, null=True, blank=True)
    stripe_charge_id = models.CharField(max_length=200, null=True, blank=True)
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='usd')
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ], default='pending')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - ${self.amount} - {self.status}"
