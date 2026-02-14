from django.core.management.base import BaseCommand
from loans.tasks import ingest_customer_data, ingest_loan_data
import os


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--customer-file',
            type=str,
            default='/app/data/customer_data.xlsx',
            help='Path to customer data Excel file'
        )
        parser.add_argument(
            '--loan-file',
            type=str,
            default='/app/data/loan_data.xlsx',
            help='Path to loan data Excel file'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            help='Run ingestion asynchronously using Celery'
        )

    def handle(self, *args, **options):
        customer_file = options['customer_file']
        loan_file = options['loan_file']
        use_async = options['async']

        # Check if files exist
        if not os.path.exists(customer_file):
            self.stdout.write(
                self.style.ERROR(f'Customer file not found: {customer_file}')
            )
            return

        if not os.path.exists(loan_file):
            self.stdout.write(
                self.style.ERROR(f'Loan file not found: {loan_file}')
            )
            return

        if use_async:
            # Run asynchronously using Celery
            self.stdout.write('Starting asynchronous data ingestion...')
            customer_task = ingest_customer_data.delay(customer_file)
            self.stdout.write(
                self.style.SUCCESS(f'Customer data ingestion task started: {customer_task.id}')
            )
            
            loan_task = ingest_loan_data.delay(loan_file)
            self.stdout.write(
                self.style.SUCCESS(f'Loan data ingestion task started: {loan_task.id}')
            )
        else:
            # Run synchronously
            self.stdout.write('Starting customer data ingestion...')
            customer_result = ingest_customer_data(customer_file)
            self.stdout.write(
                self.style.SUCCESS(f'Customer data ingestion completed: {customer_result}')
            )

            self.stdout.write('Starting loan data ingestion...')
            loan_result = ingest_loan_data(loan_file)
            self.stdout.write(
                self.style.SUCCESS(f'Loan data ingestion completed: {loan_result}')
            )

        self.stdout.write(
            self.style.SUCCESS('Data ingestion process initiated successfully!')
        )
