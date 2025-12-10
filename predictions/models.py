"""
Prediction Models for ML Results
"""

from django.db import models
from applications.models import LoanApplication
from django.contrib.auth import get_user_model

User = get_user_model()

class PredictionResult(models.Model):
    RISK_LEVEL = (
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
    )
    
    application = models.OneToOneField(LoanApplication, on_delete=models.CASCADE, related_name='prediction')
    predicted_score = models.IntegerField()
    approval_probability = models.DecimalField(max_digits=5, decimal_places=2, help_text="Percentage")
    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL)
    predicted_status = models.CharField(max_length=20, choices=[('approved', 'Approved'), ('rejected', 'Rejected')])
    
    # Feature Importance (store as JSON)
    feature_importance = models.JSONField(default=dict)
    
    # Decision factors
    positive_factors = models.JSONField(default=list)
    negative_factors = models.JSONField(default=list)
    
    # Model Info
    model_version = models.CharField(max_length=50, default='v1.0')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Prediction for {self.application.full_name}: Score {self.predicted_score}"
    
    def get_confidence_color(self):
        if self.approval_probability >= 80:
            return 'success'
        elif self.approval_probability >= 60:
            return 'warning'
        else:
            return 'danger'

class MLModel(models.Model):
    MODEL_TYPE = (
        ('random_forest', 'Random Forest'),
        ('gradient_boosting', 'Gradient Boosting'),
        ('logistic_regression', 'Logistic Regression'),
        ('neural_network', 'Neural Network'),
    )
    
    name = models.CharField(max_length=100)
    version = models.CharField(max_length=20)
    model_type = models.CharField(max_length=30, choices=MODEL_TYPE)
    model_file = models.FileField(upload_to='ml_models/')
    accuracy = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    precision = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    recall = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    f1_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    trained_on = models.DateTimeField(null=True, blank=True)
    features_used = models.JSONField(default=list)
    
    def __str__(self):
        return f"{self.name} v{self.version}"
    
    def save(self, *args, **kwargs):
        if self.is_active:
            # Deactivate all other models
            MLModel.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)