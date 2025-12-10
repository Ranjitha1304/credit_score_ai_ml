from django import forms
from django.utils import timezone
from .models import LoanApplication, ApplicationDocument
import re

class LoanApplicationForm(forms.ModelForm):
    EDUCATION_LEVEL = (
        ('high_school', 'High School'),
        ('bachelors', 'Bachelor\'s Degree'),
        ('masters', 'Master\'s Degree'),
        ('phd', 'PhD'),
        ('other', 'Other'),
    )
    
    education_level = forms.ChoiceField(choices=EDUCATION_LEVEL)
    other_education = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Specify education (max 10 chars)',
            'pattern': '^[A-Za-z,.\- ]+$',
            'title': 'Only letters, comma, dot, hyphen and space allowed'
        })
    )
    
    # Add dynamic employment fields
    business_type = forms.CharField(
        label="Type of Business",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., Retail, Manufacturing, Services'
        })
    )
    
    business_duration = forms.IntegerField(
        label="Business Duration (years)",
        required=False,
        min_value=0,
        max_value=50,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Years in business'
        })
    )
    
    unemployment_duration = forms.IntegerField(
        label="Unemployment Duration (months)",
        required=False,
        min_value=0,
        max_value=120,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Months unemployed'
        })
    )
    
    income_source = forms.ChoiceField(
        label="Primary Income Source",
        required=False,
        choices=[
            ('', 'Select Income Source'),
            ('investments', 'Investments'),
            ('rental', 'Rental Income'),
            ('family', 'Family Support'),
            ('savings', 'Savings'),
            ('other', 'Other')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    pension_amount = forms.DecimalField(
        label="Monthly Pension (₹)",
        required=False,
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Monthly pension amount',
            'step': '0.01'
        })
    )
    
    retirement_funds = forms.DecimalField(
        label="Retirement Funds (₹)",
        required=False,
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Total retirement savings',
            'step': '0.01'
        })
    )
    
    previous_occupation = forms.CharField(
        label="Previous Occupation",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., Teacher, Engineer, Manager'
        })
    )
    
    years_of_service = forms.IntegerField(
        label="Years of Service",
        required=False,
        min_value=0,
        max_value=60,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Total years worked'
        })
    )
    
    class Meta:
        model = LoanApplication
        exclude = [
            'applicant', 
            'status', 
            'created_at', 
            'updated_at', 
            'submitted_at', 
            'debt_to_income_ratio',
            'has_credit_history',
            'processing_fee',
            'reviewed_by', 
            'reviewed_at', 
            'officer_notes'
        ]
        
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'loan_amount': forms.NumberInput(attrs={'placeholder': '0.00'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'employment_status': forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control bg-light'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Pre-fill user data from profile
        if self.user:
            # Personal Information - Pre-fill from user profile
            self.fields['full_name'].initial = self.user.get_full_name() or self.user.username
            self.fields['email'].initial = self.user.email
            self.fields['phone'].initial = self.user.phone or ''
            self.fields['date_of_birth'].initial = self.user.date_of_birth
            self.fields['employment_status'].initial = self.user.employment_status
            
            # Set employment status field as read-only display field
            self.fields['employment_status'].widget.attrs['readonly'] = True
            self.fields['employment_status'].widget.attrs['class'] = 'form-control bg-light'
            # Change widget to TextInput to show value, not dropdown
            self.fields['employment_status'].widget = forms.TextInput(attrs={
                'readonly': 'readonly',
                'class': 'form-control bg-light'
            })
        
        # Set all personal info fields as read-only
        readonly_fields = ['full_name', 'email', 'phone', 'date_of_birth']
        for field_name in readonly_fields:
            if field_name in self.fields:
                self.fields[field_name].widget.attrs['readonly'] = True
                self.fields[field_name].widget.attrs['class'] = 'form-control bg-light'
        
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if not field.widget.attrs.get('class'):
                field.widget.attrs['class'] = 'form-control'
        
        # Show/hide and set required fields based on employment status
        if self.user:
            emp_status = self.user.employment_status
            
            if emp_status == 'employed':
                self.fields['company_name'].required = True
                self.fields['job_title'].required = True
                self.fields['employment_duration'].required = True
                # Hide other employment type fields
                for field in ['business_type', 'business_duration', 'unemployment_duration',
                            'income_source', 'pension_amount', 'retirement_funds',
                            'previous_occupation', 'years_of_service']:
                    self.fields[field].widget = forms.HiddenInput()
            
            elif emp_status == 'self_employed':
                self.fields['business_type'].required = True
                self.fields['business_duration'].required = True
                # For self-employed, company_name becomes business name (optional)
                self.fields['company_name'].required = False
                self.fields['company_name'].label = "Business Name (Optional)"
                self.fields['job_title'].required = False
                self.fields['job_title'].label = "Business Role (Optional)"
                
                # employment_duration will be calculated from business_duration in save()
                self.fields['employment_duration'].widget = forms.HiddenInput()
                self.fields['employment_duration'].required = False
                
                # Hide other employment type fields
                for field in ['unemployment_duration', 'income_source',
                            'pension_amount', 'retirement_funds', 'previous_occupation', 'years_of_service']:
                    self.fields[field].widget = forms.HiddenInput()
            
            elif emp_status == 'unemployed':
                self.fields['unemployment_duration'].required = True
                self.fields['income_source'].required = True
                # employment_duration will be set to 0 in save()
                self.fields['employment_duration'].widget = forms.HiddenInput()
                self.fields['employment_duration'].required = False
                # Hide employment fields
                for field in ['company_name', 'job_title', 'business_type',
                            'business_duration', 'pension_amount', 'retirement_funds',
                            'previous_occupation', 'years_of_service']:
                    self.fields[field].widget = forms.HiddenInput()
            
            elif emp_status == 'retired':
                self.fields['pension_amount'].required = True
                self.fields['retirement_funds'].required = True
                self.fields['previous_occupation'].required = True
                self.fields['years_of_service'].required = True
                # employment_duration will be calculated from years_of_service in save()
                self.fields['employment_duration'].widget = forms.HiddenInput()
                self.fields['employment_duration'].required = False
                # Hide other employment type fields
                for field in ['company_name', 'job_title', 'business_type',
                            'business_duration', 'unemployment_duration', 'income_source']:
                    self.fields[field].widget = forms.HiddenInput()
    
    def save(self, commit=True):
        """Override save method to handle employment_duration for different employment types"""
        instance = super().save(commit=False)
        
        # Handle employment_duration based on employment status
        if self.user:
            emp_status = self.user.employment_status
            
            if emp_status == 'employed':
                # For employed, use the value from form
                instance.employment_duration = self.cleaned_data.get('employment_duration', 0)
                
            elif emp_status == 'self_employed':
                # For self-employed, convert business_duration (years) to months
                business_duration = self.cleaned_data.get('business_duration', 0)
                instance.employment_duration = business_duration * 12  # Convert years to months
                
            elif emp_status == 'unemployed':
                # For unemployed, set employment_duration to 0
                instance.employment_duration = 0
                
            elif emp_status == 'retired':
                # For retired, convert years_of_service to months
                years_of_service = self.cleaned_data.get('years_of_service', 0)
                instance.employment_duration = years_of_service * 12  # Convert years to months
        
        if commit:
            instance.save()
        
        return instance
    
    def clean_other_education(self):
        other_edu = self.cleaned_data.get('other_education', '')
        if self.cleaned_data.get('education_level') == 'other' and not other_edu:
            raise forms.ValidationError("Please specify your education level.")
        
        if other_edu and len(other_edu) > 10:
            raise forms.ValidationError("Maximum 10 characters allowed.")
        
        if other_edu and not re.match(r'^[A-Za-z,.\- ]+$', other_edu):
            raise forms.ValidationError("Only letters, comma, dot, hyphen and space allowed.")
        
        return other_edu
    
    def clean(self):
        cleaned_data = super().clean()
        
        if self.user:
            # Validate employment-specific fields
            emp_status = self.user.employment_status
            
            if emp_status == 'employed':
                if not cleaned_data.get('company_name'):
                    self.add_error('company_name', 'Company name is required for employed individuals.')
                if not cleaned_data.get('job_title'):
                    self.add_error('job_title', 'Job title is required for employed individuals.')
                if not cleaned_data.get('employment_duration'):
                    self.add_error('employment_duration', 'Employment duration is required.')
            
            elif emp_status == 'self_employed':
                if not cleaned_data.get('business_type'):
                    self.add_error('business_type', 'Business type is required for self-employed individuals.')
                if not cleaned_data.get('business_duration'):
                    self.add_error('business_duration', 'Business duration is required.')
                # Company name and job title are optional for self-employed
            
            elif emp_status == 'unemployed':
                if not cleaned_data.get('unemployment_duration'):
                    self.add_error('unemployment_duration', 'Unemployment duration is required.')
                if not cleaned_data.get('income_source'):
                    self.add_error('income_source', 'Income source is required for unemployed individuals.')
            
            elif emp_status == 'retired':
                if not cleaned_data.get('pension_amount'):
                    self.add_error('pension_amount', 'Pension amount is required for retired individuals.')
                if not cleaned_data.get('retirement_funds'):
                    self.add_error('retirement_funds', 'Retirement funds information is required.')
                if not cleaned_data.get('previous_occupation'):
                    self.add_error('previous_occupation', 'Previous occupation is required.')
                if not cleaned_data.get('years_of_service'):
                    self.add_error('years_of_service', 'Years of service is required.')
        
        return cleaned_data


class DocumentUploadForm(forms.ModelForm):
    """Form for uploading documents"""
    class Meta:
        model = ApplicationDocument
        fields = ['document_type', 'document_name', 'document_file']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-control'}),
            'document_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter document name'}),
            'document_file': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def clean_document_file(self):
        document_file = self.cleaned_data.get('document_file')
        if document_file:
            # Check file extension
            valid_extensions = ['.pdf', '.png', '.jpg', '.jpeg']
            import os
            ext = os.path.splitext(document_file.name)[1].lower()
            if ext not in valid_extensions:
                raise forms.ValidationError('Only PDF, PNG, JPG files are allowed.')
            
            # Check file size (max 5MB)
            max_size = 5 * 1024 * 1024  # 5MB
            if document_file.size > max_size:
                raise forms.ValidationError('File size must be less than 5MB.')
        
        return document_file