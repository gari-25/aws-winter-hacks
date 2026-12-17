
# System Architecture

## Frontend
React + Vite

Responsible for:
- Guest management
- Table configuration
- Seating visualization
- Sending allocation requests

## Backend
Python + AWS Lambda

Responsible for:
- Validating input
- Allocating guests to tables
- Enforcing seating constraints
- Returning seating results

## AWS Workflow

React Frontend
      |
      v
API Gateway
      |
      v
Workflow Starter Lambda
      |
      v
Step Functions
      |
      v
Input Validation Lambda
      |
      v
Seating Allocation Lambda
      |
      v
Constraint Validation Lambda
      |
      v
Seating Result

## Hosting
AWS Amplify hosts the frontend.
