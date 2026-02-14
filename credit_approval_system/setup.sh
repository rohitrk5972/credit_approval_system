#!/bin/bash

# Credit Approval System Setup Script

echo "========================================="
echo "Credit Approval System Setup"
echo "========================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "ERROR: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create data directory if it doesn't exist
echo "Creating data directory..."
mkdir -p data

# Check for data files
if [ ! -f "data/customer_data.xlsx" ]; then
    echo "WARNING: customer_data.xlsx not found in data/ directory"
    echo "Please copy customer_data.xlsx to the data/ directory"
fi

if [ ! -f "data/loan_data.xlsx" ]; then
    echo "WARNING: loan_data.xlsx not found in data/ directory"
    echo "Please copy loan_data.xlsx to the data/ directory"
fi

echo ""
echo "Step 1: Building Docker containers..."
docker-compose build

echo ""
echo "Step 2: Starting services..."
docker-compose up -d

echo ""
echo "Waiting for database to be ready..."
sleep 10

echo ""
echo "Step 3: Running database migrations..."
docker-compose exec -T web python manage.py migrate

echo ""
echo "Step 4: Ingesting initial data..."
if [ -f "data/customer_data.xlsx" ] && [ -f "data/loan_data.xlsx" ]; then
    docker-compose exec -T web python manage.py ingest_data
else
    echo "Skipping data ingestion - data files not found"
fi

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "The application is now running at: http://localhost:8000"
echo ""
echo "Available API endpoints:"
echo "  POST   /register"
echo "  POST   /check-eligibility"
echo "  POST   /create-loan"
echo "  GET    /view-loan/<loan_id>"
echo "  GET    /view-loans/<customer_id>"
echo ""
echo "To create a superuser for admin access:"
echo "  docker-compose exec web python manage.py createsuperuser"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f"
echo ""
echo "To stop the application:"
echo "  docker-compose down"
echo ""
