from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
import datetime

class User(AbstractUser):
    EMPLOYMENT_STATUS = (
        ('employed', 'Employed'),
        ('self_employed', 'Self Employed'),
        ('unemployed', 'Unemployed'),
        ('retired', 'Retired'),
    )
    
    user_type = models.CharField(max_length=20, choices=(
        ('applicant', 'Applicant'),
        ('officer', 'Bank Officer'),
        ('admin', 'Administrator'),
    ), default='applicant')
    
    phone = models.CharField(max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS)
    profile_image = models.ImageField(upload_to='profile_pics', default='default.jpg', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def clean(self):
        """Validate age during registration"""
        if self.date_of_birth:
            today = timezone.now().date()
            age = today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
            
            if age < 21:
                raise ValidationError({'date_of_birth': 'You must be at least 21 years old to register.'})
            if age > 70:
                raise ValidationError({'date_of_birth': 'Maximum age for registration is 70 years.'})
    
    def get_age(self):
        if self.date_of_birth:
            today = timezone.now().date()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None
    
    def __str__(self):
        return f"{self.username} - {self.get_user_type_display()}"
    
    def is_applicant(self):
        return self.user_type == 'applicant'
    
    def is_officer(self):
        return self.user_type == 'officer'
    
    def is_admin_user(self):
        return self.user_type == 'admin'