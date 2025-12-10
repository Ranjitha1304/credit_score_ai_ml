"""
Create a sample ML model for demonstration
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import joblib
import os

# Create sample data
np.random.seed(42)
n_samples = 1000

data = {
    'age': np.random.randint(20, 65, n_samples),
    'monthly_income': np.random.randint(20000, 150000, n_samples),
    'current_debts': np.random.randint(0, 50000, n_samples),
    'employment_duration': np.random.randint(0, 240, n_samples),
    'credit_history_length': np.random.randint(0, 240, n_samples),
    'payment_delays': np.random.randint(0, 10, n_samples),
    'education_level': np.random.choice([0, 1, 2], n_samples),  # 0: high_school, 1: bachelors, 2: masters
    'employment_status': np.random.choice([0, 1], n_samples),  # 0: unemployed, 1: employed
    'has_default': np.random.choice([0, 1], n_samples),
}

# Create target variable (credit score > 650 is good)
df = pd.DataFrame(data)
df['debt_ratio'] = df['current_debts'] / df['monthly_income']
df['credit_score'] = (
    300 + 
    df['age'] * 1.5 + 
    df['monthly_income'] * 0.001 +
    (df['education_level'] * 20) +
    (df['employment_status'] * 30) -
    (df['payment_delays'] * 15) -
    (df['debt_ratio'] * 100) -
    (df['has_default'] * 50)
)
df['credit_score'] = np.clip(df['credit_score'], 300, 850)
df['is_good_credit'] = (df['credit_score'] > 650).astype(int)

# Prepare features and target
features = ['age', 'monthly_income', 'current_debts', 'employment_duration', 
            'credit_history_length', 'payment_delays', 'education_level', 
            'employment_status', 'has_default', 'debt_ratio']
X = df[features]
y = df['is_good_credit']

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Save model
os.makedirs('ml_models', exist_ok=True)
joblib.dump(model, 'ml_models/credit_score_model.pkl')

print(f"Model saved with accuracy: {model.score(X_test, y_test):.2f}")
print(f"Features: {features}")