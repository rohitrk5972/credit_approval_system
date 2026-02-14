#!/bin/bash

# API Testing Script for Credit Approval System

BASE_URL="http://localhost:8000"

echo "========================================="
echo "Credit Approval System API Tests"
echo "========================================="
echo ""

echo "Test 1: Register a new customer"
echo "--------------------------------"
curl -X POST $BASE_URL/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Test",
    "last_name": "User",
    "age": 30,
    "monthly_income": 75000,
    "phone_number": 9999999999
  }' \
  -s | python3 -m json.tool

echo ""
echo ""

echo "Test 2: Check eligibility for customer ID 1"
echo "-------------------------------------------"
curl -X POST $BASE_URL/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10.0,
    "tenure": 24
  }' \
  -s | python3 -m json.tool

echo ""
echo ""

echo "Test 3: Create a loan for customer ID 1"
echo "---------------------------------------"
curl -X POST $BASE_URL/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10.0,
    "tenure": 24
  }' \
  -s | python3 -m json.tool

echo ""
echo ""

echo "Test 4: View loan details for loan ID 1"
echo "---------------------------------------"
curl -X GET $BASE_URL/view-loan/1 \
  -s | python3 -m json.tool

echo ""
echo ""

echo "Test 5: View all loans for customer ID 1"
echo "----------------------------------------"
curl -X GET $BASE_URL/view-loans/1 \
  -s | python3 -m json.tool

echo ""
echo ""
echo "========================================="
echo "Tests Complete!"
echo "========================================="
