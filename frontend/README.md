# Twiggy Genie – AI-Powered Food Ordering Assistant

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage carts, preview orders, and track food deliveries through natural-language conversations.

Built using **React, FastAPI, PostgreSQL, Gemini AI, and Model Context Protocol (MCP)**, Twiggy Genie provides personalized food recommendations while enforcing dietary preferences, allergy restrictions, and budget limits.

## Key Features

- **Conversational AI:** Interact with Genie using natural language.
- **Restaurant Discovery:** Search restaurants by name, cuisine, city, and preferences.
- **Smart Menu Filtering:** Filter dishes by dietary preference, price, and allergens.
- **Personalized Profiles:** Maintain user preferences, budget, delivery city, address, and allergies.
- **Cart Management:** Add, view, and clear cart items.
- **Order Preview:** Calculate subtotal, delivery fee, final amount, and estimated delivery time.
- **Secure Ordering:** Require an explicit confirmation before placing an order.
- **Order Tracking:** Track order status and manage eligible cancellations.
- **User Authentication:** JWT-based authentication and user-specific data isolation.
- **MCP Integration:** Connect the AI agent to backend commerce functionality through eight MCP tools.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Integration | Model Context Protocol (MCP) |
| Authentication | JWT |
| API Documentation | FastAPI Swagger UI |

## System Architecture

The application follows a layered architecture:

1. **Frontend Layer:** React-based chat interface and cart display.
2. **API Layer:** FastAPI handles authentication, profiles, and commerce requests.
3. **AI Agent Layer:** Gemini interprets user requests and selects appropriate tools.
4. **MCP Layer:** Exposes authenticated commerce tools through Streamable HTTP.
5. **Service Layer:** Handles restaurant searches, menu filtering, cart operations, and order processing.
6. **Database Layer:** PostgreSQL stores users, restaurants, dishes, carts, and orders.

## MCP Tools

Twiggy Genie provides eight MCP tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants using user requirements |
| `get_menu` | Retrieve filtered restaurant menus |
| `add_to_cart` | Add dishes to the user's cart |
| `view_cart` | View or clear cart contents |
| `preview_order` | Calculate order totals and delivery estimates |
| `place_order` | Place an order after valid confirmation |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel eligible orders |

## Security and Guardrails

Twiggy Genie implements several safety mechanisms:

- JWT authentication for protected operations.
- User-specific carts and orders.
- Dietary preference validation.
- Allergen filtering before recommending or adding dishes.
- Budget enforcement during food selection and order preview.
- Expiring order confirmation IDs.
- Duplicate order confirmation prevention.
- Explicit confirmation before order placement.
- Protection against unauthorized cross-user access.
- Restaurant descriptions are treated as untrusted data rather than instructions.

## Dataset

The project uses the provided challenge dataset containing:

- 120 restaurants.
- 3,000 dishes.
- 6 supported cities:
  - Bengaluru
  - Mumbai
  - Delhi
  - Hyderabad
  - Chennai
  - Pune

## Project Structure

```text
twiggy_genie/
│
├── backend/
│   └── app/
│       ├── main.py
│       ├── models.py
│       ├── schemas.py
│       ├── auth.py
│       ├── services.py
│       ├── mcp_server.py
│       └── gemini_agent.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   └── package.json
│
├── data/
├── .env
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python
- Node.js and npm
- PostgreSQL
- Google Gemini API key

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd twiggy_genie
```

### 2. Create and activate a Python environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

Install the dependencies listed in the project's backend requirements file.

```bash
pip install -r backend/requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and configure the database connection, authentication secret, and Gemini API key using the variable names expected by the backend.

Never commit API keys, passwords, or other secrets.

### 5. Configure PostgreSQL

Create the database:

```sql
CREATE DATABASE twiggy_genie;
```

Ensure the backend database configuration points to this database.

Import the supplied challenge dataset using the project's database initialization process.

### 6. Start the FastAPI backend

From the project root:

```bash
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

API documentation:

http://127.0.0.1:8000/docs

### 7. Start the MCP server

Open another terminal:

```bash
python -m uvicorn app.mcp_server:app --app-dir backend --host 127.0.0.1 --port 8001
```

MCP endpoint:

http://127.0.0.1:8001/mcp

### 8. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open:

http://localhost:5173

## Testing

The project includes tests covering important backend workflows and security checks.

Verified scenarios include:

- User authentication and isolation.
- Independent carts for different users.
- Restaurant and menu searches.
- Vegetarian and allergen filtering.
- Budget enforcement.
- Cart addition and clearing.
- Order preview calculations.
- Expired and duplicate confirmation rejection.
- Unauthorized order tracking prevention.
- Order cancellation restrictions.

The order placement workflow has been tested using temporary test data. No real food delivery service is connected.

## Future Enhancements

- Voice-based food ordering.
- Hinglish and multilingual conversations.
- Group ordering.
- More advanced food recommendations.
- Expanded restaurant and delivery integrations.
- Automated evaluation dashboard.
- Production deployment and monitoring.

## Project Objective

The goal of Twiggy Genie is to make food discovery and ordering more conversational, personalized, and secure by combining AI agents with structured commerce services.

**Twiggy Genie – Your Personal AI Food Ordering Assistant.**