from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager, Group

# 1. Plan Model for Access Tiers
class Plan(models.Model):
    name = models.CharField(max_length=50, unique=True)
    max_products = models.IntegerField(default=5) # Example API Limit
    can_access_reports = models.BooleanField(default=False)

    def __str__(self):
        return self.name

# 2. Organisation Model
class Organisation(models.Model):
    name = models.CharField(max_length=100)
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True)
    # The default Django Group is used for organisation-based permissions

    def __str__(self):
        return self.name

# 3. Custom User (to use email for login)
class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    username = None # Not used
    email = models.EmailField(unique=True)
    organisation = models.ForeignKey(Organisation, on_delete=models.SET_NULL, null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def __str__(self):
        return self.email

# 4. Product Model
class Product(models.Model):
    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
        return self.name