from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from decimal import Decimal

from .models import Client, CreditApplication, CreditAssessment, PaymentHistory, CreditProduct
from .services import assess_credit_application, CreditScoringService


def home(request):
    """Басты бет"""
    context = {
        'total_clients': Client.objects.count(),
        'total_applications': CreditApplication.objects.count(),
        'pending_applications': CreditApplication.objects.filter(status='pending').count(),
        'approved_applications': CreditApplication.objects.filter(status='approved').count(),
        'recent_applications': CreditApplication.objects.select_related('client').order_by('-created_at')[:5],
    }
    return render(request, 'credit_assessment/home.html', context)


def login_view(request):
    """Кіру беті"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Қате логин немесе құпия сөз!')
    
    return render(request, 'credit_assessment/login.html')


def logout_view(request):
    """Шығу"""
    logout(request)
    return redirect('home')


# ==================== КЛИЕНТТЕР ====================

@login_required
def client_list(request):
    """Клиенттер тізімі"""
    clients = Client.objects.all().order_by('-created_at')
    
    # Сүзгілеу
    search_query = request.GET.get('search', '')
    if search_query:
        clients = clients.filter(
            models.Q(first_name__icontains=search_query) |
            models.Q(last_name__icontains=search_query) |
            models.Q(iin__icontains=search_query) |
            models.Q(phone__icontains=search_query)
        )
    
    context = {
        'clients': clients,
        'search_query': search_query,
    }
    return render(request, 'credit_assessment/client_list.html', context)


@login_required
def client_detail(request, pk):
    """Клиент туралы толық ақпарат"""
    client = get_object_or_404(Client, pk=pk)
    
    context = {
        'client': client,
        'applications': client.credit_applications.select_related('assessment').all(),
        'payment_history': client.payment_history.all(),
    }
    return render(request, 'credit_assessment/client_detail.html', context)


@login_required
def client_create(request):
    """Жаңа клиент қосу"""
    if request.method == 'POST':
        try:
            client = Client.objects.create(
                first_name=request.POST.get('first_name'),
                last_name=request.POST.get('last_name'),
                middle_name=request.POST.get('middle_name', ''),
                iin=request.POST.get('iin'),
                phone=request.POST.get('phone'),
                email=request.POST.get('email', ''),
                city=request.POST.get('city'),
                address=request.POST.get('address'),
                birth_date=request.POST.get('birth_date'),
                marital_status=request.POST.get('marital_status'),
                education=request.POST.get('education'),
                employment_type=request.POST.get('employment_type'),
                workplace=request.POST.get('workplace', ''),
                position=request.POST.get('position', ''),
                work_experience_years=int(request.POST.get('work_experience_years', 0)),
                monthly_income=Decimal(request.POST.get('monthly_income')),
                has_property=request.POST.get('has_property') == 'on',
                has_vehicle=request.POST.get('has_vehicle') == 'on',
                dependents_count=int(request.POST.get('dependents_count', 0)),
            )
            messages.success(request, f'Клиент {client.full_name} сәтті қосылды!')
            return redirect('client_detail', pk=client.pk)
        except Exception as e:
            messages.error(request, f'Қате: {str(e)}')
    
    context = {
        'marital_status_choices': Client.MARITAL_STATUS_CHOICES,
        'education_choices': Client.EDUCATION_CHOICES,
        'employment_type_choices': Client.EMPLOYMENT_TYPE_CHOICES,
    }
    return render(request, 'credit_assessment/client_form.html', context)


@login_required
def client_edit(request, pk):
    """Клиентті өңдеу"""
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        try:
            client.first_name = request.POST.get('first_name')
            client.last_name = request.POST.get('last_name')
            client.middle_name = request.POST.get('middle_name', '')
            client.phone = request.POST.get('phone')
            client.email = request.POST.get('email', '')
            client.city = request.POST.get('city')
            client.address = request.POST.get('address')
            client.marital_status = request.POST.get('marital_status')
            client.education = request.POST.get('education')
            client.employment_type = request.POST.get('employment_type')
            client.workplace = request.POST.get('workplace', '')
            client.position = request.POST.get('position', '')
            client.work_experience_years = int(request.POST.get('work_experience_years', 0))
            client.monthly_income = Decimal(request.POST.get('monthly_income'))
            client.has_property = request.POST.get('has_property') == 'on'
            client.has_vehicle = request.POST.get('has_vehicle') == 'on'
            client.dependents_count = int(request.POST.get('dependents_count', 0))
            client.save()
            
            messages.success(request, 'Клиент ақпараты жаңартылды!')
            return redirect('client_detail', pk=client.pk)
        except Exception as e:
            messages.error(request, f'Қате: {str(e)}')
    
    context = {
        'client': client,
        'marital_status_choices': Client.MARITAL_STATUS_CHOICES,
        'education_choices': Client.EDUCATION_CHOICES,
        'employment_type_choices': Client.EMPLOYMENT_TYPE_CHOICES,
    }
    return render(request, 'credit_assessment/client_form.html', context)


@login_required
def client_delete(request, pk):
    """Клиентті жою"""
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        client_name = client.full_name
        client.delete()
        messages.success(request, f'Клиент {client_name} жойылды!')
        return redirect('client_list')
    
    return render(request, 'credit_assessment/client_confirm_delete.html', {'client': client})


# ==================== НЕСИЕ ӨТІНІШТЕРІ ====================

@login_required
def application_list(request):
    """Несие өтініштері тізімі"""
    applications = CreditApplication.objects.select_related('client', 'assessment').all().order_by('-created_at')
    
    # Сүзгілеу
    status = request.GET.get('status', '')
    credit_type = request.GET.get('credit_type', '')
    
    if status:
        applications = applications.filter(status=status)
    if credit_type:
        applications = applications.filter(credit_type=credit_type)
    
    context = {
        'applications': applications,
        'status_choices': CreditApplication.STATUS_CHOICES,
        'credit_type_choices': CreditApplication.CREDIT_TYPE_CHOICES,
        'selected_status': status,
        'selected_credit_type': credit_type,
    }
    return render(request, 'credit_assessment/application_list.html', context)


@login_required
def application_detail(request, pk):
    """Несие өтініші туралы толық ақпарат"""
    application = get_object_or_404(CreditApplication.objects.select_related('client'), pk=pk)
    
    context = {
        'application': application,
        'assessment': getattr(application, 'assessment', None),
    }
    return render(request, 'credit_assessment/application_detail.html', context)


@login_required
def application_create(request):
    """Жаңа несие өтініші жасау"""
    clients = Client.objects.all().order_by('last_name', 'first_name')
    
    if request.method == 'POST':
        try:
            client = get_object_or_404(Client, pk=request.POST.get('client'))
            application = CreditApplication.objects.create(
                client=client,
                credit_type=request.POST.get('credit_type'),
                amount=Decimal(request.POST.get('amount')),
                term_months=int(request.POST.get('term_months')),
                purpose=request.POST.get('purpose'),
            )
            messages.success(request, f'Несие өтініші №{application.id} сәтті жасалды!')
            return redirect('application_detail', pk=application.pk)
        except Exception as e:
            messages.error(request, f'Қате: {str(e)}')
    
    context = {
        'clients': clients,
        'credit_type_choices': CreditApplication.CREDIT_TYPE_CHOICES,
    }
    return render(request, 'credit_assessment/application_form.html', context)


@login_required
def application_edit(request, pk):
    """Несие өтінішін өңдеу"""
    application = get_object_or_404(CreditApplication, pk=pk)
    
    if request.method == 'POST':
        try:
            application.credit_type = request.POST.get('credit_type')
            application.amount = Decimal(request.POST.get('amount'))
            application.term_months = int(request.POST.get('term_months'))
            application.purpose = request.POST.get('purpose')
            application.save()
            
            messages.success(request, 'Несие өтініші жаңартылды!')
            return redirect('application_detail', pk=application.pk)
        except Exception as e:
            messages.error(request, f'Қате: {str(e)}')
    
    context = {
        'application': application,
        'credit_type_choices': CreditApplication.CREDIT_TYPE_CHOICES,
    }
    return render(request, 'credit_assessment/application_form.html', context)


@login_required
def application_delete(request, pk):
    """Несие өтінішін жою"""
    application = get_object_or_404(CreditApplication, pk=pk)
    
    if request.method == 'POST':
        application_id = application.id
        application.delete()
        messages.success(request, f'Несие өтініші №{application_id} жойылды!')
        return redirect('application_list')
    
    return render(request, 'credit_assessment/application_confirm_delete.html', {'application': application})


# ==================== НЕСИЕ БАҒАЛАУЫ ====================

@login_required
def assess_application(request, pk):
    """Несие өтінішін бағалау"""
    application = get_object_or_404(CreditApplication, pk=pk)
    
    try:
        assessment = assess_credit_application(application, request.user)
        messages.success(request, f'Бағалау сәтті аяқталды! Ұпай: {assessment.credit_score}')
    except Exception as e:
        messages.error(request, f'Бағалау қатесі: {str(e)}')
    
    return redirect('application_detail', pk=application.pk)


@login_required
def assessment_detail(request, pk):
    """Бағалау нәтижесінің толық ақпараты"""
    assessment = get_object_or_404(CreditAssessment.objects.select_related('credit_application', 'credit_application__client'), pk=pk)
    
    context = {
        'assessment': assessment,
        'score_breakdown': {
            'Табыс': assessment.income_score,
            'Жұмыс': assessment.employment_score,
            'Несие тарихы': assessment.credit_history_score,
            'Мүлік': assessment.property_score,
            'Жас': assessment.age_score,
        }
    }
    return render(request, 'credit_assessment/assessment_detail.html', context)


@login_required
def recalculate_assessment(request, pk):
    """Бағалауды қайта есептеу"""
    assessment = get_object_or_404(CreditAssessment, pk=pk)
    
    try:
        new_assessment = assess_credit_application(assessment.credit_application, request.user)
        messages.success(request, f'Бағалау қайта есептелді! Жаңа ұпай: {new_assessment.credit_score}')
    except Exception as e:
        messages.error(request, f'Қате: {str(e)}')
    
    return redirect('assessment_detail', pk=assessment.pk)


# ==================== ТӨЛЕМ ТАРИХЫ ====================

@login_required
def payment_history_list(request):
    """Төлем тарихы тізімі"""
    payments = PaymentHistory.objects.select_related('client').all().order_by('-created_at')
    
    context = {
        'payments': payments,
    }
    return render(request, 'credit_assessment/payment_history_list.html', context)


@login_required
def payment_history_create(request):
    """Төлем тарихын қосу"""
    clients = Client.objects.all().order_by('last_name', 'first_name')
    
    if request.method == 'POST':
        try:
            client = get_object_or_404(Client, pk=request.POST.get('client'))
            PaymentHistory.objects.create(
                client=client,
                creditor_name=request.POST.get('creditor_name'),
                credit_type=request.POST.get('credit_type'),
                amount=Decimal(request.POST.get('amount')),
                term_months=int(request.POST.get('term_months')),
                payment_status=request.POST.get('payment_status'),
                delays_count=int(request.POST.get('delays_count', 0)),
                max_delay_days=int(request.POST.get('max_delay_days', 0)),
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date') or None,
                is_active=request.POST.get('is_active') == 'on',
            )
            messages.success(request, 'Төлем тарихы сәтті қосылды!')
            return redirect('payment_history_list')
        except Exception as e:
            messages.error(request, f'Қате: {str(e)}')
    
    context = {
        'clients': clients,
        'payment_status_choices': PaymentHistory.PAYMENT_STATUS_CHOICES,
    }
    return render(request, 'credit_assessment/payment_history_form.html', context)


# ==================== ЕСЕПТЕР ЖӘНЕ АНАЛИТИКА ====================

@login_required
def reports(request):
    """Есептер және аналитика"""
    
    # Негізгі статистика
    total_clients = Client.objects.count()
    total_applications = CreditApplication.objects.count()
    
    # Мәртебе бойынша бөлу
    status_stats = CreditApplication.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status')
    
    # Несие түрі бойынша бөлу
    type_stats = CreditApplication.objects.values('credit_type').annotate(
        count=Count('id'),
        total_amount=Sum('amount')
    ).order_by('credit_type')
    
    # Тәуекел деңгейі бойынша бөлу
    risk_stats = CreditAssessment.objects.values('risk_level').annotate(
        count=Count('id')
    ).order_by('risk_level')
    
    # Орташа несие ұпайы
    avg_credit_score = CreditAssessment.objects.aggregate(
        avg_score=Avg('credit_score')
    )['avg_score'] or 0
    
    # Соңғы 30 күндегі өтініштер
    from datetime import timedelta
    last_30_days = timezone.now() - timedelta(days=30)
    recent_applications = CreditApplication.objects.filter(
        created_at__gte=last_30_days
    ).count()
    
    context = {
        'total_clients': total_clients,
        'total_applications': total_applications,
        'status_stats': status_stats,
        'type_stats': type_stats,
        'risk_stats': risk_stats,
        'avg_credit_score': round(avg_credit_score, 2),
        'recent_applications': recent_applications,
    }
    return render(request, 'credit_assessment/reports.html', context)


# ==================== НЕСИЕ ӨНІМДЕРІ ====================

@login_required
def credit_product_list(request):
    """Несие өнімдері тізімі"""
    products = CreditProduct.objects.filter(is_active=True).order_by('name')
    
    context = {
        'products': products,
    }
    return render(request, 'credit_assessment/credit_product_list.html', context)


# ==================== API/AJAX ====================

from django.http import JsonResponse

@login_required
def get_client_info(request):
    """AJAX: Клиент ақпаратын алу"""
    client_id = request.GET.get('client_id')
    
    try:
        client = Client.objects.get(pk=client_id)
        data = {
            'success': True,
            'client': {
                'full_name': client.full_name,
                'age': client.age,
                'monthly_income': str(client.monthly_income),
                'employment_type': client.get_employment_type_display(),
                'work_experience_years': client.work_experience_years,
                'has_property': client.has_property,
                'has_vehicle': client.has_vehicle,
            }
        }
    except Client.DoesNotExist:
        data = {'success': False, 'error': 'Клиент табылмады'}
    
    return JsonResponse(data)


@login_required
def calculate_monthly_payment(request):
    """AJAX: Айлық төлемді есептеу"""
    try:
        amount = Decimal(request.GET.get('amount', 0))
        term = int(request.GET.get('term', 1))
        rate = Decimal(request.GET.get('rate', 18))  # Жылдық мөлшерлеме
        
        monthly_rate = float(rate) / 100 / 12
        
        if monthly_rate == 0:
            payment = amount / term
        else:
            payment = float(amount) * (monthly_rate * (1 + monthly_rate) ** term) / \
                      ((1 + monthly_rate) ** term - 1)
        
        data = {
            'success': True,
            'monthly_payment': round(payment, 2),
            'total_payment': round(payment * term, 2),
            'overpayment': round(payment * term - float(amount), 2),
        }
    except Exception as e:
        data = {'success': False, 'error': str(e)}
    
    return JsonResponse(data)
