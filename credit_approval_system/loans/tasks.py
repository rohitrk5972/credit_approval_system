from celery import shared_task
import pandas as pd
from datetime import datetime
from decimal import Decimal
from .models import Customer, Loan
import logging

logger = logging.getLogger(__name__)


@shared_task
def ingest_customer_data(file_path):
    """
    Background task to ingest customer data from Excel file
    """
    try:
        logger.info(f"Starting customer data ingestion from {file_path}")
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        customers_created = 0
        customers_updated = 0
        
        for _, row in df.iterrows():
            customer_id = row['Customer ID']
            
            # Check if customer already exists
            customer, created = Customer.objects.update_or_create(
                customer_id=customer_id,
                defaults={
                    'first_name': row['First Name'],
                    'last_name': row['Last Name'],
                    'age': row['Age'],
                    'phone_number': row['Phone Number'],
                    'monthly_salary': Decimal(str(row['Monthly Salary'])),
                    'approved_limit': Decimal(str(row['Approved Limit'])),
                    'current_debt': Decimal('0')
                }
            )
            
            if created:
                customers_created += 1
            else:
                customers_updated += 1
        
        logger.info(f"Customer data ingestion completed. Created: {customers_created}, Updated: {customers_updated}")
        return {
            'status': 'success',
            'customers_created': customers_created,
            'customers_updated': customers_updated
        }
    
    except Exception as e:
        logger.error(f"Error ingesting customer data: {str(e)}")
        return {
            'status': 'error',
            'message': str(e)
        }


@shared_task
def ingest_loan_data(file_path):
    """
    Background task to ingest loan data from Excel file
    """
    try:
        logger.info(f"Starting loan data ingestion from {file_path}")
        
        # Read Excel file
        df = pd.read_excel(file_path)
        
        loans_created = 0
        loans_updated = 0
        loans_skipped = 0
        
        for _, row in df.iterrows():
            try:
                customer_id = row['Customer ID']
                loan_id = row['Loan ID']
                
                # Get customer
                try:
                    customer = Customer.objects.get(customer_id=customer_id)
                except Customer.DoesNotExist:
                    logger.warning(f"Customer {customer_id} not found for loan {loan_id}")
                    loans_skipped += 1
                    continue
                
                # Parse dates
                start_date = pd.to_datetime(row['Date of Approval']).date()
                end_date = pd.to_datetime(row['End Date']).date()
                
                # Create or update loan
                loan, created = Loan.objects.update_or_create(
                    loan_id=loan_id,
                    defaults={
                        'customer': customer,
                        'loan_amount': Decimal(str(row['Loan Amount'])),
                        'tenure': int(row['Tenure']),
                        'interest_rate': Decimal(str(row['Interest Rate'])),
                        'monthly_repayment': Decimal(str(row['Monthly payment'])),
                        'emis_paid_on_time': int(row['EMIs paid on Time']),
                        'start_date': start_date,
                        'end_date': end_date
                    }
                )
                
                if created:
                    loans_created += 1
                else:
                    loans_updated += 1
                    
            except Exception as e:
                logger.error(f"Error processing loan record: {str(e)}")
                loans_skipped += 1
                continue
        
        logger.info(f"Loan data ingestion completed. Created: {loans_created}, Updated: {loans_updated}, Skipped: {loans_skipped}")
        
        # Update current debt for all customers
        update_customer_debt.delay()
        
        return {
            'status': 'success',
            'loans_created': loans_created,
            'loans_updated': loans_updated,
            'loans_skipped': loans_skipped
        }
    
    except Exception as e:
        logger.error(f"Error ingesting loan data: {str(e)}")
        return {
            'status': 'error',
            'message': str(e)
        }


@shared_task
def update_customer_debt():
    """
    Update current debt for all customers based on active loans
    """
    try:
        logger.info("Updating customer debt")
        
        from datetime import date
        from django.db.models import Sum
        
        customers = Customer.objects.all()
        
        for customer in customers:
            # Calculate total debt from active loans
            active_loans = Loan.objects.filter(
                customer=customer,
                end_date__gte=date.today()
            )
            
            total_debt = active_loans.aggregate(
                total=Sum('loan_amount')
            )['total'] or Decimal('0')
            
            customer.current_debt = total_debt
            customer.save()
        
        logger.info("Customer debt update completed")
        return {'status': 'success'}
    
    except Exception as e:
        logger.error(f"Error updating customer debt: {str(e)}")
        return {
            'status': 'error',
            'message': str(e)
        }
