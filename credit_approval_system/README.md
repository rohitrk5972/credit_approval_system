# Credit Approval System

A Django-based credit approval system that evaluates loan applications based on historical data and calculates credit scores.

## Features

- Customer registration with automatic credit limit calculation
- Credit score calculation based on loan history
- Loan eligibility checking
- Loan creation and management
- Background data ingestion using Celery
- RESTful API endpoints
- PostgreSQL database
- Fully Dockerized

## Tech Stack

- **Backend**: Django 4.2+ with Django REST Framework
- **Database**: PostgreSQL 15
- **Task Queue**: Celery with Redis
- **Containerization**: Docker & Docker Compose

## Project Structure

```
credit_approval_system/
├── credit_system/          # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   ├── wsgi.py
│   └── asgi.py
├── loans/                  # Main application
│   ├── models.py          # Customer and Loan models
│   ├── views.py           # API endpoints
│   ├── serializers.py     # DRF serializers
│   ├── utils.py           # Credit score calculation utilities
│   ├── tasks.py           # Celery background tasks
│   ├── urls.py            # URL routing
│   └── management/
│       └── commands/
│           └── ingest_data.py  # Data ingestion command
├── data/                   # Data files directory
│   ├── customer_data.xlsx
│   └── loan_data.xlsx
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Setup Instructions

### Prerequisites

- Docker
- Docker Compose

### Installation

1. **Clone the repository** (or extract the files)

2. **Place the data files**
   
   Copy `customer_data.xlsx` and `loan_data.xlsx` to the `data/` directory:
   ```bash
   mkdir -p data
   cp /path/to/customer_data.xlsx data/
   cp /path/to/loan_data.xlsx data/
   ```

3. **Build and start the containers**
   
   ```bash
   docker-compose up --build
   ```

   This will start:
   - PostgreSQL database (port 5432)
   - Redis server (port 6379)
   - Django web server (port 8000)
   - Celery worker

4. **Run migrations** (in a new terminal)
   
   ```bash
   docker-compose exec web python manage.py migrate
   ```

5. **Create a superuser** (optional, for admin access)
   
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

6. **Ingest initial data**
   
   ```bash
   docker-compose exec web python manage.py ingest_data
   ```

   Or for async ingestion:
   ```bash
   docker-compose exec web python manage.py ingest_data --async
   ```

## API Endpoints

### 1. Register Customer

**Endpoint**: `POST /register`

**Request Body**:
```json
{
    "first_name": "John",
    "last_name": "Doe",
    "age": 30,
    "monthly_income": 50000,
    "phone_number": 9876543210
}
```

**Response**:
```json
{
    "customer_id": 1,
    "name": "John Doe",
    "age": 30,
    "monthly_income": 50000,
    "approved_limit": 1800000,
    "phone_number": 9876543210
}
```

### 2. Check Loan Eligibility

**Endpoint**: `POST /check-eligibility`

**Request Body**:
```json
{
    "customer_id": 1,
    "loan_amount": 200000,
    "interest_rate": 10.5,
    "tenure": 12
}
```

**Response**:
```json
{
    "customer_id": 1,
    "approval": true,
    "interest_rate": 10.5,
    "corrected_interest_rate": 10.5,
    "tenure": 12,
    "monthly_installment": 17551.25
}
```

### 3. Create Loan

**Endpoint**: `POST /create-loan`

**Request Body**:
```json
{
    "customer_id": 1,
    "loan_amount": 200000,
    "interest_rate": 10.5,
    "tenure": 12
}
```

**Response**:
```json
{
    "loan_id": 1,
    "customer_id": 1,
    "loan_approved": true,
    "message": "Loan approved successfully.",
    "monthly_installment": 17551.25
}
```

### 4. View Loan Details

**Endpoint**: `GET /view-loan/<loan_id>`

**Response**:
```json
{
    "loan_id": 1,
    "customer": {
        "id": 1,
        "first_name": "John",
        "last_name": "Doe",
        "phone_number": 9876543210,
        "age": 30
    },
    "loan_amount": 200000,
    "interest_rate": 10.5,
    "monthly_installment": 17551.25,
    "tenure": 12
}
```

### 5. View Customer Loans

**Endpoint**: `GET /view-loans/<customer_id>`

**Response**:
```json
[
    {
        "loan_id": 1,
        "loan_amount": 200000,
        "interest_rate": 10.5,
        "monthly_installment": 17551.25,
        "repayments_left": 12
    }
]
```

## Credit Score Calculation

The credit score (0-100) is calculated based on:

1. **Past Loans Paid on Time** (40 points): Ratio of EMIs paid on time
2. **Number of Loans** (20 points): Fewer loans = higher score
3. **Loan Activity in Current Year** (20 points): Less activity = higher score
4. **Loan Approved Volume** (20 points): Lower utilization of approved limit = higher score
5. **Special Rule**: If current loans > approved limit, credit score = 0

## Loan Approval Rules

- **Credit Score > 50**: Approve loan at any interest rate
- **50 > Credit Score > 30**: Approve with interest rate > 12%
- **30 > Credit Score > 10**: Approve with interest rate > 16%
- **Credit Score < 10**: Don't approve
- **Additional Rule**: If sum of current EMIs > 50% of monthly salary, don't approve

## Testing the API

You can test the API using curl, Postman, or any HTTP client:

```bash
# Register a customer
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Alice",
    "last_name": "Smith",
    "age": 28,
    "monthly_income": 60000,
    "phone_number": 9876543210
  }'

# Check eligibility
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 100000,
    "interest_rate": 8.5,
    "tenure": 6
  }'

# Create loan
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 100000,
    "interest_rate": 8.5,
    "tenure": 6
  }'

# View loan
curl http://localhost:8000/view-loan/1

# View customer loans
curl http://localhost:8000/view-loans/1
```

## Stopping the Application

```bash
docker-compose down
```

To remove volumes as well:
```bash
docker-compose down -v
```

## Development

To view logs:
```bash
docker-compose logs -f web
docker-compose logs -f celery
```

To access Django shell:
```bash
docker-compose exec web python manage.py shell
```

To access database:
```bash
docker-compose exec db psql -U credit_user -d credit_db
```

## Admin Interface

Access the Django admin at: `http://localhost:8000/admin`

Login with the superuser credentials you created.

## Notes

- The application uses compound interest for EMI calculation
- Approved limit is calculated as: 36 × monthly_salary (rounded to nearest lakh)
- All monetary values are stored as Decimal for precision
- Background tasks are handled by Celery for data ingestion
- The system maintains referential integrity between customers and loans

## Troubleshooting

If you encounter any issues:

1. Ensure Docker and Docker Compose are properly installed
2. Check if ports 5432, 6379, and 8000 are available
3. Verify data files are in the `data/` directory
4. Check logs using `docker-compose logs`
5. Ensure migrations are run: `docker-compose exec web python manage.py migrate`

## License

This project is for educational/assignment purposes.
