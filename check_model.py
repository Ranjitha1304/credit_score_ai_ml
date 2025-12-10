import joblib
import os

model_path = 'ml_models/credit_score_model.pkl'
if os.path.exists(model_path):
    model = joblib.load(model_path)
    print(f"Model loaded from: {model_path}")
    print(f"Model type: {type(model).__name__}")
    
    if hasattr(model, 'n_features_in_'):
        print(f"Model expects features: {model.n_features_in_}")
    
    if hasattr(model, 'feature_names_in_'):
        print(f"Feature names in model: {model.feature_names_in_}")
        print(f"Number of features: {len(model.feature_names_in_)}")
    else:
        print("Model has no feature_names_in_ attribute")
        
    if hasattr(model, 'n_estimators'):
        print(f"Number of trees: {model.n_estimators}")
else:
    print(f"Model file not found at: {model_path}")