from decimal import Decimal
from datetime import datetime, date
from django.db.models import Sum, Q, Count
from .models import Loan, Customer


def round_to_nearest_lakh(amount):
    """Round amount to nearest lakh (100,000)"""
    lakh = 100000
    return round(amount / lakh) * lakh


def calculate_monthly_installment(loan_amount, interest_rate, tenure):
    """
    Calculate monthly installment using compound interest formula
    EMI = P × r × (1 + r)^n / [(1 + r)^n - 1]
    where:
    P = Principal loan amount
    r = Monthly interest rate (annual rate / 12 / 100)
    n = Number of months (tenure)
    """
    if interest_rate == 0:
        return float(loan_amount / tenure)
    
    principal = float(loan_amount)
    monthly_rate = float(interest_rate) / 12 / 100
    
    emi = principal * monthly_rate * pow(1 + monthly_rate, tenure) / \
          (pow(1 + monthly_rate, tenure) - 1)
    
    return round(emi, 2)


def calculate_credit_score(customer):
    """
    Calculate credit score based on:
    i. Past Loans paid on time
    ii. Number of loans taken in past
    iii. Loan activity in current year
    iv. Loan approved volume
    v. If sum of current loans > approved limit, credit score = 0
    """
    loans = Loan.objects.filter(customer=customer)
    
    if not loans.exists():
        return 50  # Default score for new customers
    
    # Check if current loans exceed approved limit
    current_loans = loans.filter(end_date__gte=date.today())
    total_current_loan_amount = current_loans.aggregate(
        total=Sum('loan_amount')
    )['total'] or Decimal('0')
    
    if total_current_loan_amount > customer.approved_limit:
        return 0
    
    # Component 1: Past loans paid on time (40 points)
    total_emis = loans.aggregate(total=Sum('tenure'))['total'] or 0
    emis_paid_on_time = loans.aggregate(total=Sum('emis_paid_on_time'))['total'] or 0
    
    if total_emis > 0:
        on_time_score = (emis_paid_on_time / total_emis) * 40
    else:
        on_time_score = 0
    
    # Component 2: Number of loans (20 points - fewer loans is better)
    num_loans = loans.count()
    if num_loans == 0:
        loans_score = 20
    elif num_loans <= 2:
        loans_score = 15
    elif num_loans <= 5:
        loans_score = 10
    else:
        loans_score = 5
    
    # Component 3: Loan activity in current year (20 points)
    current_year = date.today().year
    current_year_loans = loans.filter(
        Q(start_date__year=current_year) | Q(end_date__year=current_year)
    ).count()
    
    if current_year_loans == 0:
        activity_score = 20
    elif current_year_loans <= 2:
        activity_score = 15
    elif current_year_loans <= 4:
        activity_score = 10
    else:
        activity_score = 5
    
    # Component 4: Loan approved volume (20 points)
    total_loan_volume = loans.aggregate(total=Sum('loan_amount'))['total'] or Decimal('0')
    
    if customer.approved_limit > 0:
        volume_ratio = float(total_loan_volume) / float(customer.approved_limit)
        if volume_ratio < 0.3:
            volume_score = 20
        elif volume_ratio < 0.6:
            volume_score = 15
        elif volume_ratio < 1.0:
            volume_score = 10
        else:
            volume_score = 5
    else:
        volume_score = 10
    
    total_score = on_time_score + loans_score + activity_score + volume_score
    
    return min(100, max(0, int(total_score)))


def determine_interest_rate_slab(credit_score):
    """
    Determine minimum interest rate based on credit score:
    - credit_score > 50: approve loan (any rate)
    - 50 > credit_score > 30: approve with rate > 12%
    - 30 > credit_score > 10: approve with rate > 16%
    - 10 > credit_score: don't approve
    """
    if credit_score > 50:
        return 0  # Any rate acceptable
    elif credit_score > 30:
        return 12
    elif credit_score > 10:
        return 16
    else:
        return None  # Not approved


def check_emi_constraint(customer):
    """
    Check if sum of current EMIs > 50% of monthly salary
    Returns True if EMIs are within acceptable range
    """
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=date.today()
    )
    
    total_emi = current_loans.aggregate(
        total=Sum('monthly_repayment')
    )['total'] or Decimal('0')
    
    max_allowed_emi = customer.monthly_salary * Decimal('0.5')
    
    return total_emi <= max_allowed_emi


def get_corrected_interest_rate(credit_score, requested_rate):
    """
    Get corrected interest rate based on credit score
    If requested rate doesn't match slab, return minimum for that slab
    """
    min_rate = determine_interest_rate_slab(credit_score)
    
    if min_rate is None:
        return None
    
    if min_rate == 0:
        return float(requested_rate)
    
    if float(requested_rate) < min_rate:
        return float(min_rate)
    
    return float(requested_rate)
