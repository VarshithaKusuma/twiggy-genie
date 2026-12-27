# 🍽️ Twiggy Genie – AI-Powered Food Ordering Assistant

## 1. Overview

Twiggy Genie is an AI-powered conversational food ordering assistant that enables users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders, and track deliveries using natural-language conversations.

The application integrates Google Gemini AI with the Model Context Protocol (MCP) to provide intelligent food discovery and ordering capabilities.

Instead of navigating multiple pages, users can interact with Genie through a conversational interface to find food according to their preferences, dietary requirements, allergen restrictions, and budget.

## 2. Key Features

### AI-Powered Conversational Ordering
- Understands natural-language food requests.
- Uses Google Gemini for intelligent conversation.
- Supports multi-step food discovery and ordering.
- Integrates AI with backend commerce operations through MCP.

### Restaurant and Menu Discovery
- Search restaurants across supported cities.
- Retrieve restaurant menus.
- Filter dishes based on dietary preferences and price.
- Display restaurant and dish information.

### Personalized Food Preferences
- Store user dietary preferences.
- Support allergen preferences.
- Configure user budget preferences.
- Save delivery address and city.
- Apply saved preferences when processing food requests.

### Shopping Cart Management
- Add dishes to the cart.
- View cart contents and totals.
- Clear cart contents.
- Maintain user-specific cart data.

### Order Management
- Preview orders before placement.
- Calculate food subtotal and delivery fee.
- Display final payable amount.
- Display estimated delivery time.
- Require explicit user approval before placing orders.
- Track order status.
- Cancel eligible orders.
- Prevent duplicate confirmation usage.

### Security and Reliability
- JWT-based authentication.
- Password hashing.
- Per-user data isolation.
- Authenticated MCP requests.
- Confirmation expiry validation.
- Protection against unauthorized order operations.
- Dietary and allergen safeguards.
- Backend validation of order totals and budgets.

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI Model | Google Gemini |
| AI SDK | Google GenAI SDK |
| Tool Integration | Model Context Protocol (MCP) |
| MCP Transport | Streamable HTTP |
| Authentication | JWT |
| Migrations | Alembic |
| Testing | Python test scripts |
| Development Tools | VS Code, Git, GitHub |

## 4. System Architecture

Twiggy Genie follows a modular architecture consisting of five major layers.

1. **Frontend Layer:** Provides the conversational interface, user profile, chat experience, activity information, and live cart display.
2. **Backend Layer:** Handles authentication, API requests, user profiles, cart operations, and order management.
3. **AI Agent Layer:** Uses Google Gemini to understand natural-language requests and determine appropriate actions.
4. **MCP Server Layer:** Exposes authenticated commerce tools to the AI agent using Streamable HTTP transport.
5. **Database Layer:** Stores users, restaurants, dishes, carts, and orders in PostgreSQL.

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture and workflows.

## 5. MCP Tools

Twiggy Genie integrates eight MCP tools.

| Tool | Description |
|---|---|
| `search_restaurants` | Search available restaurants |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add selected dishes to the cart |
| `view_cart` | View or clear cart contents |
| `preview_order` | Preview order details and total |
| `place_order` | Place an explicitly approved order |
| `track_order` | Track order status |
| `cancel_order` | Cancel eligible orders |

The MCP server uses Streamable HTTP transport and authenticated user context to execute commerce operations securely.

## 6. Project Structure

```text
twiggy_genie_v1/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── gemini_agent.py
│   │   ├── mcp_server.py
│   │   ├── models.py
│   │   ├── database.py
│   │   └── ...
│   │
│   ├── test_mcp_connection.py
│   ├── test_mcp_security.py
│   ├── test_mcp_order_security.py
│   ├── test_order_flow.py
│   ├── test_order_simulator.py
│   ├── test_tracking_cancellation.py
│   └── test_eval_token.py
│
├── frontend/
│   └── src/
│       └── App.jsx
│
├── data/
│   ├── restaurants.json
│   ├── dishes.json
│   └── ...
│
├── docs/
│
├── .env
├── alembic.ini
├── ARCHITECTURE.md
├── EVALS.md
└── README.md
```

*Note: The tree highlights the main project files; additional files and folders may exist.*

## 7. Setup and Execution

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- Google Gemini API key
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/VarshithaKusuma/twiggy-genie.git
cd twiggy-genie
```

### Step 2: Configure Environment Variables

Create a `.env` file in the project root.

Configure the required values:

- Database connection URL
- JWT secret key
- Gemini API key
- Simulator or evaluation API key, if required by the configuration

Never commit `.env` or expose API keys publicly.

### Step 3: Set Up the Python Environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```powershell
pip install -r backend/requirements.txt
```

If your repository uses a different dependency file, install the dependencies listed in that file.

### Step 4: Run Database Migrations

```powershell
alembic upgrade head
```

Ensure PostgreSQL is running and the configured database exists before starting the application.

### Step 5: Start the Backend

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Backend API documentation:

http://127.0.0.1:8000/docs

### Step 6: Start the MCP Server

Start the MCP server using the project's configured startup command.

The local MCP server uses port `8001` and Streamable HTTP transport.

### Step 7: Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the application:

http://localhost:5173

## 8. Testing and Evaluation

The project includes seven standalone backend test scripts covering functionality, authentication, security, and order management.

The following test scripts were executed successfully:

| Test Script | Result |
|---|---|
| `test_mcp_connection.py` | PASSED |
| `test_mcp_security.py` | PASSED |
| `test_mcp_order_security.py` | PASSED |
| `test_order_flow.py` | PASSED |
| `test_order_simulator.py` | PASSED |
| `test_tracking_cancellation.py` | PASSED |
| `test_eval_token.py` | PASSED |

### Verified Capabilities

- Eight MCP tools successfully registered and discovered.
- User authentication and cart isolation.
- Invalid and unauthorized requests rejected.
- Order confirmation expiry validation.
- Explicit approval required before order placement.
- Duplicate order confirmation prevention.
- Order tracking and cancellation validation.
- Evaluation token authentication.

All seven standalone backend test scripts passed during local testing.

These scripts can be executed individually from the project root:

```powershell
python backend/test_mcp_connection.py
python backend/test_mcp_security.py
python backend/test_mcp_order_security.py
python backend/test_order_flow.py
python backend/test_order_simulator.py
python backend/test_tracking_cancellation.py
python backend/test_eval_token.py
```

Refer to [EVALS.md](EVALS.md) for evaluation scenarios.

## 9. Security and Responsible Ordering

Twiggy Genie incorporates safeguards to make conversational ordering more reliable.

- Each authenticated user accesses their own cart and orders.
- The backend validates order confirmation requests.
- Expired and reused confirmation IDs are rejected.
- Orders require explicit user approval.
- Budget checks include the delivery fee.
- Allergen filtering handles unavailable allergen information conservatively.

Food allergen filtering does not guarantee protection from cross-contamination. Users should verify allergen information with the restaurant when necessary.

## 10. Future Enhancements

- Voice-based food ordering.
- Multilingual conversational support.
- Group food ordering.
- Personalized food recommendations.
- Improved restaurant availability integration.
- Production deployment and monitoring.
- Enhanced analytics and evaluation coverage.

## 11. Conclusion

Twiggy Genie demonstrates how conversational AI and the Model Context Protocol can be integrated with commerce APIs to simplify food discovery and ordering.

Its modular architecture combines Google Gemini, FastAPI, PostgreSQL, and authenticated MCP tools to provide secure user interactions, personalized food preferences, cart management, and controlled order processing.

The project demonstrates the potential of AI-powered conversational interfaces to make digital commerce more accessible, interactive, and user-friendly.

---

**Repository:** https://github.com/VarshithaKusuma/twiggy-genie