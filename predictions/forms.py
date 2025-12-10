from django import forms
from django.utils import timezone
import datetime

class CreditScorePredictionForm(forms.Form):
    """Professional Credit Score Prediction Form"""
    
    LOAN_PURPOSE = (
        ('personal', 'Personal Loan'),
        ('home', 'Home Loan'),
        ('car', 'Car Loan'),
        ('business', 'Business Loan'),
        ('medical', 'Medical Loan'),
        ('other', 'Other'),
    )
    
    # Basic fields (always present)
    monthly_income = forms.DecimalField(
        label="Monthly Income (₹)",
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter monthly income',
            'step': '0.01'
        }),
        help_text="Your total monthly income from all sources"
    )
    
    savings_balance = forms.DecimalField(
        label="Current Savings Balance (₹)",
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter current savings',
            'step': '0.01'
        }),
        help_text="Total amount in savings/current accounts"
    )
    
    current_debts = forms.DecimalField(
        label="Current Outstanding Debts (₹)",
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter current debts',
            'step': '0.01'
        }),
        help_text="Total of all current loans and credit card debts"
    )
    
    credit_history_length = forms.IntegerField(
        label="Credit History Length (months)",
        min_value=0,
        max_value=600,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Months of credit history'
        }),
        help_text="How long have you had credit accounts?"
    )
    
    payment_delays = forms.IntegerField(
        label="Payment Delays (last 2 years)",
        min_value=0,
        max_value=24,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Number of delayed payments'
        }),
        help_text="Number of late payments in last 24 months"
    )
    
    credit_card_count = forms.IntegerField(
        label="Number of Credit Cards",
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Number of credit cards'
        }),
        help_text="Total active credit cards"
    )
    
    has_default_history = forms.BooleanField(
        label="Any Default History?",
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        help_text="Check if you have any loan defaults in past"
    )
    
    loan_purpose = forms.ChoiceField(
        label="Loan Purpose",
        choices=LOAN_PURPOSE,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    loan_amount = forms.DecimalField(
        label="Desired Loan Amount (₹)",
        max_digits=12,
        decimal_places=2,
        min_value=1000,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter loan amount',
            'step': '0.01'
        })
    )
    
    loan_term = forms.IntegerField(
        label="Loan Term (months)",
        min_value=6,
        max_value=360,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Loan duration in months'
        }),
        help_text="Between 6 months to 30 years"
    )
    
    # Age field (will be auto-calculated)
    age = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput()
    )
    
    # Employment fields (conditionally required)
    employment_status = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )
    
    company_type = forms.ChoiceField(
        label="Company Type",
        required=False,
        choices=[
            ('private', 'Private Sector'),
            ('government', 'Government/PSU'),
            ('mnc', 'Multinational Company'),
            ('startup', 'Startup'),
            ('other', 'Other')
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    employment_duration = forms.IntegerField(
        label="Employment Duration (months)",
        required=False,
        min_value=0,
        max_value=600,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Months in current job'
        }),
        help_text="How long at current employment?"
    )
    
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
            ('investments', 'Investments'),
            ('rental', 'Rental Income'),
            ('family', 'Family Support'),
            ('savings', 'Savings'),
            ('other', 'Other')
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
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
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Calculate age from date of birth
            if self.user.date_of_birth:
                today = timezone.now().date()
                age = today.year - self.user.date_of_birth.year - (
                    (today.month, today.day) < (self.user.date_of_birth.month, self.user.date_of_birth.day)
                )
                self.fields['age'].initial = age
            
            # Set employment status
            self.fields['employment_status'].initial = self.user.employment_status
            
            # Hide/show fields based on employment status
            if self.user.employment_status == 'employed':
                # FIX: Set required=True for employed users
                self.fields['company_type'].required = True
                self.fields['employment_duration'].required = True
                # Hide other employment type fields
                for field in ['business_type', 'business_duration', 'unemployment_duration',
                            'income_source', 'pension_amount', 'retirement_funds']:
                    self.fields[field].widget = forms.HiddenInput()
                    
            elif self.user.employment_status == 'self_employed':
                self.fields['business_type'].required = True
                self.fields['business_duration'].required = True
                # Hide other employment type fields
                for field in ['company_type', 'employment_duration', 'unemployment_duration',
                            'income_source', 'pension_amount', 'retirement_funds']:
                    self.fields[field].widget = forms.HiddenInput()
            
            elif self.user.employment_status == 'unemployed':
                self.fields['unemployment_duration'].required = True
                self.fields['income_source'].required = True
                # Hide other employment type fields
                for field in ['company_type', 'employment_duration', 'business_type',
                            'business_duration', 'pension_amount', 'retirement_funds']:
                    self.fields[field].widget = forms.HiddenInput()
            
            elif self.user.employment_status == 'retired':
                self.fields['pension_amount'].required = True
                self.fields['retirement_funds'].required = True
                # Hide other employment type fields
                for field in ['company_type', 'employment_duration', 'business_type',
                            'business_duration', 'unemployment_duration', 'income_source']:
                    self.fields[field].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()
        
        # Ensure age is calculated
        if self.user and self.user.date_of_birth:
            today = timezone.now().date()
            age = today.year - self.user.date_of_birth.year - (
                (today.month, today.day) < (self.user.date_of_birth.month, self.user.date_of_birth.day)
            )
            cleaned_data['age'] = age
        
        # Ensure employment status is set
        if self.user:
            cleaned_data['employment_status'] = self.user.employment_status
            
            # Employment-specific validation
            if self.user.employment_status == 'employed':
                if not cleaned_data.get('company_type'):
                    self.add_error('company_type', 'Company type is required for employed individuals.')
                if not cleaned_data.get('employment_duration'):
                    self.add_error('employment_duration', 'Employment duration is required.')
            elif self.user.employment_status == 'self_employed':
                if not cleaned_data.get('business_type'):
                    self.add_error('business_type', 'Business type is required for self-employed individuals.')
                if not cleaned_data.get('business_duration'):
                    self.add_error('business_duration', 'Business duration is required.')
            elif self.user.employment_status == 'unemployed':
                if not cleaned_data.get('unemployment_duration'):
                    self.add_error('unemployment_duration', 'Unemployment duration is required.')
                if not cleaned_data.get('income_source'):
                    self.add_error('income_source', 'Income source is required for unemployed individuals.')
            elif self.user.employment_status == 'retired':
                if not cleaned_data.get('pension_amount'):
                    self.add_error('pension_amount', 'Pension amount is required for retired individuals.')
                if not cleaned_data.get('retirement_funds'):
                    self.add_error('retirement_funds', 'Retirement funds information is required.')
        
        return cleaned_data
    
