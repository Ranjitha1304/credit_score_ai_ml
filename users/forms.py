from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import User
import datetime
import re

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        help_text="Enter a valid email address"
    )
    phone = forms.CharField(
        max_length=10, 
        required=True,
        help_text="Enter 10-digit mobile number starting with 7, 8, or 9"
    )
    date_of_birth = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'type': 'date'}),
        help_text="Must be between 21 and 70 years"
    )
    employment_status = forms.ChoiceField(
        choices=User.EMPLOYMENT_STATUS,
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="Select your current employment status"
    )
    
    class Meta:
        model = User
        fields = [
            'username', 
            'email', 
            'phone', 
            'date_of_birth',
            'employment_status',
            'password1', 
            'password2'
        ]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add custom classes to all fields
        for field_name, field in self.fields.items():
            if field_name not in ['user_type']:
                field.widget.attrs['class'] = 'form-control'
        
        # Add placeholders
        self.fields['username'].widget.attrs['placeholder'] = 'Enter username'
        self.fields['email'].widget.attrs['placeholder'] = 'Enter email address'
        self.fields['phone'].widget.attrs['placeholder'] = 'Enter 10-digit mobile number'
        
        # Hide user_type field (default to applicant)
        self.fields['user_type'] = forms.CharField(widget=forms.HiddenInput(), initial='applicant')
        self.fields['user_type'].required = False
    
    def clean_username(self):
        """Username validation: 50 chars or fewer, letters, digits, @, ., +, -, _ only"""
        username = self.cleaned_data['username']
        
        if len(username) > 50:
            raise ValidationError('Username must be 50 characters or fewer.')
        
        # Check allowed characters: letters, digits, @, ., +, -, _
        pattern = r'^[a-zA-Z0-9@\.\+\-_]+$'
        if not re.match(pattern, username):
            raise ValidationError(
                'Username can only contain letters, digits and @ . + - _ characters.'
            )
        
        # Convert to lowercase and check uniqueness
        username = username.lower()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('A user with that username already exists.')
        
        return username
    
    def clean_email(self):
        """Email validation and uniqueness check"""
        email = self.cleaned_data['email'].lower()
        
        # Basic email format validation
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            raise ValidationError('Enter a valid email address.')
        
        # Check uniqueness
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('A user with this email already exists.')
        
        return email
    
    def clean_phone(self):
        """Phone validation: 10 digits, starting with 7, 8, or 9"""
        phone = self.cleaned_data['phone']
        
        # Remove any spaces or dashes
        phone = phone.strip().replace(' ', '').replace('-', '')
        
        # Check if it's all digits
        if not phone.isdigit():
            raise ValidationError('Phone number must contain only digits.')
        
        # Check length
        if len(phone) != 10:
            raise ValidationError('Phone number must be exactly 10 digits.')
        
        # Check if starts with 7, 8, or 9
        if phone[0] not in ['7', '8', '9']:
            raise ValidationError('Phone number must start with 7, 8, or 9.')
        
        return phone
    
    def clean_date_of_birth(self):
        """Date of birth validation: between 21 and 70 years"""
        dob = self.cleaned_data['date_of_birth']
        
        if not dob:
            raise ValidationError('Date of birth is required.')
        
        today = timezone.now().date()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        
        if age < 21:
            raise ValidationError('You must be at least 21 years old to register.')
        if age > 70:
            raise ValidationError('Maximum age for registration is 70 years.')
        
        return dob
    
    def save(self, commit=True):
        """Save the user with lowercase username and email"""
        user = super().save(commit=False)
        user.username = user.username.lower()
        user.email = user.email.lower()
        if commit:
            user.save()
        return user
        
    
class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=15, required=True)
    
    class Meta:
        model = User
        fields = ['email', 'phone']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'