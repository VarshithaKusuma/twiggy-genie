# Twiggy Genie – System Architecture

## 1. Project Overview

Twiggy Genie is an AI-powered food ordering assistant that enables users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders and track deliveries through natural-language conversations.

The system combines a React frontend, FastAPI backend, PostgreSQL database, Gemini AI agent and a remote Streamable HTTP Model Context Protocol (MCP) server.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, JavaScript, CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Integration | MCP Python SDK |
| Authentication | JWT |
| Database Migrations | Alembic |

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F -->|HTTP Requests| B[FastAPI Backend]
    B -->|User Authentication| A[JWT Authentication]
    B --> G[Gemini AI Agent]
    G -->|MCP Client| M[MCP Server]
    M --> T[Eight MCP Tools]
    T --> S[Business Services]
    S --> D[(PostgreSQL Database)]
    D --> S
    S --> T
    T --> M
    M --> G
    G --> B
    B --> F
    F --> U
```

## 4. Main System Components

### 4.1 Frontend Layer

The React frontend provides the user interface for:

- Conversational food ordering.
- Restaurant and dish discovery.
- Displaying AI responses.
- Viewing cart information.
- Displaying tool activity.
- Interacting with the backend API.

### 4.2 Backend Layer

The FastAPI backend handles:

- User registration and login.
- JWT token generation and validation.
- User profile management.
- Chat request processing.
- Gemini agent integration.
- Cart and order API operations.
- Communication between frontend and backend.

### 4.3 AI Agent Layer

The Gemini AI agent interprets natural-language requests and determines which MCP tools are appropriate.

Its responsibilities include:

- Understanding food preferences.
- Processing dietary requirements.
- Handling budget preferences.
- Remembering relevant conversation context.
- Calling the appropriate MCP tools.
- Presenting tool results in natural language.

### 4.4 MCP Server Layer

The MCP server exposes eight tools to the AI agent:

| MCP Tool | Responsibility |
|---|---|
| search_restaurants | Find restaurants using search criteria |
| get_menu | Retrieve restaurant menus |
| add_to_cart | Add dishes to the cart |
| view_cart | View or clear cart contents |
| preview_order | Calculate order details before placement |
| place_order | Place an approved order |
| track_order | Retrieve order status |
| cancel_order | Cancel eligible orders |

The MCP server uses Streamable HTTP transport and authenticated user context.

### 4.5 Database Layer

PostgreSQL stores the application's persistent information, including:

- User accounts and profiles.
- Restaurant information.
- Dish and menu information.
- Shopping carts and cart items.
- Orders and order items.
- Order confirmation records.

SQLAlchemy is used for database operations, while Alembic manages database migrations.

## 5. Order Processing Workflow

```mermaid
flowchart TD
    A[User Sends Food Request] --> B[Gemini AI Agent]
    B --> C[Search Restaurants]
    C --> D[Retrieve Menu]
    D --> E[Add Selected Dishes to Cart]
    E --> F[View Cart]
    F --> G[Preview Order]
    G --> H{User Approval}
    H -->|Not Approved| I[Keep Order Unplaced]
    H -->|Approved| J[Place Order]
    J --> K[Generate Order]
    K --> L[Track Order Status]
    L --> M[Order Completion]
```

An order preview is generated before placement. Order placement requires explicit user approval and a valid confirmation. Confirmation expiry and duplicate-use protection are enforced.

## 6. Authentication and Security

The application incorporates the following security mechanisms:

- Password hashing for user credentials.
- JWT-based authentication.
- Authenticated MCP requests.
- Per-user cart and order isolation.
- Validation of order confirmation records.
- Protection against duplicate order placement.
- Confirmation expiry.
- Dietary and allergen preference handling.
- Budget validation before order placement.
- Restaurant data is treated as untrusted input rather than executable instructions.

## 7. Data Flow

1. The user sends a message through the React interface.
2. The FastAPI backend validates the authenticated user.
3. The Gemini agent interprets the request.
4. The agent communicates with the MCP server through an MCP client.
5. The MCP server executes the appropriate authenticated tool.
6. Business services interact with PostgreSQL through SQLAlchemy.
7. Tool results return to the AI agent.
8. The backend sends the response to the frontend.
9. The frontend displays the response and relevant cart information.

## 8. Deployment Architecture

The development environment uses three separate application services:

| Service | Development Address |
|---|---|
| FastAPI Backend | http://127.0.0.1:8000 |
| MCP Server | http://127.0.0.1:8001 |
| React Frontend | http://localhost:5173 |

PostgreSQL runs as the application's database service.

These are local development addresses; production deployment requires appropriately configured hosting, HTTPS, environment variables and database credentials.

## 9. Future Enhancements

- True streaming responses in the chat interface.
- More advanced conversational memory.
- Voice-based ordering.
- Multilingual and Hinglish interactions.
- Group ordering.
- Personalized food recommendations.
- Production deployment and monitoring.

## 10. Conclusion

Twiggy Genie combines conversational AI, backend commerce services and MCP-based tool integration to provide a natural-language food ordering experience. Its modular architecture separates the user interface, business logic, AI reasoning, tool execution and persistent data storage, making the system easier to maintain, test and extend.