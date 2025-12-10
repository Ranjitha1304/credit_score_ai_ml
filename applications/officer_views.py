# E:\Intern Projects\credit_score\applications\officer_views.py
"""
Bank Officer Views for Loan Application Review
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
from .models import LoanApplication, ApplicationNote, ApplicationDocument
from predictions.models import PredictionResult
from users.models import User

def officer_required(view_func):
    """Decorator to check if user is a bank officer"""
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_officer() or request.user.is_admin_user()):
            messages.error(request, 'Access denied. Officer privileges required.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@login_required
@officer_required
def officer_dashboard(request):
    """Officer dashboard for reviewing applications"""
    
    # Get filter parameters with defaults
    status_filter = request.GET.get('status', 'pending_review')  # Default to 'pending_review'
    date_filter = request.GET.get('date', 'all')
    
    # Base queryset
    applications = LoanApplication.objects.all().select_related('applicant')
    
    # Apply status filter - REMOVED 'submitted' option
    if status_filter == 'pending_review':
        # Pending review includes submitted + under_review
        applications = applications.filter(status__in=['submitted', 'under_review'])
    elif status_filter == 'all_applications':
        # Show all applications (no status filter)
        pass
    elif status_filter == 'approved':
        applications = applications.filter(status='approved')
    elif status_filter == 'rejected':
        applications = applications.filter(status='rejected')
    # Removed 'submitted' filter as it's redundant with 'pending_review'
    
    # Apply date filters - CORRECT LOGIC
    if date_filter == 'today':
        today = timezone.now().date()
        applications = applications.filter(created_at__date=today)
    elif date_filter == 'week':
        week_ago = timezone.now().date() - timedelta(days=7)
        applications = applications.filter(created_at__date__gte=week_ago)
    elif date_filter == 'month':
        month_ago = timezone.now().date() - timedelta(days=30)
        applications = applications.filter(created_at__date__gte=month_ago)
    # 'all' means no date filter
    
    # Get statistics - CORRECT COUNTS
    total_apps = LoanApplication.objects.count()
    
    # Pending review = submitted + under_review
    pending_review = LoanApplication.objects.filter(
        status__in=['submitted', 'under_review']
    ).count()
    
    submitted_apps = LoanApplication.objects.filter(status='submitted').count()
    approved_apps = LoanApplication.objects.filter(status='approved').count()
    rejected_apps = LoanApplication.objects.filter(status='rejected').count()
    
    # Get applications for table (limit to 50)
    table_applications = applications.order_by('-created_at')[:50]
    
    # For each application, try to get prediction
    for app in table_applications:
        try:
            app.prediction = PredictionResult.objects.get(application=app)
        except PredictionResult.DoesNotExist:
            app.prediction = None
    
    context = {
        'applications': table_applications,
        'total_apps': total_apps,
        'pending_review': pending_review,
        'approved_apps': approved_apps,
        'rejected_apps': rejected_apps,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    
    return render(request, 'applications/officer_dashboard.html', context)


@login_required
@officer_required
def review_application(request, application_id):
    """Officer reviews a specific application"""
    application = get_object_or_404(LoanApplication, application_id=application_id)
    
    # Get prediction if exists
    try:
        prediction = PredictionResult.objects.get(application=application)
    except PredictionResult.DoesNotExist:
        prediction = None
    
    # Get application notes
    notes = ApplicationNote.objects.filter(application=application).order_by('-created_at')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        note_text = request.POST.get('note', '').strip()
        
        if action == 'approve':
            application.status = 'approved'
            application.reviewed_by = request.user
            application.reviewed_at = timezone.now()
            application.save()
            
            # Add note if provided
            if note_text:
                ApplicationNote.objects.create(
                    application=application,
                    officer=request.user,
                    note=note_text,
                    note_type='approval_note'
                )
            
            messages.success(request, f'Application #{str(application.application_id)[:8]} approved successfully!')
            return redirect('officer_dashboard')
        
        elif action == 'reject':
            application.status = 'rejected'
            application.reviewed_by = request.user
            application.reviewed_at = timezone.now()
            application.save()
            
            # Add note if provided
            if note_text:
                ApplicationNote.objects.create(
                    application=application,
                    officer=request.user,
                    note=note_text,
                    note_type='rejection_note'
                )
            
            messages.warning(request, f'Application #{str(application.application_id)[:8]} rejected.')
            return redirect('officer_dashboard')
        
        elif action == 'add_note' and note_text:
            ApplicationNote.objects.create(
                application=application,
                officer=request.user,
                note=note_text,
                note_type='review_note'
            )
            messages.info(request, 'Note added successfully.')
            return redirect('review_application', application_id=application_id)
        
        elif action == 'request_docs':
            # Request additional documents
            doc_description = request.POST.get('doc_description', 'Additional documents required')
            ApplicationNote.objects.create(
                application=application,
                officer=request.user,
                note=f"Document Request: {doc_description}",
                note_type='document_request'
            )
            
            application.status = 'document_requested'
            application.save()
            
            messages.info(request, 'Document request sent to applicant.')
            return redirect('view_documents', application_id=application_id)  # Redirect to documents page
    
    # Get similar applications for comparison
    similar_apps = LoanApplication.objects.filter(
        Q(loan_amount__range=(float(application.loan_amount) * 0.8, float(application.loan_amount) * 1.2)) |
        Q(applicant__date_of_birth__year=application.date_of_birth.year) |
        Q(employment_status=application.employment_status)
    ).exclude(id=application.id)[:5]
    
    context = {
        'application': application,
        'prediction': prediction,
        'notes': notes,
        'similar_apps': similar_apps,
    }
    
    return render(request, 'applications/review_application.html', context)

@login_required
@officer_required
def bulk_actions(request):
    """Handle bulk actions on applications"""
    if request.method == 'POST':
        action = request.POST.get('bulk_action')
        selected_apps = request.POST.getlist('selected_apps')
        
        if not selected_apps:
            messages.error(request, 'No applications selected.')
            return redirect('officer_dashboard')
        
        applications = LoanApplication.objects.filter(application_id__in=selected_apps)
        
        if action == 'approve':
            count = applications.update(
                status='approved',
                reviewed_by=request.user,
                reviewed_at=timezone.now()
            )
            messages.success(request, f'{count} applications approved.')
        
        elif action == 'reject':
            count = applications.update(
                status='rejected',
                reviewed_by=request.user,
                reviewed_at=timezone.now()
            )
            messages.warning(request, f'{count} applications rejected.')
        
        elif action == 'flag_review':
            count = applications.update(status='under_review')
            messages.info(request, f'{count} applications flagged for review.')
    
    return redirect('officer_dashboard')

@login_required
@officer_required
def view_documents(request, application_id):
    """Officer view for application documents"""
    application = get_object_or_404(LoanApplication, application_id=application_id)
    
    # Get all documents for this application
    documents = ApplicationDocument.objects.filter(application=application).order_by('-uploaded_at')
    
    if request.method == 'POST':
        document_id = request.POST.get('document_id')
        action = request.POST.get('action')
        
        if document_id and action == 'verify':
            document = get_object_or_404(ApplicationDocument, id=document_id, application=application)
            document.verified = True
            document.verified_by = request.user
            document.verified_at = timezone.now()
            document.save()
            messages.success(request, f'Document "{document.document_name}" verified.')
        elif document_id and action == 'reject':
            document = get_object_or_404(ApplicationDocument, id=document_id, application=application)
            document.verified = False
            document.verified_by = None
            document.verified_at = None
            document.notes = request.POST.get('reject_reason', '')
            document.save()
            messages.warning(request, f'Document "{document.document_name}" rejected.')
    
    context = {
        'application': application,
        'documents': documents,
    }
    
    return render(request, 'applications/view_documents.html', context)


@login_required
@officer_required
def officer_analytics(request):
    """Analytics dashboard for officers"""
    
    # Get statistics
    total_apps = LoanApplication.objects.count()
    submitted_apps = LoanApplication.objects.filter(status='submitted').count()
    under_review_apps = LoanApplication.objects.filter(status='under_review').count()
    approved_apps = LoanApplication.objects.filter(status='approved').count()
    rejected_apps = LoanApplication.objects.filter(status='rejected').count()
    draft_apps = LoanApplication.objects.filter(status='draft').count()
    
    # Calculate approval rate - FIXED: Only count processed applications
    processed_apps = approved_apps + rejected_apps
    if processed_apps > 0:
        approval_rate = (approved_apps / processed_apps) * 100
    else:
        approval_rate = 0
    
    # Calculate total loan amount
    from django.db.models import Sum
    total_loan_amount_result = LoanApplication.objects.filter(status='approved').aggregate(
        total=Sum('loan_amount')
    )
    total_loan_amount = total_loan_amount_result['total'] or 0
    
    # Risk analysis - Map your actual risk levels to low/medium/high
    # Your database shows: 'fair', 'poor', 'good'
    total_predictions = PredictionResult.objects.count()
    
    # Map your actual risk levels
    good_risk_apps = PredictionResult.objects.filter(risk_level='good').count()
    fair_risk_apps = PredictionResult.objects.filter(risk_level='fair').count()
    poor_risk_apps = PredictionResult.objects.filter(risk_level='poor').count()
    
    print(f"DEBUG: Risk levels - Good: {good_risk_apps}, Fair: {fair_risk_apps}, Poor: {poor_risk_apps}")
    
    # Get applications with predictions - FIXED field name
    applications_with_predictions = LoanApplication.objects.filter(
        prediction__isnull=False
    ).count()
    
    # Recent activity (last 10 reviewed applications)
    recent_activities = LoanApplication.objects.filter(
        reviewed_by__isnull=False
    ).select_related('reviewed_by').order_by('-reviewed_at')[:10]
    
    # Format recent activities - FIXED: Show only date, not time
    activities_list = []
    for app in recent_activities:
        # Format date only (YYYY-MM-DD)
        date_str = app.reviewed_at.strftime('%Y-%m-%d') if app.reviewed_at else 'N/A'
        
        # Get officer name
        officer_name = ''
        if app.reviewed_by:
            if app.reviewed_by.get_full_name():
                officer_name = app.reviewed_by.get_full_name()
            else:
                officer_name = app.reviewed_by.username
        
        activities_list.append({
            'date': date_str,  # Only date, no time
            'officer': officer_name,
            'action': app.get_status_display(),
            'application_id': str(app.application_id)[:8],
            'loan_amount': app.loan_amount
        })
    
    context = {
        'total_apps': total_apps,
        'submitted_apps': submitted_apps,
        'under_review_apps': under_review_apps,
        'approved_apps': approved_apps,
        'rejected_apps': rejected_apps,
        'draft_apps': draft_apps,
        'approval_rate': approval_rate,
        'total_loan_amount': total_loan_amount,
        'good_risk_apps': good_risk_apps,
        'fair_risk_apps': fair_risk_apps,
        'poor_risk_apps': poor_risk_apps,
        'total_predictions': total_predictions,
        'applications_with_predictions': applications_with_predictions,
        'recent_activities': activities_list,
    }
    
    return render(request, 'applications/officer_analytics.html', context)
