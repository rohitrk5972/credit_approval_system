# Testing Guide

This document provides comprehensive testing scenarios for the Credit Approval System.

## Prerequisites

Ensure the application is running:
```bash
docker-compose up -d
```

## Test Scenarios

### Scenario 1: New Customer Registration

**Objective**: Register a new customer and verify credit limit calculation

**Test Case 1.1**: Standard Registration
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Alice",
    "last_name": "Smith",
    "age": 30,
    "monthly_income": 50000,
    "phone_number": 9876543210
  }'
```

**Expected Result**:
- Status: 201 Created
- approved_limit = 36 × 50,000 = 1,800,000 (rounded to nearest lakh)

**Test Case 1.2**: High Income Customer
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Bob",
    "last_name": "Johnson",
    "age": 45,
    "monthly_income": 150000,
    "phone_number": 9876543211
  }'
```

**Expected Result**:
- approved_limit = 36 × 150,000 = 5,400,000

**Test Case 1.3**: Invalid Data
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Charlie",
    "last_name": "Brown",
    "age": 16,
    "monthly_income": 30000,
    "phone_number": 9876543212
  }'
```

**Expected Result**:
- Status: 400 Bad Request
- Error: Age validation failure (minimum age is 18)

---

### Scenario 2: Loan Eligibility Checks

**Test Case 2.1**: High Credit Score Customer (>50)
```bash
# First, check eligibility for customer with ID 1 (from ingested data)
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 200000,
    "interest_rate": 8.0,
    "tenure": 12
  }'
```

**Expected Result**:
- approval: true
- corrected_interest_rate: 8.0 (no correction needed for high credit score)

**Test Case 2.2**: Medium Credit Score (30-50)
```bash
# Find a customer with medium credit score
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 50,
    "loan_amount": 100000,
    "interest_rate": 10.0,
    "tenure": 6
  }'
```

**Expected Result**:
- If credit score is between 30-50:
  - approval: true
  - corrected_interest_rate: 12.0 (minimum for this slab)

**Test Case 2.3**: Low Interest Rate Request
```bash
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 300000,
    "interest_rate": 5.0,
    "tenure": 24
  }'
```

**Expected Result**:
- Interest rate may be corrected based on credit score
- System should return corrected_interest_rate

**Test Case 2.4**: Non-existent Customer
```bash
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 99999,
    "loan_amount": 100000,
    "interest_rate": 10.0,
    "tenure": 12
  }'
```

**Expected Result**:
- Status: 404 Not Found
- Error: Customer not found

---

### Scenario 3: Loan Creation

**Test Case 3.1**: Successful Loan Creation
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10.0,
    "tenure": 24
  }'
```

**Expected Result**:
- Status: 201 Created
- loan_approved: true
- loan_id: (new loan ID)
- monthly_installment: calculated EMI value

**Test Case 3.2**: Loan Exceeding EMI Limit
```bash
# Create multiple loans to exceed 50% EMI limit
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 5000000,
    "interest_rate": 15.0,
    "tenure": 12
  }'
```

**Expected Result**:
- loan_approved: false
- message: "Current EMIs exceed 50% of monthly salary" or similar

**Test Case 3.3**: Low Credit Score Rejection
```bash
# Try to create loan for customer with very low credit score
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 100,
    "loan_amount": 100000,
    "interest_rate": 8.0,
    "tenure": 12
  }'
```

**Expected Result** (if customer has credit score < 10):
- loan_approved: false
- message: "Credit score too low"

---

### Scenario 4: View Loan Details

**Test Case 4.1**: View Specific Loan
```bash
curl http://localhost:8000/view-loan/1
```

**Expected Result**:
- Status: 200 OK
- Complete loan details with customer information

**Test Case 4.2**: View Non-existent Loan
```bash
curl http://localhost:8000/view-loan/99999
```

**Expected Result**:
- Status: 404 Not Found

---

### Scenario 5: View Customer Loans

**Test Case 5.1**: View Active Loans
```bash
curl http://localhost:8000/view-loans/1
```

**Expected Result**:
- Status: 200 OK
- Array of all current (active) loans for the customer
- Each loan includes repayments_left

**Test Case 5.2**: Customer with No Active Loans
```bash
# Find a customer with no active loans
curl http://localhost:8000/view-loans/200
```

**Expected Result**:
- Status: 200 OK
- Empty array: []

**Test Case 5.3**: Non-existent Customer
```bash
curl http://localhost:8000/view-loans/99999
```

**Expected Result**:
- Status: 404 Not Found

---

### Scenario 6: Credit Score Calculation

**Objective**: Verify credit score calculation logic

**Test Case 6.1**: New Customer
- Expected credit score: 50 (default)

**Test Case 6.2**: Customer with Perfect Payment History
- All EMIs paid on time
- Expected: High credit score (>70)

**Test Case 6.3**: Customer Exceeding Approved Limit
- Sum of current loans > approved limit
- Expected: Credit score = 0

**Test Case 6.4**: Customer with Many Active Loans
- Multiple active loans in current year
- Expected: Lower credit score due to activity penalty

---

### Scenario 7: Interest Rate Correction

**Test Scenarios**:

1. **Credit Score > 50, Low Interest Rate**
   - Input: interest_rate = 5.0
   - Expected: No correction (any rate accepted)

2. **Credit Score 30-50, Low Interest Rate**
   - Input: interest_rate = 8.0
   - Expected: corrected_interest_rate = 12.0

3. **Credit Score 10-30, Low Interest Rate**
   - Input: interest_rate = 10.0
   - Expected: corrected_interest_rate = 16.0

4. **Credit Score < 10**
   - Expected: Loan not approved

---

### Scenario 8: EMI Calculation

**Objective**: Verify compound interest EMI calculation

**Test Case 8.1**: Standard Calculation
- Loan Amount: 100,000
- Interest Rate: 12% per annum
- Tenure: 12 months

**Expected EMI** ≈ 8,884.88

**Formula Verification**:
```
P = 100,000
r = 12 / 12 / 100 = 0.01 (monthly rate)
n = 12
EMI = P × r × (1 + r)^n / [(1 + r)^n - 1]
```

**Test Case 8.2**: Zero Interest Rate
- Loan Amount: 120,000
- Interest Rate: 0%
- Tenure: 12 months

**Expected EMI**: 120,000 / 12 = 10,000

---

### Scenario 9: Edge Cases

**Test Case 9.1**: Maximum Loan Amount
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 10000000,
    "interest_rate": 10.0,
    "tenure": 60
  }'
```

**Test Case 9.2**: Minimum Loan Amount
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 1000,
    "interest_rate": 10.0,
    "tenure": 3
  }'
```

**Test Case 9.3**: Long Tenure
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 8.5,
    "tenure": 240
  }'
```

---

## Automated Testing Script

Use the provided test script:
```bash
./test_api.sh
```

Or create your own test suite using the examples above.

---

## Performance Testing

### Load Testing with Apache Bench

```bash
# Test register endpoint
ab -n 100 -c 10 -p register_payload.json -T application/json \
  http://localhost:8000/register

# Test check-eligibility endpoint
ab -n 100 -c 10 -p eligibility_payload.json -T application/json \
  http://localhost:8000/check-eligibility
```

### Expected Response Times

- Register: < 100ms
- Check Eligibility: < 150ms (includes credit score calculation)
- Create Loan: < 200ms
- View Loan: < 50ms
- View Loans: < 100ms

---

## Validation Checks

### Data Integrity

1. **Customer Approved Limit**:
   ```sql
   SELECT customer_id, monthly_salary, approved_limit,
          (monthly_salary * 36) as expected_limit
   FROM customers
   WHERE approved_limit != ROUND((monthly_salary * 36) / 100000) * 100000;
   ```

2. **Loan Tenure Consistency**:
   ```sql
   SELECT loan_id, tenure, emis_paid_on_time
   FROM loans
   WHERE emis_paid_on_time > tenure;
   ```

3. **Current Debt Accuracy**:
   ```sql
   SELECT c.customer_id, c.current_debt,
          SUM(l.loan_amount) as actual_debt
   FROM customers c
   LEFT JOIN loans l ON c.customer_id = l.customer_id
   WHERE l.end_date >= CURRENT_DATE
   GROUP BY c.customer_id
   HAVING c.current_debt != COALESCE(SUM(l.loan_amount), 0);
   ```

---

## Debugging Tips

1. **Check Application Logs**:
   ```bash
   docker-compose logs -f web
   ```

2. **Check Celery Worker Logs**:
   ```bash
   docker-compose logs -f celery
   ```

3. **Access Django Shell**:
   ```bash
   docker-compose exec web python manage.py shell
   ```

4. **Query Database Directly**:
   ```bash
   docker-compose exec db psql -U credit_user -d credit_db
   ```

5. **Check Credit Score for a Customer**:
   ```python
   from loans.models import Customer
   from loans.utils import calculate_credit_score
   
   customer = Customer.objects.get(customer_id=1)
   score = calculate_credit_score(customer)
   print(f"Credit Score: {score}")
   ```

---

## Test Data Analysis

After running tests, analyze the results:

```bash
# Count total customers
docker-compose exec db psql -U credit_user -d credit_db \
  -c "SELECT COUNT(*) FROM customers;"

# Count total loans
docker-compose exec db psql -U credit_user -d credit_db \
  -c "SELECT COUNT(*) FROM loans;"

# Average credit limit
docker-compose exec db psql -U credit_user -d credit_db \
  -c "SELECT AVG(approved_limit) FROM customers;"

# Loan approval rate (if tracking)
docker-compose exec db psql -U credit_user -d credit_db \
  -c "SELECT 
        SUM(CASE WHEN end_date >= CURRENT_DATE THEN 1 ELSE 0 END) as active_loans,
        COUNT(*) as total_loans
      FROM loans;"
```

---

## Success Criteria

- ✅ All endpoints return appropriate status codes
- ✅ Data validation works correctly
- ✅ Credit score calculation is accurate
- ✅ EMI calculation matches formula
- ✅ Interest rate correction follows rules
- ✅ Loan approval logic is correct
- ✅ No database integrity violations
- ✅ Response times are within limits
- ✅ Error handling is graceful

---

## Reporting Issues

When reporting issues, include:
1. API endpoint and method
2. Request payload
3. Expected response
4. Actual response
5. Application logs
6. Database state (if relevant)
