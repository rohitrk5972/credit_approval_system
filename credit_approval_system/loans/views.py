from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from datetime import date, timedelta
from decimal import Decimal

from .models import Customer, Loan
from .serializers import (
    CustomerSerializer,
    RegisterCustomerSerializer,
    CheckEligibilitySerializer,
    EligibilityResponseSerializer,
    CreateLoanSerializer,
    LoanResponseSerializer,
    LoanDetailSerializer,
    LoanListSerializer
)
from .utils import (
    round_to_nearest_lakh,
    calculate_monthly_installment,
    calculate_credit_score,
    determine_interest_rate_slab,
    check_emi_constraint,
    get_corrected_interest_rate
)


@api_view(['POST'])
def register_customer(request):
    """
    Register a new customer
    approved_limit = 36 * monthly_salary (rounded to nearest lakh)
    """
    serializer = RegisterCustomerSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    data = serializer.validated_data
    
    # Calculate approved limit
    approved_limit = round_to_nearest_lakh(36 * data['monthly_income'])
    
    # Create customer
    customer = Customer.objects.create(
        first_name=data['first_name'],
        last_name=data['last_name'],
        age=data['age'],
        phone_number=data['phone_number'],
        monthly_salary=data['monthly_income'],
        approved_limit=approved_limit,
        current_debt=0
    )
    
    response_serializer = CustomerSerializer(customer)
    return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def check_eligibility(request):
    """
    Check loan eligibility based on credit score
    """
    serializer = CheckEligibilitySerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    data = serializer.validated_data
    
    # Get customer
    try:
        customer = Customer.objects.get(customer_id=data['customer_id'])
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Calculate credit score
    credit_score = calculate_credit_score(customer)
    
    # Check EMI constraint
    emi_acceptable = check_emi_constraint(customer)
    
    # Determine approval and corrected interest rate
    min_rate = determine_interest_rate_slab(credit_score)
    
    if min_rate is None or not emi_acceptable:
        approval = False
        corrected_rate = data['interest_rate']
    else:
        corrected_rate = get_corrected_interest_rate(credit_score, data['interest_rate'])
        approval = True
    
    # Calculate monthly installment
    if approval:
        monthly_installment = calculate_monthly_installment(
            data['loan_amount'],
            corrected_rate,
            data['tenure']
        )
        
        # Final check: if new EMI would exceed 50% of salary
        current_loans = Loan.objects.filter(
            customer=customer,
            end_date__gte=date.today()
        )
        current_emi = sum([float(loan.monthly_repayment) for loan in current_loans])
        total_emi = current_emi + monthly_installment
        
        if total_emi > float(customer.monthly_salary) * 0.5:
            approval = False
    else:
        monthly_installment = 0
    
    response_data = {
        'customer_id': customer.customer_id,
        'approval': approval,
        'interest_rate': float(data['interest_rate']),
        'corrected_interest_rate': float(corrected_rate) if corrected_rate else 0,
        'tenure': data['tenure'],
        'monthly_installment': monthly_installment
    }
    
    response_serializer = EligibilityResponseSerializer(data=response_data)
    response_serializer.is_valid(raise_exception=True)
    
    return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def create_loan(request):
    """
    Create a new loan based on eligibility
    """
    serializer = CreateLoanSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    data = serializer.validated_data
    
    # Get customer
    try:
        customer = Customer.objects.get(customer_id=data['customer_id'])
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Calculate credit score
    credit_score = calculate_credit_score(customer)
    
    # Check EMI constraint
    emi_acceptable = check_emi_constraint(customer)
    
    # Determine approval
    min_rate = determine_interest_rate_slab(credit_score)
    
    if min_rate is None:
        return Response({
            'loan_id': None,
            'customer_id': customer.customer_id,
            'loan_approved': False,
            'message': 'Credit score too low. Loan cannot be approved.',
            'monthly_installment': None
        }, status=status.HTTP_200_OK)
    
    if not emi_acceptable:
        return Response({
            'loan_id': None,
            'customer_id': customer.customer_id,
            'loan_approved': False,
            'message': 'Current EMIs exceed 50% of monthly salary.',
            'monthly_installment': None
        }, status=status.HTTP_200_OK)
    
    # Get corrected interest rate
    corrected_rate = get_corrected_interest_rate(credit_score, data['interest_rate'])
    
    # Calculate monthly installment
    monthly_installment = calculate_monthly_installment(
        data['loan_amount'],
        corrected_rate,
        data['tenure']
    )
    
    # Final EMI check with new loan
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=date.today()
    )
    current_emi = sum([float(loan.monthly_repayment) for loan in current_loans])
    total_emi = current_emi + monthly_installment
    
    if total_emi > float(customer.monthly_salary) * 0.5:
        return Response({
            'loan_id': None,
            'customer_id': customer.customer_id,
            'loan_approved': False,
            'message': 'Adding this loan would exceed 50% EMI limit.',
            'monthly_installment': None
        }, status=status.HTTP_200_OK)
    
    # Create the loan
    start_date = date.today()
    end_date = start_date + timedelta(days=30 * data['tenure'])
    
    loan = Loan.objects.create(
        customer=customer,
        loan_amount=data['loan_amount'],
        tenure=data['tenure'],
        interest_rate=corrected_rate,
        monthly_repayment=monthly_installment,
        emis_paid_on_time=0,
        start_date=start_date,
        end_date=end_date
    )
    
    # Update customer's current debt
    customer.current_debt += data['loan_amount']
    customer.save()
    
    return Response({
        'loan_id': loan.loan_id,
        'customer_id': customer.customer_id,
        'loan_approved': True,
        'message': 'Loan approved successfully.',
        'monthly_installment': float(monthly_installment)
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def view_loan(request, loan_id):
    """
    View details of a specific loan
    """
    loan = get_object_or_404(Loan, loan_id=loan_id)
    
    response_data = {
        'loan_id': loan.loan_id,
        'customer': {
            'id': loan.customer.customer_id,
            'first_name': loan.customer.first_name,
            'last_name': loan.customer.last_name,
            'phone_number': loan.customer.phone_number,
            'age': loan.customer.age
        },
        'loan_amount': float(loan.loan_amount),
        'interest_rate': float(loan.interest_rate),
        'monthly_installment': float(loan.monthly_repayment),
        'tenure': loan.tenure
    }
    
    return Response(response_data, status=status.HTTP_200_OK)


@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    """
    View all current loans for a customer
    """
    customer = get_object_or_404(Customer, customer_id=customer_id)
    
    # Get current loans (not yet ended)
    current_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=date.today()
    )
    
    loans_data = []
    for loan in current_loans:
        loans_data.append({
            'loan_id': loan.loan_id,
            'loan_amount': float(loan.loan_amount),
            'interest_rate': float(loan.interest_rate),
            'monthly_installment': float(loan.monthly_repayment),
            'repayments_left': loan.repayments_left
        })
    
    return Response(loans_data, status=status.HTTP_200_OK)
