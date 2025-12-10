import pandas as pd
import numpy as np
import joblib
import os
from django.conf import settings
from datetime import date

class CreditScorePredictor:
    def __init__(self, model_path=None):
        if model_path is None:
            model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'credit_score_model.pkl')
        
        try:
            if os.path.exists(model_path):
                self.model = joblib.load(model_path)
                self.feature_names = self.model.feature_names_in_ if hasattr(self.model, 'feature_names_in_') else []
            else:
                self.model = None
                self.feature_names = []
        except:
            self.model = None
            self.feature_names = []
    
    def predict(self, form_data, user=None):
        """
        Professional credit score prediction with employment-specific logic
        """
        try:
            if self.model is None:
                return self._rule_based_prediction(form_data, user)
            
            # Prepare features based on employment status
            features = self._prepare_features(form_data, user)
            
            # Make prediction
            prediction = self.model.predict([features])[0]
            probability = self.model.predict_proba([features])[0]
            
            # Calculate score and risk
            score, risk_level, status, loan_terms = self._calculate_score_and_risk(
                prediction, probability, form_data, user
            )
            
            # Generate detailed factors
            factors = self._generate_detailed_factors(form_data, user, score)
            
            # CALCULATE REAL IMPORTANCE BASED ON USER'S ACTUAL INPUT
            real_importance = self._calculate_real_importance(form_data, user, score)

            # ALWAYS show approval probability (probability[1] = probability of "good credit")
            approval_probability = round(float(probability[1] * 100), 2)

            # FIX: Adjust probability based on calculated credit score for logical consistency
            # If ML model probability doesn't match our calculated score, adjust it
            if score >= 780:
                # Excellent score: probability should be high
                if approval_probability < 85:
                    approval_probability = max(approval_probability, 85)
            elif score >= 730:
                # Very good score: probability should be high
                if approval_probability < 75:
                    approval_probability = max(approval_probability, 75)
            elif score >= 680:
                # Good score: probability should be good
                if approval_probability < 65:
                    approval_probability = max(approval_probability, 65)
            elif score >= 640:
                # Fair score: probability should be moderate
                if approval_probability < 50:
                    approval_probability = max(approval_probability, 50)
            elif score >= 600:
                # Borderline: probability should be low-moderate
                if approval_probability > 70:
                    approval_probability = min(approval_probability, 70)
            elif score >= 550:
                # Poor: probability should be low
                if approval_probability > 40:
                    approval_probability = min(approval_probability, 40)
            else:
                # Very poor: probability should be very low
                approval_probability = min(approval_probability, 25)

            # Ensure probability is between 0-100
            approval_probability = max(0, min(100, approval_probability))
            
            return {
                'predicted_score': score,
                'approval_probability': approval_probability,
                'risk_level': risk_level,
                'predicted_status': status,
                'loan_terms': loan_terms,
                'feature_importance': real_importance,  # Use REAL importance
                'positive_factors': factors['positive'],
                'negative_factors': factors['negative'],
                'recommendations': factors['recommendations'],
                'risk_explanation': self._get_risk_explanation(risk_level, score)
            }
        except Exception as e:
            print(f"Prediction error: {str(e)}")
            return self._rule_based_prediction(form_data, user)
    
    def _calculate_real_importance(self, form_data, user, final_score):
        """Calculate ACTUAL importance of each factor for THIS user's score"""
        importance = {}
        
        # Get user's actual values
        monthly_income = float(form_data.get('monthly_income', 0))
        current_debts = float(form_data.get('current_debts', 0))
        savings_balance = float(form_data.get('savings_balance', 0))
        payment_delays = form_data.get('payment_delays', 0)
        credit_history = form_data.get('credit_history_length', 0)
        age = form_data.get('age', 30)
        loan_amount = float(form_data.get('loan_amount', 0))
        
        # 1. Debt Impact (5-30%) - MINIMUM 5% even if no debt
        if current_debts == 0:
            importance['current_debts'] = 5  # Changed from 0 to 5
        else:
            debt_ratio = (current_debts / max(monthly_income, 1)) * 100
            if debt_ratio > 50:
                importance['current_debts'] = 30
            elif debt_ratio > 30:
                importance['current_debts'] = 20
            else:
                importance['current_debts'] = 10
        
        # 2. Income Impact (5-25%) - Always has some impact
        if monthly_income > 100000:
            importance['monthly_income'] = 10  # Increased from 5
        elif monthly_income > 50000:
            importance['monthly_income'] = 15  # Increased from 10
        elif monthly_income > 25000:
            importance['monthly_income'] = 20  # Increased from 15
        else:
            importance['monthly_income'] = 25
        
        # 3. Payment History Impact (5-25%) - MINIMUM 5%
        if payment_delays == 0:
            importance['payment_delays'] = 5  # Changed from 0 to 5
        elif payment_delays <= 2:
            importance['payment_delays'] = 10
        elif payment_delays <= 5:
            importance['payment_delays'] = 20
        else:
            importance['payment_delays'] = 25
        
        # 4. Credit History Impact (5-15%) - MINIMUM 5%
        if credit_history > 60:
            importance['credit_history_length'] = 5  # Changed from 5 (good)
        elif credit_history > 24:
            importance['credit_history_length'] = 10
        else:
            importance['credit_history_length'] = 15
        
        # 5. Employment Impact (5-20%) - MINIMUM 5%
        if user and user.employment_status == 'employed':
            emp_duration = form_data.get('employment_duration', 0)
            if emp_duration > 60:
                importance['employment_status'] = 5
            elif emp_duration > 24:
                importance['employment_status'] = 10
            else:
                importance['employment_status'] = 15
        elif user and user.employment_status == 'unemployed':
            importance['employment_status'] = 20
        else:
            importance['employment_status'] = 10
        
        # 6. Savings Impact (3-10%) - MINIMUM 3%
        savings_ratio = (savings_balance / max(monthly_income * 6, 1)) * 100
        if savings_ratio > 100:
            importance['savings_balance'] = 3  # Changed from 0 to 3
        elif savings_ratio > 50:
            importance['savings_balance'] = 5
        else:
            importance['savings_balance'] = 10
        
        # 7. Loan Amount Impact (3-10%) - MINIMUM 3%
        if loan_amount == 0:
            importance['loan_amount'] = 3  # Changed from 0 to 3
        else:
            loan_to_income = (loan_amount / max(monthly_income * 12, 1)) * 100
            if loan_to_income > 200:
                importance['loan_amount'] = 10
            elif loan_to_income > 100:
                importance['loan_amount'] = 7
            else:
                importance['loan_amount'] = 3
        
        # 8. Age Impact (2-5%) - Always has impact
        if age < 25:
            importance['age'] = 5
        elif age > 60:
            importance['age'] = 5
        else:
            importance['age'] = 2
        
        # 9. Add missing important factors (5-15% each)
        # Loan Term Impact
        loan_term = form_data.get('loan_term', 12)
        if loan_term > 60:
            importance['loan_term'] = 15  # Very long term = high impact
        elif loan_term > 36:
            importance['loan_term'] = 10
        else:
            importance['loan_term'] = 5
        
        # Credit Card Count Impact
        credit_cards = form_data.get('credit_card_count', 0)
        if credit_cards > 5:
            importance['credit_card_count'] = 10  # Too many cards
        elif credit_cards > 2:
            importance['credit_card_count'] = 5   # Moderate
        else:
            importance['credit_card_count'] = 3   # Few cards
        
        # Default History Impact
        has_default = 1 if form_data.get('has_default_history', False) else 0
        importance['default_history'] = 15 if has_default else 5
        
        # Normalize to 100%
        total = sum(importance.values())
        if total > 0:
            normalized = {}
            for key, value in importance.items():
                normalized[key] = round((value / total) * 100, 2)
            return normalized

        return self._get_default_feature_importance()
    
    def _prepare_features(self, data, user):
        """Prepare exactly 15 features matching the trained model"""
        features = []
        
        # Feature 1-5: Basic financials (with defaults)
        features.extend([
            data.get('age', 30) or 30,
            float(data.get('monthly_income', 0)) or 0,
            float(data.get('savings_balance', 0)) or 0,
            float(data.get('current_debts', 0)) or 0,
            float(data.get('loan_amount', 0)) or 0,
        ])
        
        # Feature 6-9: Loan and credit details (with defaults)
        features.extend([
            data.get('loan_term', 12) or 12,
            data.get('credit_history_length', 0) or 0,
            data.get('payment_delays', 0) or 0,
            data.get('credit_card_count', 0) or 0,
        ])
        
        # Feature 10-11: Employment indicators
        features.extend([
            1 if user and user.employment_status == 'employed' else 0,
            self._calculate_debt_to_income(
                float(data.get('monthly_income', 1) or 1), 
                float(data.get('current_debts', 0) or 0)
            ),
        ])
        
        # Feature 12-15: Additional features (ensure no None values)
        features.extend([
            data.get('employment_duration', 0) or 0,  # FIX: Handle None
            self._get_company_type_score(data.get('company_type', 'private')),
            1 if data.get('has_default_history', False) else 0,
            self._get_loan_purpose_score(data.get('loan_purpose', 'personal')),
        ])
        
        # Ensure all features are numeric (no None values)
        features = [0 if f is None else f for f in features]
        
        return features

    def _get_company_type_score(self, company_type):
        """Convert company type to numeric score"""
        scores = {
            'government': 4,
            'mnc': 3,
            'private': 2,
            'startup': 1,
            'other': 0
        }
        return scores.get(company_type, 0)

    def _get_loan_purpose_score(self, loan_purpose):
        """Convert loan purpose to numeric score"""
        scores = {
            'home': 5,
            'education': 4,
            'medical': 3,
            'car': 2,
            'business': 1,
            'personal': 0,
            'other': 0
        }
        return scores.get(loan_purpose, 0)
    
    def _calculate_employment_score(self, data, user):
        """Calculate score based on employment status and details"""
        if not user:
            return 50
        
        base_scores = {
            'employed': 80,
            'self_employed': 70,
            'retired': 60,
            'unemployed': 30
        }
        
        score = base_scores.get(user.employment_status, 50)
        
        # Adjust based on duration
        if user.employment_status == 'employed':
            duration = data.get('employment_duration', 0)
            if duration > 60: score += 20  # >5 years
            elif duration > 24: score += 10  # >2 years
        
        elif user.employment_status == 'self_employed':
            duration = data.get('business_duration', 0)
            if duration > 10: score += 25  # >10 years
            elif duration > 5: score += 15  # >5 years
        
        elif user.employment_status == 'retired':
            pension = float(data.get('pension_amount', 0))
            if pension > 50000: score += 20
            elif pension > 25000: score += 10
        
        return min(100, score)
    
    def _calculate_debt_to_income(self, income, debt):
        return (debt / max(income, 1)) * 100 if income > 0 else 100
    
    def _calculate_savings_ratio(self, savings, income):
        return (savings / max(income * 6, 1)) * 100  # Savings as % of 6 months income
    
    def _calculate_score_and_risk(self, prediction, probability, data, user):
        """Calculate final score with employment considerations"""
        base_score = 650
        
        # Base adjustments
        monthly_income = float(data.get('monthly_income', 0))
        if monthly_income > 100000:
            base_score += 50
        elif monthly_income > 50000:
            base_score += 30
        elif monthly_income > 25000:
            base_score += 15
        
        # Debt adjustment
        debt_ratio = self._calculate_debt_to_income(
            monthly_income, 
            float(data.get('current_debts', 0))
        )
        if debt_ratio > 50:
            base_score -= 70
        elif debt_ratio > 30:
            base_score -= 40
        
        # Employment adjustment
        if user:
            if user.employment_status == 'unemployed':
                base_score -= 50
            elif user.employment_status == 'retired':
                base_score += 10  # Stable income
        
        # Payment history
        delays = data.get('payment_delays', 0)
        base_score -= delays * 15
        
        # Credit history length
        history = data.get('credit_history_length', 0)
        if history > 60:  # >5 years
            base_score += 40
        elif history > 24:  # >2 years
            base_score += 20
        
        # Ensure score is within range
        final_score = max(300, min(850, base_score))

        # Get approval probability (probability of being "good credit")
        approval_prob = probability[1] if prediction == 1 else probability[0]

        # Professional Credit Decision Logic (Real Banking Standards)
        if final_score >= 780:
            risk_level = 'excellent'
            status = 'approved'
            loan_terms = 'premium'  # Lowest interest rates
        elif final_score >= 730:
            risk_level = 'very_good'
            status = 'approved'
            loan_terms = 'favorable'  # Good interest rates
        elif final_score >= 680:
            risk_level = 'good'
            status = 'approved'
            loan_terms = 'standard'  # Standard rates
        elif final_score >= 640:
            risk_level = 'fair'
            # For fair scores, check additional factors
            if probability[1] > 0.60:  # >60% approval probability
                status = 'approved'
                loan_terms = 'restricted'  # Higher rates, lower amounts
            else:
                status = 'manual_review'  # Needs officer review
                loan_terms = 'pending'
        elif final_score >= 600:
            risk_level = 'borderline'
            # Borderline cases need strong probability
            if probability[1] > 0.70:  # >70% approval probability
                status = 'manual_review'
                loan_terms = 'pending'
            else:
                status = 'rejected'
                loan_terms = 'none'
        elif final_score >= 550:
            risk_level = 'poor'
            # Poor scores only approved in exceptional cases
            if probability[1] > 0.75:  # Very high probability needed
                status = 'manual_review'
                loan_terms = 'pending'
            else:
                status = 'rejected'
                loan_terms = 'none'
        else:
            risk_level = 'very_poor'
            status = 'rejected'
            loan_terms = 'none'

        return int(final_score), risk_level, status, loan_terms    
    
    def _generate_detailed_factors(self, data, user, score):
        """Generate detailed positive/negative factors and recommendations"""
        factors = {
            'positive': [],
            'negative': [],
            'recommendations': []
        }
        
        # Income factors
        monthly_income = float(data.get('monthly_income', 0))
        if monthly_income > 50000:
            factors['positive'].append("Good income level")
        elif monthly_income < 20000:
            factors['negative'].append("Low income level")
            factors['recommendations'].append("Consider increasing your income sources")
        
        # Employment factors
        if user:
            emp_status = user.employment_status
            if emp_status == 'employed':
                duration = data.get('employment_duration', 0)
                if duration > 24:
                    factors['positive'].append("Stable employment history")
                else:
                    factors['negative'].append("Short employment duration")
                    factors['recommendations'].append("Build longer employment history")
            
            elif emp_status == 'unemployed':
                factors['negative'].append("Currently unemployed")
                factors['recommendations'].append("Consider securing stable employment")
        
        # Debt factors
        debt_ratio = self._calculate_debt_to_income(
            monthly_income, 
            float(data.get('current_debts', 0))
        )
        if debt_ratio > 40:
            factors['negative'].append(f"High debt-to-income ratio ({debt_ratio:.1f}%)")
            factors['recommendations'].append("Reduce existing debts before applying")
        elif debt_ratio < 20:
            factors['positive'].append("Healthy debt-to-income ratio")
        
        # Payment history
        delays = data.get('payment_delays', 0)
        if delays == 0:
            factors['positive'].append("No payment delays")
        elif delays > 3:
            factors['negative'].append(f"Multiple payment delays ({delays})")
            factors['recommendations'].append("Improve payment discipline")
        
        # Credit score based factors
        if score >= 750:
            factors['positive'].append("Excellent credit profile")
        elif score < 600:
            factors['negative'].append("Below average credit score")
            factors['recommendations'].append(f"Aim for credit score above 650. Current: {score}")
        
        return factors
    
    def _get_risk_explanation(self, risk_level, score):
        explanations = {
            'excellent': f"Excellent credit profile with score {score}. Eligible for premium loan terms with lowest interest rates.",
            'very_good': f"Very good credit profile with score {score}. Eligible for favorable loan terms with competitive interest rates.",
            'good': f"Good credit profile with score {score}. Eligible for standard loan terms with market interest rates.",
            'fair': f"Fair credit profile with score {score}. May receive approval with restricted terms or require additional verification.",
            'borderline': f"Borderline credit profile with score {score}. Requires manual review by loan officer. Consider improving credit parameters.",
            'poor': f"Poor credit profile with score {score}. Unlikely to be approved without exceptional circumstances or strong co-applicant.",
            'very_poor': f"Very poor credit profile with score {score}. Significant credit improvements needed before loan consideration.",
            'low': f"Low risk profile with score {score}. High approval probability with favorable terms.",
            'medium': f"Medium risk profile with score {score}. Standard approval process with normal terms.",
            'high': f"High risk profile with score {score}. Likely to face approval challenges.",
            'very_high': f"Very high risk profile with score {score}. Currently not eligible for loan approval."
        }
        return explanations.get(risk_level, f"{risk_level.replace('_', ' ').title()} risk profile with score {score}. Standard assessment applies.")
    
    def _get_feature_importance(self):
        """Get feature importance from model or return meaningful defaults"""
        try:
            if self.model and hasattr(self.model, 'feature_importances_'):
                # If model has feature names, use them
                if hasattr(self.model, 'feature_names_in_'):
                    feature_names = self.model.feature_names_in_
                else:
                    # Create generic feature names
                    feature_names = [f'feature_{i+1}' for i in range(len(self.model.feature_importances_))]
                
                importance_dict = dict(zip(feature_names, self.model.feature_importances_))
                # Normalize to percentages
                total = sum(importance_dict.values())
                if total > 0:
                    # Convert numpy types to Python native types
                    result = {}
                    for k, v in importance_dict.items():
                        # Convert np.float64 to Python float
                        if hasattr(v, 'item'):  # numpy type
                            result[k] = float(round((v.item() / total) * 100, 2))
                        else:
                            result[k] = float(round((v / total) * 100, 2))
                    return result
                else:
                    return self._get_default_feature_importance()
            else:
                return self._get_default_feature_importance()
        except Exception as e:
            print(f"Error getting feature importance: {e}")
            return self._get_default_feature_importance()
    
    def _get_default_feature_importance(self):
        """Return meaningful default feature importances"""
        return {
            'income_stability': 22.5,
            'debt_management': 20.0,
            'payment_history': 18.5,
            'credit_utilization': 15.0,
            'credit_history_length': 10.0,
            'employment_status': 8.5,
            'credit_mix': 5.0,
            'new_credit': 0.5
        }    
    
    def _rule_based_prediction(self, data, user):
        """Professional rule-based fallback when ML model fails"""
        # Simple calculation for fallback
        base_score = 650
        
        # Adjust based on income
        monthly_income = float(data.get('monthly_income', 0))
        if monthly_income > 50000:
            base_score += 50
        elif monthly_income > 25000:
            base_score += 25
        
        # Adjust based on debts
        current_debts = float(data.get('current_debts', 0))
        if current_debts > 0:
            debt_ratio = current_debts / max(monthly_income, 1)
            if debt_ratio > 0.5:
                base_score -= 80
            elif debt_ratio > 0.3:
                base_score -= 40
        
        # Adjust based on payment history
        payment_delays = data.get('payment_delays', 0)
        if payment_delays > 0:
            base_score -= payment_delays * 15
        
        # Ensure score is within range
        final_score = max(300, min(850, base_score))
        
        # Simple risk determination
        if final_score >= 750:
            risk_level = 'excellent'
            status = 'approved'
            loan_terms = 'premium'
        elif final_score >= 680:
            risk_level = 'good'
            status = 'approved'
            loan_terms = 'standard'
        elif final_score >= 640:
            risk_level = 'fair'
            status = 'manual_review'
            loan_terms = 'pending'
        elif final_score >= 600:
            risk_level = 'borderline'
            status = 'manual_review'
            loan_terms = 'pending'
        else:
            risk_level = 'poor'
            status = 'rejected'
            loan_terms = 'none'
        
        # Generate factors
        factors = self._generate_detailed_factors(data, user, final_score)
        
        return {
            'predicted_score': final_score,
            'approval_probability': 75.0 if final_score >= 650 else 40.0,
            'risk_level': risk_level,
            'predicted_status': status,
            'loan_terms': loan_terms,
            'feature_importance': self._get_feature_importance(),
            'positive_factors': factors['positive'],
            'negative_factors': factors['negative'],
            'recommendations': factors['recommendations'],
            'risk_explanation': self._get_risk_explanation(risk_level, final_score)
        }