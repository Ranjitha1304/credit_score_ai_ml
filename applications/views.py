"""
Loan Application Views
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from .models import LoanApplication, ApplicationDocument
from .forms import LoanApplicationForm, DocumentUploadForm
from predictions.ml_engine import CreditScorePredictor
from predictions.models import PredictionResult
from predictions.forms import CreditScorePredictionForm
import os

@login_required
def dashboard(request):
    """Main dashboard view for individual users"""
    # If user is officer or admin, redirect to officer dashboard
    if request.user.is_officer() or request.user.is_admin_user():
        return redirect('officer_dashboard')
    
    try:
        # Filter by current user only
        user_applications = LoanApplication.objects.filter(applicant=request.user)
        
        context = {
            'total_applications': user_applications.count(),
            'pending_applications': user_applications.filter(status='submitted').count(),
            'approved_applications': user_applications.filter(status='approved').count(),
            'rejected_applications': user_applications.filter(status='rejected').count()
        }
    except Exception as e:
        context = {
            'total_applications': 0,
            'pending_applications': 0,
            'approved_applications': 0,
            'rejected_applications': 0
        }
    
    # Get recent applications for this user only
    try:
        recent_applications = LoanApplication.objects.filter(applicant=request.user).order_by('-created_at')[:5]
        context['recent_applications'] = recent_applications
    except:
        context['recent_applications'] = []
    
    return render(request, 'applications/dashboard.html', context)

@login_required
def apply_loan(request):
    """Create new loan application"""
    if request.method == 'POST':
        form = LoanApplicationForm(request.POST, user=request.user)
        
        # DEBUG: Print form errors to console
        if not form.is_valid():
            print("=== FORM VALIDATION ERRORS ===")
            for field, errors in form.errors.items():
                for error in errors:
                    print(f"{field}: {error}")
            print("=== END ERRORS ===")

        if form.is_valid():
            application = form.save(commit=False)
            application.applicant = request.user
            
            # Check if user wants to save as draft or submit immediately
            if 'save_draft' in request.POST:
                application.status = 'draft'
                application.save()
                messages.success(request, 'Loan application saved as draft!')
                return redirect('application_detail', application_id=application.application_id)
            
            elif 'submit_application' in request.POST:
                application.status = 'submitted'
                application.save()
                
                # Generate prediction
                try:
                    predictor = CreditScorePredictor()
                    
                    # Prepare data for prediction
                    data = {
                        'age': (application.date_of_birth.year - 2024) if application.date_of_birth else 35,
                        'monthly_income': float(application.monthly_income),
                        'monthly_expenses': float(application.monthly_expenses),
                        'savings_balance': float(application.savings_balance),
                        'current_debts': float(application.current_debts),
                        'loan_amount': float(application.loan_amount),
                        'loan_term': application.loan_term,
                        'employment_status': application.employment_status,
                        'employment_duration': application.employment_duration,
                        'education_level': application.education_level,
                        'credit_history_length': application.credit_history_length,
                        'payment_delays': application.payment_delays,
                        'credit_card_count': application.credit_card_count,
                    }
                    
                    # Get prediction
                    result = predictor.predict(data)
                    
                    # Save prediction
                    prediction = PredictionResult.objects.create(
                        application=application,
                        predicted_score=result['predicted_score'],
                        approval_probability=result['approval_probability'],
                        risk_level=result['risk_level'],
                        predicted_status=result['predicted_status'],
                        feature_importance=result['feature_importance'],
                        positive_factors=result['positive_factors'],
                        negative_factors=result['negative_factors']
                    )
                    
                    messages.success(request, 'Application submitted successfully! Prediction generated.')
                except Exception as e:
                    messages.warning(request, f'Application submitted but prediction failed: {str(e)}')
                
                return redirect('application_detail', application_id=application.application_id)
        else:
            messages.error(request, 'Please correct the errors in the form.')
    else:
        # Pass user to form for pre-filling
        form = LoanApplicationForm(user=request.user)
    
    return render(request, 'applications/apply_loan.html', {'form': form})

@login_required
def quick_predict(request):
    """Professional Credit Score Prediction"""
    if request.method == 'POST':
        form = CreditScorePredictionForm(request.POST, user=request.user)
        
        # DEBUG: Print form errors
        if not form.is_valid():
            print("FORM ERRORS:", form.errors)
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
        
        if form.is_valid():
            # Get form data
            data = form.cleaned_data
            
            # Add user data
            data['age'] = request.user.get_age()
            data['employment_status'] = request.user.employment_status
            
            # Make prediction
            try:
                predictor = CreditScorePredictor()
                result = predictor.predict(data, request.user)
                print("DEBUG: Prediction successful, result keys:", result.keys() if result else "No result")
                print("DEBUG: Feature importance keys:", result['feature_importance'].keys() if isinstance(result['feature_importance'], dict) else type(result['feature_importance']))
                print("DEBUG: Feature importance:", result['feature_importance'])
                meter_position = ((result['predicted_score'] - 300) / 550 * 100)
                
                return render(request, 'applications/professional_prediction_result.html', {
                    'result': result,
                    'form_data': data,
                    'user': request.user,
                    'meter_position': meter_position
                })
            except Exception as e:
                print("DEBUG: Exception in prediction:", str(e))
                messages.error(request, f'Prediction failed: {str(e)}')
    else:
        form = CreditScorePredictionForm(user=request.user)
    
    return render(request, 'applications/professional_quick_predict.html', {'form': form})

@login_required
def application_detail(request, application_id):
    """View application details with document upload"""
    try:
        application = get_object_or_404(LoanApplication, application_id=application_id, applicant=request.user)
        
        # Check if prediction exists
        prediction = None
        try:
            prediction = PredictionResult.objects.get(application=application)
        except PredictionResult.DoesNotExist:
            prediction = None
        
        # Get documents for this application
        documents = ApplicationDocument.objects.filter(application=application).order_by('-uploaded_at')
        
        # Document upload form
        document_form = DocumentUploadForm()
        
        if request.method == 'POST' and 'upload_document' in request.POST:
            document_form = DocumentUploadForm(request.POST, request.FILES)
            if document_form.is_valid():
                document = document_form.save(commit=False)
                document.application = application
                document.save()
                messages.success(request, 'Document uploaded successfully!')
                return redirect('application_detail', application_id=application_id)
            else:
                messages.error(request, 'Error uploading document. Please check the file.')
        
        return render(request, 'applications/application_detail.html', {
            'application': application,
            'prediction': prediction,
            'documents': documents,
            'document_form': document_form
        })
    except Exception as e:
        messages.error(request, f'Error loading application: {str(e)}')
        return redirect('application_list')

@login_required
def delete_document(request, document_id):
    """Delete an uploaded document"""
    try:
        document = get_object_or_404(ApplicationDocument, id=document_id)
        # Check if user owns the application
        if document.application.applicant != request.user:
            messages.error(request, 'You are not authorized to delete this document.')
            return redirect('application_list')
        
        # Delete file from storage
        if document.document_file:
            if os.path.isfile(document.document_file.path):
                os.remove(document.document_file.path)
        
        document.delete()
        messages.success(request, 'Document deleted successfully.')
    except Exception as e:
        messages.error(request, f'Error deleting document: {str(e)}')
    
    return redirect('application_detail', application_id=document.application.application_id)

@login_required
def submit_application(request, application_id):
    """Submit draft application for processing"""
    try:
        application = get_object_or_404(LoanApplication, application_id=application_id, applicant=request.user)
        
        if application.status == 'draft':
            # Make prediction
            predictor = CreditScorePredictor()
            
            # Prepare data for prediction
            data = {
                'age': (application.date_of_birth.year - 2024) if application.date_of_birth else 35,
                'monthly_income': float(application.monthly_income),
                'monthly_expenses': float(application.monthly_expenses),
                'savings_balance': float(application.savings_balance),
                'current_debts': float(application.current_debts),
                'loan_amount': float(application.loan_amount),
                'loan_term': application.loan_term,
                'employment_status': application.employment_status,
                'employment_duration': application.employment_duration,
                'education_level': application.education_level,
                'credit_history_length': application.credit_history_length,
                'payment_delays': application.payment_delays,
                'credit_card_count': application.credit_card_count,
            }
            
            # Get prediction
            result = predictor.predict(data)
            
            # Save prediction
            prediction = PredictionResult.objects.create(
                application=application,
                predicted_score=result['predicted_score'],
                approval_probability=result['approval_probability'],
                risk_level=result['risk_level'],
                predicted_status=result['predicted_status'],
                feature_importance=result['feature_importance'],
                positive_factors=result['positive_factors'],
                negative_factors=result['negative_factors']
            )
            
            # Update application status
            application.status = 'submitted'
            application.save()
            
            messages.success(request, 'Application submitted successfully! Prediction generated.')
        else:
            messages.info(request, 'Application has already been submitted.')
    
    except Exception as e:
        messages.error(request, f'Error submitting application: {str(e)}')
    
    return redirect('application_detail', application_id=application_id)

@login_required
def application_list(request):
    """List all applications for the user"""
    applications = LoanApplication.objects.filter(applicant=request.user).order_by('-created_at')
    
    # Calculate counts for each status
    total_count = applications.count()
    submitted_count = applications.filter(status='submitted').count()
    approved_count = applications.filter(status='approved').count()
    rejected_count = applications.filter(status='rejected').count()
    draft_count = applications.filter(status='draft').count()
    
    context = {
        'applications': applications,
        'total_count': total_count,
        'submitted_count': submitted_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'draft_count': draft_count,
    }
    
    return render(request, 'applications/application_list.html', context)

def home(request):
    """Home page for unauthenticated users"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    return render(request, 'applications/home.html')