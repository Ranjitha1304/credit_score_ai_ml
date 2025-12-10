"""
Analytics and Dashboard Models
"""

from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class DashboardMetrics(models.Model):
    date = models.DateField(unique=True)
    total_applications = models.IntegerField(default=0)
    approved_applications = models.IntegerField(default=0)
    rejected_applications = models.IntegerField(default=0)
    pending_applications = models.IntegerField(default=0)
    average_credit_score = models.DecimalField(max_digits=5, decimal_places=2)
    total_loan_amount = models.DecimalField(max_digits=15, decimal_places=2)
    approval_rate = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Risk Distribution
    low_risk_count = models.IntegerField(default=0)
    medium_risk_count = models.IntegerField(default=0)
    high_risk_count = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"Metrics for {self.date}"

class ApplicationTrend(models.Model):
    month = models.DateField()
    application_count = models.IntegerField()
    approved_count = models.IntegerField()
    average_score = models.DecimalField(max_digits=5, decimal_places=2)
    
    class Meta:
        ordering = ['month']
    
    def __str__(self):
        return f"Trend for {self.month.strftime('%B %Y')}"