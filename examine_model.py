# examine_model.py
import joblib
import numpy as np

# Load the model
model = joblib.load('ml_models/credit_score_model.pkl')

print("=== MODEL DETAILS ===")
print(f"Model type: {type(model)}")
print(f"Model parameters: {model.get_params()}")

print("\n=== FEATURE IMPORTANCE (ARTIFICIAL - FROM RANDOM DATA) ===")
if hasattr(model, 'feature_importances_'):
    importances = model.feature_importances_
    
    if hasattr(model, 'feature_names_in_'):
        for name, imp in zip(model.feature_names_in_, importances):
            print(f"{name}: {imp:.4f} ({imp*100:.2f}%)")
    else:
        print("Feature names not saved with model")
    
    print(f"\nTotal importance: {sum(importances):.4f}")
    
print("\n=== TRAINING DATA WAS RANDOM ===")
print("This model was trained on RANDOMLY generated data with artificial rules.")
print("The feature importance reflects those artificial rules, not real credit data.")