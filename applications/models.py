from django.db import models
from django.contrib.auth import get_user_model
import uuid
from django.conf import settings

User = get_user_model()

class LoanApplication(models.Model):
    APPLICATION_STATUS = (
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('processing', 'Processing'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('under_review', 'Under Review'),
    )
    
    LOAN_PURPOSE = (
        ('personal', 'Personal Loan'),
        ('home', 'Home Loan'),
        ('car', 'Car Loan'),
        ('education', 'Education Loan'),
        ('business', 'Business Loan'),
        ('medical', 'Medical Loan'),
        ('other', 'Other'),
    )
    
    EMPLOYMENT_STATUS = (
        ('employed', 'Employed'),
        ('self_employed', 'Self Employed'),
        ('unemployed', 'Unemployed'),
        ('student', 'Student'),
        ('retired', 'Retired'),
    )
    
    EDUCATION_LEVEL = (
        ('high_school', 'High School'),
        ('bachelors', 'Bachelor\'s Degree'),
        ('masters', 'Master\'s Degree'),
        ('phd', 'PhD'),
        ('other', 'Other'),
    )

    # Officer review fields
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reviewed_applications'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    officer_notes = models.TextField(blank=True)
    
    # Additional fields
    processing_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    insurance_required = models.BooleanField(default=False)
    collateral_details = models.TextField(blank=True)


    
    # Application Metadata
    application_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=20, choices=APPLICATION_STATUS, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    
    # Personal Information
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    date_of_birth = models.DateField()
    address = models.TextField()
    marital_status = models.CharField(max_length=20, choices=[('single', 'Single'), ('married', 'Married'), ('divorced', 'Divorced'), ('widowed', 'Widowed')])
    
    # Employment Details
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS)
    employment_duration = models.IntegerField(help_text="Duration in months")
    company_name = models.CharField(max_length=100, blank=True)
    job_title = models.CharField(max_length=100, blank=True)
    
    # Financial Information
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_expenses = models.DecimalField(max_digits=12, decimal_places=2)
    savings_balance = models.DecimalField(max_digits=12, decimal_places=2)
    current_debts = models.DecimalField(max_digits=12, decimal_places=2)
    credit_card_count = models.IntegerField(default=0)
    
    # Credit History
    has_credit_history = models.BooleanField(default=False)
    credit_history_length = models.IntegerField(default=0, help_text="In months")
    payment_delays = models.IntegerField(default=0, help_text="Number of payment delays in last 2 years")
    default_history = models.BooleanField(default=False)
    
    # Loan Details
    loan_purpose = models.CharField(max_length=20, choices=LOAN_PURPOSE)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    loan_term = models.IntegerField(help_text="Loan term in months")
    education_level = models.CharField(max_length=20, choices=EDUCATION_LEVEL)
    
    # Calculated Fields
    debt_to_income_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    def save(self, *args, **kwargs):
        # Calculate debt to income ratio
        if self.monthly_income > 0:
            self.debt_to_income_ratio = (self.current_debts / self.monthly_income) * 100
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.full_name} - {self.loan_amount} - {self.get_status_display()}"
    
    class Meta:
        ordering = ['-created_at']


class ApplicationNote(models.Model):
    NOTE_TYPES = (
        ('review_note', 'Review Note'),
        ('approval_note', 'Approval Note'),
        ('rejection_note', 'Rejection Note'),
        ('document_request', 'Document Request'),
        ('follow_up', 'Follow Up'),
    )
    
    application = models.ForeignKey(LoanApplication, on_delete=models.CASCADE, related_name='notes')
    officer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='application_notes')
    note = models.TextField()
    note_type = models.CharField(max_length=20, choices=NOTE_TYPES, default='review_note')
    created_at = models.DateTimeField(auto_now_add=True)
    is_internal = models.BooleanField(default=False, help_text="Internal notes not visible to applicant")
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Note by {self.officer} on {self.application}"

class LoanDisbursement(models.Model):
    DISBURSEMENT_STATUS = (
        ('pending', 'Pending'),
        ('scheduled', 'Scheduled'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    application = models.OneToOneField(LoanApplication, on_delete=models.CASCADE, related_name='disbursement')
    disbursement_date = models.DateField()
    disbursed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    tenure_months = models.IntegerField()
    emi_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=DISBURSEMENT_STATUS, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True)
    disbursed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='disbursements')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        # Calculate EMI if not set
        if not self.emi_amount and self.interest_rate and self.tenure_months and self.disbursed_amount:
            # Simple EMI calculation
            monthly_rate = self.interest_rate / 12 / 100
            emi = (self.disbursed_amount * monthly_rate * (1 + monthly_rate) ** self.tenure_months) / \
                  ((1 + monthly_rate) ** self.tenure_months - 1)
            self.emi_amount = round(emi, 2)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Disbursement for {self.application} - {self.status}"

class ApplicationDocument(models.Model):
    """Model for storing uploaded documents for loan applications"""
    DOCUMENT_TYPES = (
        ('id_proof', 'ID Proof (Aadhaar/PAN/Passport)'),
        ('address_proof', 'Address Proof'),
        ('income_proof', 'Income Proof (Salary Slip/Bank Statement)'),
        ('employment_proof', 'Employment Proof'),
        ('property_documents', 'Property Documents'),
        ('other', 'Other Documents'),
    )
    
    application = models.ForeignKey(LoanApplication, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    document_name = models.CharField(max_length=255)
    document_file = models.FileField(upload_to='loan_documents/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.document_name} - {self.application.full_name}"
    
    class Meta:
        ordering = ['-uploaded_at']