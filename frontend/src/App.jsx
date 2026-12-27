
import { useEffect, useRef, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

const suggestions = [
  "Find vegetarian food under ₹300",
  "Show me spicy food without peanuts",
  "Find restaurants delivering in 30 minutes",
];

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem("twiggy_token") || ""
  );

  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hey there! 👋 I'm Twiggy Genie. Tell me what you're craving, and I'll find something delicious for you.",
    },
  ]);

  const [loading, setLoading] = useState(false);
  const [cart, setCart] = useState(null);
  const [activity, setActivity] = useState([]);
  const [error, setError] = useState("");

  const bottomRef = useRef(null);
  const sessionStartedRef = useRef(false);

  // Automatically scroll to the latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activity]);

  // Automatically create a guest session if no token exists
  useEffect(() => {
    if (!token && !sessionStartedRef.current) {
      sessionStartedRef.current = true;
      createGuestToken();
    }
  }, []);

  // Create guest authentication token
  async function createGuestToken() {
    setError("");

    try {
      const response = await fetch(`${API}/api/eval/token`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          diet: "veg",
          allergens: [],
          city: "Hyderabad",
          budget: 300,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to create a guest session"
        );
      }

      const newToken =
        data.access_token ||
        data.token ||
        data.accessToken;

      if (!newToken) {
        throw new Error("Token missing in API response");
      }

      localStorage.setItem("twiggy_token", newToken);
      setToken(newToken);
      setError("");

    } catch (err) {
      setError(err.message);
      sessionStartedRef.current = false;
    }
  }

  // Send a message to Genie
  async function sendMessage(text = message) {
    const clean = text.trim();

    if (!clean || loading) return;

    if (!token) {
      setError("Please start a guest session first.");
      return;
    }

    setMessages((old) => [
      ...old,
      { role: "user", text: clean },
    ]);

    setMessage("");
    setLoading(true);
    setError("");

    setActivity(["Connecting to Twiggy Genie..."]);

    try {
      const response = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: clean,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        if (response.status === 401) {
          localStorage.removeItem("twiggy_token");
          setToken("");
          setCart(null);
          setError(
            "Your session expired. Please start a new guest session."
          );
          sessionStartedRef.current = false;
          return;
        }

        throw new Error(
          data.detail || "Chat request failed"
        );
      }

      const answer =
        data.response ||
        data.message ||
        data.reply ||
        data.answer ||
        "I received your request.";

      setMessages((old) => [
        ...old,
        { role: "assistant", text: answer },
      ]);

      const tools =
        data.tool_calls ||
        data.executed_tools ||
        [];

      setActivity(
        tools.length
          ? tools.map((tool) =>
              typeof tool === "string"
                ? `✓ ${tool}`
                : `✓ ${
                    tool.name ||
                    tool.tool ||
                    "Tool executed"
                  }`
            )
          : ["✓ Genie response received"]
      );

      if (data.cart) {
        setCart(data.cart);
      }

    } catch (err) {
      setError(err.message);
      setActivity([]);

    } finally {
      setLoading(false);
    }
  }

  // End the guest session
  function clearSession() {
    localStorage.removeItem("twiggy_token");

    setToken("");
    setCart(null);
    setActivity([]);
    setMessage("");
    setError("");

    sessionStartedRef.current = false;

    setMessages([
      {
        role: "assistant",
        text: "Your session has ended. Start a new guest session to chat with Genie again.",
      },
    ]);
  }

  return (
    <div className="app-shell">

      {/* Header */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">T</div>

          <div>
            <h1>
              twiggy<span>genie</span>
            </h1>
            <p>Your AI food companion</p>
          </div>
        </div>

        <div className="header-right">
          <span className="city-label">
            📍 Hyderabad
          </span>

          <span
            className={`connection ${
              token ? "online" : ""
            }`}
          >
            <i />
            {token ? "Session active" : "Connecting..."}
          </span>
        </div>
      </header>

      <main className="workspace">

        {/* Chat section */}
        <section className="chat-panel">

          <div className="chat-heading">
            <div>
              <span className="eyebrow">
                YOUR PERSONAL FOOD ASSISTANT
              </span>

              <h2>What are we craving today?</h2>

              <p>
                Tell Genie what you love. Leave the searching to us.
              </p>
            </div>

            <div className="genie-avatar">✦</div>
          </div>

          {!token && (
            <div className="session-banner">
              <div>
                <strong>Let's get started!</strong>
                <p>Create a guest session to start chatting.</p>
              </div>

              <button
                onClick={createGuestToken}
                disabled={loading}
              >
                Start session →
              </button>
            </div>
          )}

          {/* Conversation */}
          <div className="conversation">

            {messages.map((item, index) => (
              <div
                className={`message-row ${item.role}`}
                key={index}
              >
                {item.role === "assistant" && (
                  <div className="message-avatar">
                    ✦
                  </div>
                )}

                <div className="message-bubble">
                  <span className="message-label">
                    {item.role === "assistant"
                      ? "GENIE"
                      : "YOU"}
                  </span>

                  <p>{item.text}</p>
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-row assistant">
                <div className="message-avatar">✦</div>

                <div className="message-bubble typing">
                  <span className="message-label">
                    GENIE
                  </span>

                  <p>
                    Finding something delicious{" "}
                    <span className="dots">•••</span>
                  </p>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Suggested prompts */}
          <div className="suggestions">
            <span>TRY ASKING</span>

            <div className="suggestion-list">
              {suggestions.map((item) => (
                <button
                  key={item}
                  disabled={!token || loading}
                  onClick={() => sendMessage(item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          {/* Chat input */}
          <form
            className="chat-input"
            onSubmit={(event) => {
              event.preventDefault();
              sendMessage();
            }}
          >
            <span className="input-sparkle">✦</span>

            <input
              value={message}
              onChange={(event) =>
                setMessage(event.target.value)
              }
              placeholder="Tell Genie what you're craving..."
              disabled={!token || loading}
            />

            <button
              type="submit"
              disabled={
                !token ||
                loading ||
                !message.trim()
              }
            >
              Send <span>↗</span>
            </button>
          </form>

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          <p className="privacy-note">
            Genie checks your preferences before recommending food.
          </p>
        </section>

        {/* Right sidebar */}
        <aside className="side-panel">

          {/* Activity */}
          <section className="activity-card">
            <div className="side-heading">
              <div>
                <span className="eyebrow">
                  LIVE UPDATES
                </span>

                <h3>Genie activity</h3>
              </div>

              <span className="live-dot">
                ● LIVE
              </span>
            </div>

            {activity.length === 0 ? (
              <div className="empty-activity">
                <span>✧</span>
                <p>Your Genie activity will appear here.</p>
              </div>
            ) : (
              <div className="activity-list">
                {activity.map((item, index) => (
                  <div
                    key={index}
                    className="activity-item"
                  >
                    <span>✓</span>
                    {item}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Cart */}
          <section className="cart-card">
            <div className="side-heading">
              <div>
                <span className="eyebrow">
                  READY WHEN YOU ARE
                </span>

                <h3>Your cart 🛍️</h3>
              </div>

              <span className="cart-count">
                {cart?.items?.length || 0}
              </span>
            </div>

            {!cart ? (
              <div className="empty-cart">
                <div className="cart-illustration">
                  🛒
                </div>

                <h4>Your cart is waiting</h4>

                <p>
                  Ask Genie to find your next favourite meal.
                </p>
              </div>
            ) : (
              <div className="cart-content">
                {(cart.items || []).map((item, index) => (
                  <div
                    className="cart-item"
                    key={index}
                  >
                    <div>
                      <strong>
                        {item.dish_name ||
                          item.name ||
                          "Food item"}
                      </strong>

                      <p>
                        Qty: {item.quantity || 1}
                      </p>
                    </div>

                    <strong>
                      ₹{item.subtotal ?? item.price ?? "--"}
                    </strong>
                  </div>
                ))}

                <div className="cart-total">
                  <span>Total</span>

                  <strong>
                    ₹{cart.total ?? cart.total_amount ?? "--"}
                  </strong>
                </div>
              </div>
            )}
          </section>

          {/* Preferences */}
          <section className="profile-card">
            <div className="profile-icon">🥗</div>

            <div>
              <strong>Your food preferences</strong>

              <p>
                Vegetarian · ₹300 budget · Hyderabad
              </p>
            </div>
          </section>

          {token && (
            <button
              className="end-session"
              onClick={clearSession}
            >
              End guest session
            </button>
          )}

        </aside>
      </main>

      {/* Footer */}
      <footer className="footer">
        <span>✦ TWIGGY GENIE</span>

        <span>
          Good food. Smart choices. Happy moments.
        </span>
      </footer>
    </div>
  );
}

export default App;
