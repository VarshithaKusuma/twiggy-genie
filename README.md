# 🍽️ Twiggy Genie – AI-Powered Food Ordering Assistant

## 1. Overview

Twiggy Genie is an AI-powered conversational food ordering assistant that allows users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders and track deliveries using natural-language conversations.

The application combines Google Gemini AI with the Model Context Protocol (MCP) to provide intelligent food discovery and ordering capabilities.

Instead of navigating multiple pages, users can interact with Genie through a conversational interface to find food according to their preferences, dietary requirements and budget.

## 2. Key Features

### AI-Powered Conversational Ordering
- Understands natural-language food requests.
- Uses Google Gemini for intelligent conversation.
- Supports multi-step food discovery and ordering interactions.
- Integrates AI with backend commerce operations through MCP.

### Restaurant and Menu Discovery
- Search restaurants across supported cities.
- Retrieve restaurant menus.
- Filter dishes based on dietary preferences and price.
- Display relevant restaurant and dish information.

### Personalized Food Preferences
- Store user dietary preferences.
- Support allergen preferences.
- Update budget preferences.
- Apply saved preferences when processing food requests.

### Shopping Cart Management
- Add dishes to the cart.
- View cart contents and totals.
- Clear cart contents.
- Maintain user-specific cart data.

### Order Management
- Preview orders before placement.
- Calculate subtotal and delivery fee.
- Display estimated delivery time.
- Require explicit approval before placing an order.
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
| Authentication | JWT |
| Migrations | Alembic |
| Development Tools | VS Code, Git |

## 4. System Architecture

Twiggy Genie follows a modular architecture consisting of five major layers:

1. **Frontend:** Provides the conversational interface and cart display.
2. **Backend:** Handles authentication, API requests and business operations.
3. **AI Agent:** Interprets user requests and selects appropriate tools.
4. **MCP Server:** Exposes authenticated commerce tools to the AI agent.
5. **Database:** Stores users, restaurants, dishes, carts and orders.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed architecture and workflows.

## 5. MCP Tools

Twiggy Genie integrates eight MCP tools:

| Tool | Description |
|---|---|
| `search_restaurants` | Search available restaurants |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add selected dishes |
| `view_cart` | View or clear cart contents |
| `preview_order` | Preview order details |
| `place_order` | Place an approved order |
| `track_order` | Track order status |
| `cancel_order` | Cancel eligible orders |

The MCP server uses **Streamable HTTP transport** and authenticated user context to execute commerce operations securely.

## 6. Project Structure

```text
twiggy_genie_v1/
│
├── backend/       # FastAPI backend and MCP server
├── frontend/      # React user interface
├── data/          # Restaurant and menu datasets
├── docs/          # Supporting project documentation
├── tests/         # Functional and security tests
├── .env           # Environment configuration (not committed)
├── alembic.ini    # Database migration configuration
├── ARCHITECTURE.md
├── EVALS.md
└── README.md
```

## 7. Setup and Execution

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- Google Gemini API key

### Configuration

Create a `.env` file in the project root and configure the required database credentials, JWT secret, simulator API key and Gemini API key.

Do not commit `.env` or expose API keys.

### Run the Backend

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### Run the MCP Server

Start the MCP server using the project's configured startup command. It uses port `8001` in the local development environment.

### Run the Frontend

Navigate to the frontend directory:

```powershell
cd frontend
npm install
npm run dev
```

Open the frontend at:

http://localhost:5173

## 8. Testing and Evaluation

The project includes functional and security test scenarios covering restaurant discovery, menu filtering, authentication, cart operations, order management and guardrails.

Refer to [EVALS.md](EVALS.md) for the evaluation scenarios and execution status.

## 9. Future Enhancements

- Voice-based food ordering.
- Multilingual conversational support.
- Group food ordering.
- Personalized food recommendations.
- Production deployment and monitoring.

## 10. Conclusion

Twiggy Genie demonstrates how conversational AI and the Model Context Protocol can be integrated with commerce APIs to simplify food discovery and ordering. Its modular architecture supports secure user interactions, personalized food preferences and controlled order management.