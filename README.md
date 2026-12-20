# Shaadi Seating Solver

### Intelligent Wedding Guest Management & Seating Optimization Platform

<p align="center">
  <a href="https://aws-winter-hacks.amplify.app/">
    <strong>Live Application →</strong>
  </a>
</p>

Shaadi Seating Solver is a web-based wedding planning platform designed to simplify guest management and automate seating arrangements. It helps wedding organizers create optimized seating plans while considering guest preferences, family relationships, accessibility requirements and table constraints.

Built as part of **Amazon AWS Winter Hacks**, the project combines a React-based interface, a Python seating allocation engine, AWS cloud services and MongoDB Atlas to provide a practical solution for managing complex wedding seating arrangements.

---

## 1. Problem Statement

Organizing seating arrangements for a wedding can become challenging, particularly when managing a large number of guests with different requirements.

Traditional manual seating arrangements involve several difficulties:

- Keeping family members seated together.
- Accommodating elderly guests in quieter areas.
- Ensuring wheelchair accessibility.
- Avoiding draft-prone seating locations for guests who require it.
- Separating guests who should not be seated together.
- Respecting table capacities.
- Handling last-minute RSVP changes without rebuilding the entire seating plan.

These requirements make manual seating allocation time-consuming and prone to errors.

## 2. Our Solution

Shaadi Seating Solver provides a centralized platform where wedding organizers can manage guests, configure tables and generate seating arrangements automatically.

The platform uses a constraint-aware seating allocation algorithm to assign guests to suitable tables while prioritizing hard seating restrictions and optimizing softer preferences such as family grouping and quieter seating for elderly guests.

Organizers can also manually adjust seating arrangements, regenerate plans after guest changes and export the final seating plan.

## 3. Key Features

### Guest Management

- Add, update and delete wedding guests.
- Maintain guest information and family associations.
- Record individual seating preferences and accessibility requirements.
- Manage guest separation restrictions.

### Table Configuration

- Create and configure tables.
- Specify table capacity.
- Define table zones such as quiet, normal and drafty.
- Configure wheelchair-accessible seating spaces.

### Intelligent Seating Allocation

- Automatically allocate guests to suitable tables.
- Respect table capacity restrictions.
- Account for wheelchair accessibility.
- Prevent prohibited guest combinations.
- Avoid assigning draft-sensitive guests to drafty zones.
- Prioritize family grouping and elderly guests' quiet seating preferences.

### Manual Seating Adjustments

- Drag and drop guests between tables.
- Use an alternative selection-based reassignment option.
- Validate manual changes against seating constraints.
- Preserve previous valid seating arrangements when an operation fails.

### Late RSVP Management

- Add or remove guests after an initial seating plan is generated.
- Regenerate seating arrangements using updated guest information.
- Maintain previous valid seating plans for reference.

### Export Functionality

- Export seating arrangements as CSV files.
- Generate printable PDF seating plans.
- Include table-wise guest information and unassigned guests where applicable.

### Authentication and Data Persistence

- User authentication through Amazon Cognito.
- Persistent wedding, guest, table and seating-plan information using MongoDB Atlas.
- Wedding-scoped data management.

---

## 4. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React.js, Vite, JavaScript |
| Styling | CSS |
| Backend | Python |
| Database | MongoDB Atlas |
| Database Driver | PyMongo |
| Authentication | Amazon Cognito |
| Cloud Hosting | AWS Amplify |
| Serverless Compute | AWS Lambda |
| API Management | Amazon API Gateway |
| Workflow Orchestration | AWS Step Functions |
| Monitoring | Amazon CloudWatch |
| Version Control | Git and GitHub |

---

## 5. System Architecture

The application follows a serverless cloud architecture.

**High-level workflow:**

```text
                 USER
                   |
                   v
          React + Vite Frontend
             (AWS Amplify)
                   |
                   v
          Amazon Cognito
          User Authentication
                   |
                   v
             API Gateway
                   |
          +--------+---------+
          |                  |
          v                  v
      API Lambda       Step Functions
          |                  |
          |                  v
          |            Allocator Lambda
          |                  |
          +--------+---------+
                   |
                   v
              MongoDB Atlas
                   |
          Persistent Application
                  Data
```

### Workflow Explanation

1. Users access the application through the AWS Amplify-hosted frontend.
2. Amazon Cognito handles user authentication.
3. Authenticated requests are sent to the backend through API Gateway.
4. API Lambda handles application operations, including guest and table management.
5. Seating allocation requests are processed through the AWS workflow and allocator Lambda.
6. The Python allocation engine generates seating assignments based on guest preferences and table constraints.
7. MongoDB Atlas stores guest information, table configurations, wedding details and seating-plan versions.
8. The frontend displays the updated seating arrangement and provides export options.

---

## 6. Seating Allocation Logic

The allocation engine uses a constraint-aware greedy approach to assign guests to tables.

### Hard Constraints

These conditions must be satisfied:

- Table capacity must not be exceeded.
- Wheelchair requirements must be respected.
- Guests with draft restrictions cannot be assigned to drafty tables.
- Guests who must be separated cannot share a table.
- A guest cannot be assigned more than once.

### Soft Preferences

These preferences are considered while selecting suitable tables:

- Keeping family members together wherever possible.
- Prioritizing quiet seating for elderly guests.
- Encouraging compatible family grouping within available table capacities.

The algorithm prioritizes hard constraints and then evaluates suitable table assignments using preference-based scoring.

If a valid arrangement cannot be found by the current allocation heuristic, the application reports the unassigned guests and relevant constraint violations.

---

## 7. Database Design

MongoDB Atlas is used for persistent storage.

The application uses the following primary collections:

| Collection | Purpose |
|---|---|
| `weddings` | Stores wedding information |
| `guests` | Stores guest profiles and seating preferences |
| `tables` | Stores table configurations |
| `seating_plans` | Stores generated and manually updated seating arrangements |

### Guest Document

Example:

```json
{
  "id": "G001",
  "name": "Aarav Sharma",
  "familyId": "F001",
  "isElderly": true,
  "wheelchairRequired": false,
  "avoidDraft": true,
  "mustSeparateFrom": ["G015"],
  "weddingId": "W001"
}
```

### Table Document

```json
{
  "id": "T01",
  "capacity": 8,
  "zone": "quiet",
  "wheelchairSpaces": 1,
  "weddingId": "W001"
}
```

### Seating Plan Document

A seating-plan record maintains information such as:

- Wedding association.
- Allocation status.
- Table-wise guest assignments.
- Unassigned guests.
- Constraint violations.
- Creation timestamp.

Previous valid plans are retained so that failed allocation or reassignment operations do not overwrite the last valid arrangement.

---

## 8. Project Structure

The repository is organized into frontend, backend, infrastructure and documentation modules.

```text
Shaadi-Seating-Solver/
│
├── frontend/
│   ├── src/
│   │   ├── features/
│   │   │   ├── guests/
│   │   │   ├── tables/
│   │   │   └── seating/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── index.css
│   ├── package.json
│   └── .env.example
│
├── backend/
│   ├── allocator/
│   ├── api/
│   ├── database/
│   ├── models/
│   ├── validators/
│   ├── tests/
│   └── requirements.txt
│
├── docs/
│   ├── api-contract.md
│   └── backend-integration.md
│
├── lambda-package/
│
└── README.md
```

*Note: This is a simplified overview of the project structure. Refer to the repository for the complete implementation.*

---

## 9. Running the Project Locally

### Prerequisites

- Node.js and npm.
- Python 3.13 or a compatible configured Python version.
- MongoDB Atlas account.
- AWS Cognito configuration.
- Required AWS backend resources and API endpoint.

### Step 1: Clone the repository

```bash
git clone https://github.com/gari-25/aws-winter-hacks.git
cd aws-winter-hacks
```

### Step 2: Set up the backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file inside the backend directory:

```env
MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=your_database_name
```

Add any additional backend environment variables required by the deployment configuration.

### Step 3: Set up the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file:

```env
VITE_API_URL=your_api_gateway_endpoint
VITE_AWS_REGION=your_aws_region
VITE_COGNITO_USER_POOL_ID=your_cognito_user_pool_id
VITE_COGNITO_CLIENT_ID=your_cognito_app_client_id
```

Use the actual environment variable names configured in the application.

### Step 4: Start the frontend

```bash
npm run dev
```

Open the local URL provided by Vite, usually:

```text
http://localhost:5173
```

The backend runs through the configured AWS Lambda and API Gateway deployment unless a separate local backend execution setup is configured.

---

## 10. Environment Variables

The application uses environment variables to configure MongoDB connectivity, AWS services and frontend API communication.

### Backend Configuration

| Variable | Description |
|---|---|
| `MONGODB_URI` | MongoDB Atlas connection string |
| `MONGODB_DATABASE` | Application database name |

### Frontend Configuration

| Variable | Description |
|---|---|
| `VITE_API_URL` | Deployed backend API endpoint |
| `VITE_AWS_REGION` | AWS deployment region |
| `VITE_COGNITO_USER_POOL_ID` | Amazon Cognito User Pool identifier |
| `VITE_COGNITO_CLIENT_ID` | Cognito application client identifier |

**Security Notes:**

- Never commit actual `.env` files to GitHub.
- Never expose MongoDB connection strings, database passwords or AWS secret access keys.
- Frontend variables prefixed with `VITE_` are included in the browser build and must contain only public configuration.
- Store production database credentials securely using AWS Secrets Manager or an appropriate secure environment configuration.
- Ensure sensitive files are included in `.gitignore`.

---

## 11. API Overview

The backend exposes wedding-scoped operations for managing application data.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/allocate` | Generate seating allocation |
| GET | `/weddings/{weddingId}/guests` | Retrieve wedding guests |
| POST | `/weddings/{weddingId}/guests` | Add or update a guest |
| POST | `/weddings/{weddingId}/guests/delete` | Delete a guest |
| GET | `/weddings/{weddingId}/tables` | Retrieve table configurations |
| GET | `/weddings/{weddingId}/seating-plans/latest` | Retrieve latest seating plan |
| GET | `/weddings/{weddingId}/seating-plans/latest-valid` | Retrieve latest valid seating plan |

Additional operations support manual guest reassignment.

Protected endpoints should be accessed using the configured authentication mechanism.

---

## 12. Testing and Verification

The project includes backend unit tests covering:

- Guest and table validation.
- Seating allocation constraints.
- MongoDB repository operations.
- Guest management API operations.
- Manual seating reassignment.
- Error handling.
- Persistence and seating-plan preservation.

Run the backend tests:

```bash
python -m unittest discover -s backend/tests -v
```

Build the frontend:

```bash
cd frontend
npm run build
```

A live MongoDB Atlas integration test is also available and requires valid database credentials and network access.

---

## 13. Security Considerations

- Authentication is managed through Amazon Cognito.
- Database credentials are maintained through secure environment configuration and should never be committed to version control.
- MongoDB Atlas provides persistent data storage.
- API requests should be protected through the configured authentication authorizer.
- Backend operations should enforce wedding ownership and prevent unauthorized access to another user's data.
- Sensitive credentials and authentication tokens must not be exposed in frontend source code or application logs.

---

## 14. Team Contributions

This project was developed collaboratively by a team of four members.

| Team Member | Responsibilities |
|---|---|
| Member 1 | Backend development, seating allocation algorithm, database integration, validation and application integration |
| Member 2 | Guest management frontend and guest-related interactions |
| Member 3 | Table configuration, seating chart UI and manual seating interactions |
| Member 4 | AWS infrastructure, Lambda deployment, API Gateway, Step Functions, Cognito authentication and Amplify hosting |

All modules were integrated to deliver the final deployed application.

---

## 15. Future Scope

Potential improvements include:

- Advanced seating optimization using more sophisticated optimization algorithms.
- Real-time collaborative wedding planning.
- Multiple seating-plan versions and comparison.
- Guest invitation and RSVP management.
- QR-based guest check-in.
- Advanced analytics and seating statistics.
- Improved accessibility and multilingual support.

---

## 16. Live Application

**Shaadi Seating Solver:**  
[https://aws-winter-hacks.amplify.app/](https://aws-winter-hacks.amplify.app/)

---

## 17. Acknowledgements

Developed as part of **Amazon AWS Winter Hacks**.

Built with the goal of simplifying wedding organization through intelligent seating allocation, constraint-aware automation and cloud-based application development.

---

<p align="center">
  <strong>Shaadi Seating Solver</strong><br/>
  Making every seat part of the celebration.
</p>