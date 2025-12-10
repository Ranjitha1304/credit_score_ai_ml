"""
Create a proper ML model matching the application's feature structure
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib
import os

# Create realistic training data with 15 features matching your form
np.random.seed(42)
n_samples = 1000

# Generate 15 features that match your CreditScorePredictionForm
data = {
    # Feature 1-5: Basic financials
    'age': np.random.randint(21, 70, n_samples),
    'monthly_income': np.random.randint(15000, 200000, n_samples),
    'savings_balance': np.random.randint(0, 500000, n_samples),
    'current_debts': np.random.randint(0, 300000, n_samples),
    'loan_amount': np.random.randint(10000, 1000000, n_samples),
    
    # Feature 6-9: Loan and credit details
    'loan_term': np.random.randint(6, 360, n_samples),
    'credit_history_length': np.random.randint(0, 240, n_samples),
    'payment_delays': np.random.randint(0, 10, n_samples),
    'credit_card_count': np.random.randint(0, 10, n_samples),
    
    # Feature 10-11: Employment indicators
    'is_employed': np.random.choice([0, 1], n_samples, p=[0.3, 0.7]),
    'debt_to_income_ratio': np.random.uniform(0, 1, n_samples),
    
    # Feature 12-15: Additional features (can be 0 for some users)
    'employment_duration': np.random.randint(0, 240, n_samples),
    'company_type_score': np.random.choice([0, 1, 2, 3, 4], n_samples),
    'has_default_history': np.random.choice([0, 1], n_samples, p=[0.8, 0.2]),
    'loan_purpose_score': np.random.choice([0, 1, 2, 3, 4, 5], n_samples),
}

df = pd.DataFrame(data)

# Calculate target (good credit = 1) based on realistic rules
df['debt_ratio'] = df['current_debts'] / np.maximum(df['monthly_income'], 1)
df['savings_ratio'] = df['savings_balance'] / np.maximum(df['monthly_income'] * 6, 1)

# Create target variable
conditions = (
    (df['monthly_income'] > 50000) &
    (df['debt_ratio'] < 0.4) &
    (df['payment_delays'] < 2) &
    (df['has_default_history'] == 0) &
    (df['credit_history_length'] > 24)
)
df['is_good_credit'] = np.where(conditions, 1, 0)

# Select exactly 15 features for training
features_15 = [
    'age', 'monthly_income', 'savings_balance', 'current_debts', 'loan_amount',
    'loan_term', 'credit_history_length', 'payment_delays', 'credit_card_count',
    'is_employed', 'debt_to_income_ratio', 'employment_duration', 
    'company_type_score', 'has_default_history', 'loan_purpose_score'
]

X = df[features_15]
y = df['is_good_credit']

# Split data
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Add feature names for compatibility
model.feature_names_in_ = features_15

# Create directory if it doesn't exist
os.makedirs('ml_models', exist_ok=True)

# Save model
model_path = 'ml_models/credit_score_model.pkl'
joblib.dump(model, model_path)

print(f"Model saved to: {model_path}")
print(f"Model accuracy: {model.score(X_test, y_test):.2f}")
print(f"Features used ({len(features_15)}): {features_15}")
print(f"Feature importances: {dict(zip(features_15, model.feature_importances_.round(3)))}")