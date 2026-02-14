# Quick Start Guide

## Getting Started in 3 Simple Steps

### Step 1: Ensure Data Files Are in Place

Make sure `customer_data.xlsx` and `loan_data.xlsx` are in the `data/` directory:

```bash
ls data/
# Should show: customer_data.xlsx  loan_data.xlsx
```

### Step 2: Run the Setup Script

```bash
./setup.sh
```

This will:
- Build Docker containers
- Start all services (PostgreSQL, Redis, Django, Celery)
- Run database migrations
- Ingest the initial data

### Step 3: Test the API

Once setup is complete, test the endpoints:

```bash
./test_api.sh
```

Or manually test with curl:

```bash
# Register a customer
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "age": 35,
    "monthly_income": 100000,
    "phone_number": 9876543210
  }'
```

## Alternative: Manual Setup

If you prefer manual setup:

```bash
# 1. Build and start containers
docker-compose up --build -d

# 2. Wait for services to be ready
sleep 10

# 3. Run migrations
docker-compose exec web python manage.py migrate

# 4. Ingest data
docker-compose exec web python manage.py ingest_data

# 5. (Optional) Create superuser
docker-compose exec web python manage.py createsuperuser
```

## Accessing the Application

- **API Base URL**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin
- **Database**: localhost:5432 (user: credit_user, password: credit_pass, db: credit_db)

## API Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Register a new customer |
| POST | `/check-eligibility` | Check loan eligibility |
| POST | `/create-loan` | Create a new loan |
| GET | `/view-loan/<loan_id>` | View specific loan details |
| GET | `/view-loans/<customer_id>` | View all customer loans |

## Example API Calls

### 1. Register Customer

```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Alice",
    "last_name": "Johnson",
    "age": 28,
    "monthly_income": 85000,
    "phone_number": 9123456789
  }'
```

**Expected Response:**
```json
{
    "customer_id": 301,
    "name": "Alice Johnson",
    "age": 28,
    "monthly_income": 85000,
    "approved_limit": 3000000,
    "phone_number": 9123456789
}
```

### 2. Check Eligibility

```bash
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 300000,
    "interest_rate": 8.5,
    "tenure": 12
  }'
```

**Expected Response:**
```json
{
    "customer_id": 1,
    "approval": true,
    "interest_rate": 8.5,
    "corrected_interest_rate": 8.5,
    "tenure": 12,
    "monthly_installment": 25847.45
}
```

### 3. Create Loan

```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 300000,
    "interest_rate": 8.5,
    "tenure": 12
  }'
```

**Expected Response:**
```json
{
    "loan_id": 783,
    "customer_id": 1,
    "loan_approved": true,
    "message": "Loan approved successfully.",
    "monthly_installment": 25847.45
}
```

### 4. View Loan

```bash
curl http://localhost:8000/view-loan/783
```

**Expected Response:**
```json
{
    "loan_id": 783,
    "customer": {
        "id": 1,
        "first_name": "Aaron",
        "last_name": "Anderson",
        "phone_number": 8523699989,
        "age": 47
    },
    "loan_amount": 300000.0,
    "interest_rate": 8.5,
    "monthly_installment": 25847.45,
    "tenure": 12
}
```

### 5. View Customer Loans

```bash
curl http://localhost:8000/view-loans/1
```

**Expected Response:**
```json
[
    {
        "loan_id": 783,
        "loan_amount": 300000.0,
        "interest_rate": 8.5,
        "monthly_installment": 25847.45,
        "repayments_left": 12
    }
]
```

## Viewing Logs

To monitor application logs:

```bash
# All services
docker-compose logs -f

# Just the web server
docker-compose logs -f web

# Just Celery worker
docker-compose logs -f celery
```

## Stopping the Application

```bash
# Stop services
docker-compose down

# Stop and remove volumes (including database)
docker-compose down -v
```

## Troubleshooting

### Port Already in Use

If you get a port conflict error:

```bash
# Check what's using port 8000
lsof -i :8000

# Or modify docker-compose.yml to use a different port
# Change "8000:8000" to "8080:8000" for example
```

### Data Not Loading

If the initial data isn't loading:

```bash
# Check if data files exist
ls -la data/

# Manually trigger ingestion
docker-compose exec web python manage.py ingest_data

# Check logs for errors
docker-compose logs web
```

### Database Connection Issues

```bash
# Restart all services
docker-compose restart

# Or rebuild from scratch
docker-compose down -v
docker-compose up --build -d
```

## Next Steps

1. Explore the Django admin panel at http://localhost:8000/admin
2. Review the credit score calculation logic in `loans/utils.py`
3. Check the API implementation in `loans/views.py`
4. Examine the data models in `loans/models.py`
5. Test different loan scenarios with varying credit scores

## Support

For issues or questions:
1. Check the logs: `docker-compose logs -f`
2. Review README.md for detailed documentation
3. Ensure all prerequisites are installed
4. Verify data files are in the correct location
