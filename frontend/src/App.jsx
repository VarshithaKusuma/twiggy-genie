
import { useEffect, useRef, useState } from "react";
import "./App.css";

const API = "https://twiggy-genie-8b22.onrender.com";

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

  // Profile state
  const [profileOpen, setProfileOpen] = useState(false);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [profileSuccess, setProfileSuccess] = useState("");
  const [profile, setProfile] = useState({
    name: "",
    email: "",
    city: "Hyderabad",
    address: "",
  });

  const bottomRef = useRef(null);
  const sessionStartedRef = useRef(false);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activity]);

  // Create guest session if no token exists
  useEffect(() => {
    if (!token && !sessionStartedRef.current) {
      sessionStartedRef.current = true;
      createGuestToken();
    }
  }, []);

  // Load profile whenever authentication token becomes available
  useEffect(() => {
    if (token) {
      loadProfile();
    }
  }, [token]);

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

  // Fetch saved profile
  async function loadProfile() {
    if (!token) return;

    setProfileLoading(true);
    setProfileError("");
    setProfileSuccess("");

    try {
      const response = await fetch(`${API}/api/auth/me`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to load your profile"
        );
      }

      const user = data.user || data.profile || data;

      setProfile({
        name: user.name || "",
        email: user.email || "",
        city: user.city || "Hyderabad",
        address: user.address || "",
      });

    } catch (err) {
      setProfileError(err.message);

    } finally {
      setProfileLoading(false);
    }
  }

  // Save delivery address and city
  async function saveProfile(event) {
    event.preventDefault();

    if (!profile.address.trim()) {
      setProfileError("Please enter your delivery address.");
      return;
    }

    if (!profile.city.trim()) {
      setProfileError("Please enter your city.");
      return;
    }

    setProfileSaving(true);
    setProfileError("");
    setProfileSuccess("");

    try {
      const response = await fetch(`${API}/api/auth/me`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          address: profile.address.trim(),
          city: profile.city.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to save your profile"
        );
      }

      const updatedUser = data.user || data.profile || data;

      setProfile((old) => ({
        ...old,
        name: updatedUser.name ?? old.name,
        email: updatedUser.email ?? old.email,
        city: updatedUser.city ?? old.city,
        address: updatedUser.address ?? old.address,
      }));

      setProfileSuccess("Your delivery address was saved successfully!");

    } catch (err) {
      setProfileError(err.message);

    } finally {
      setProfileSaving(false);
    }
  }

  // Send message to Genie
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

  // End guest session
  function clearSession() {
    localStorage.removeItem("twiggy_token");

    setToken("");
    setCart(null);
    setActivity([]);
    setMessage("");
    setError("");
    setProfileOpen(false);

    setProfile({
      name: "",
      email: "",
      city: "Hyderabad",
      address: "",
    });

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
            📍 {profile.city || "Hyderabad"}
          </span>

          <span className={`connection ${token ? "online" : ""}`}>
            <i />
            {token ? "Session active" : "Connecting..."}
          </span>

          <button
            type="button"
            onClick={() => {
              setProfileOpen(true);
              loadProfile();
            }}
            disabled={!token}
            style={{
              border: "1px solid #f1d6c7",
              background: "#fff7f1",
              color: "#d96c35",
              padding: "10px 16px",
              borderRadius: "12px",
              cursor: token ? "pointer" : "not-allowed",
              fontWeight: 700,
            }}
          >
            👤 My Profile
          </button>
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
                  <div className="message-avatar">✦</div>
                )}

                <div className="message-bubble">
                  <span className="message-label">
                    {item.role === "assistant" ? "GENIE" : "YOU"}
                  </span>

                  <p>{item.text}</p>
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-row assistant">
                <div className="message-avatar">✦</div>

                <div className="message-bubble typing">
                  <span className="message-label">GENIE</span>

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
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Tell Genie what you're craving..."
              disabled={!token || loading}
            />

            <button
              type="submit"
              disabled={!token || loading || !message.trim()}
            >
              Send <span>↗</span>
            </button>
          </form>

          {error && (
            <div className="error-message">{error}</div>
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
                <span className="eyebrow">LIVE UPDATES</span>
                <h3>Genie activity</h3>
              </div>

              <span className="live-dot">● LIVE</span>
            </div>

            {activity.length === 0 ? (
              <div className="empty-activity">
                <span>✧</span>
                <p>Your Genie activity will appear here.</p>
              </div>
            ) : (
              <div className="activity-list">
                {activity.map((item, index) => (
                  <div key={index} className="activity-item">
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
                <span className="eyebrow">READY WHEN YOU ARE</span>
                <h3>Your cart 🛍️</h3>
              </div>

              <span className="cart-count">
                {cart?.items?.length || 0}
              </span>
            </div>

            {!cart ? (
              <div className="empty-cart">
                <div className="cart-illustration">🛒</div>
                <h4>Your cart is waiting</h4>
                <p>
                  Ask Genie to find your next favourite meal.
                </p>
              </div>
            ) : (
              <div className="cart-content">
                {(cart.items || []).map((item, index) => (
                  <div className="cart-item" key={index}>
                    <div>
                      <strong>
                        {item.dish_name || item.name || "Food item"}
                      </strong>

                      <p>Qty: {item.quantity || 1}</p>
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
          <section
            className="profile-card"
            onClick={() => {
              setProfileOpen(true);
              loadProfile();
            }}
            style={{ cursor: "pointer" }}
          >
            <div className="profile-icon">🥗</div>

            <div>
              <strong>Your food preferences</strong>
              <p>
                Vegetarian · ₹300 budget · {profile.city || "Hyderabad"}
              </p>
              <small style={{ color: "#d96c35" }}>
                Manage your profile →
              </small>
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

      {/* Profile modal */}
      {profileOpen && (
        <div
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setProfileOpen(false);
            }
          }}
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 1000,
            background: "rgba(20, 20, 20, 0.55)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "20px",
          }}
        >
          <section
            style={{
              background: "#ffffff",
              width: "100%",
              maxWidth: "480px",
              padding: "28px",
              borderRadius: "20px",
              boxShadow: "0 15px 50px rgba(0,0,0,0.2)",
              maxHeight: "90vh",
              overflowY: "auto",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "22px",
              }}
            >
              <div>
                <span className="eyebrow">YOUR ACCOUNT</span>
                <h2 style={{ margin: "7px 0 0" }}>
                  My Profile 👤
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setProfileOpen(false)}
                style={{
                  border: "none",
                  background: "#f5f5f5",
                  borderRadius: "50%",
                  width: "36px",
                  height: "36px",
                  fontSize: "20px",
                  cursor: "pointer",
                }}
              >
                ×
              </button>
            </div>

            {profileLoading ? (
              <p>Loading your profile...</p>
            ) : (
              <form onSubmit={saveProfile}>
                <label
                  style={{
                    display: "block",
                    fontWeight: 600,
                    marginBottom: "7px",
                  }}
                >
                  Name
                </label>

                <input
                  value={profile.name}
                  readOnly
                  placeholder="Name not available"
                  style={{
                    width: "100%",
                    padding: "12px",
                    border: "1px solid #ddd",
                    borderRadius: "10px",
                    marginBottom: "16px",
                    boxSizing: "border-box",
                    background: "#f7f7f7",
                  }}
                />

                <label
                  style={{
                    display: "block",
                    fontWeight: 600,
                    marginBottom: "7px",
                  }}
                >
                  Email
                </label>

                <input
                  value={profile.email}
                  readOnly
                  placeholder="Email not available"
                  style={{
                    width: "100%",
                    padding: "12px",
                    border: "1px solid #ddd",
                    borderRadius: "10px",
                    marginBottom: "16px",
                    boxSizing: "border-box",
                    background: "#f7f7f7",
                  }}
                />

                <label
                  style={{
                    display: "block",
                    fontWeight: 600,
                    marginBottom: "7px",
                  }}
                >
                  City
                </label>

                <input
                  value={profile.city}
                  onChange={(event) =>
                    setProfile((old) => ({
                      ...old,
                      city: event.target.value,
                    }))
                  }
                  placeholder="Enter your city"
                  required
                  style={{
                    width: "100%",
                    padding: "12px",
                    border: "1px solid #ddd",
                    borderRadius: "10px",
                    marginBottom: "16px",
                    boxSizing: "border-box",
                  }}
                />

                <label
                  style={{
                    display: "block",
                    fontWeight: 600,
                    marginBottom: "7px",
                  }}
                >
                  Delivery address
                </label>

                <textarea
                  value={profile.address}
                  onChange={(event) =>
                    setProfile((old) => ({
                      ...old,
                      address: event.target.value,
                    }))
                  }
                  placeholder="Enter your complete delivery address"
                  required
                  rows={4}
                  style={{
                    width: "100%",
                    padding: "12px",
                    border: "1px solid #ddd",
                    borderRadius: "10px",
                    marginBottom: "16px",
                    boxSizing: "border-box",
                    resize: "vertical",
                    fontFamily: "inherit",
                  }}
                />

                {profileError && (
                  <p
                    style={{
                      color: "#c0392b",
                      fontSize: "14px",
                    }}
                  >
                    {profileError}
                  </p>
                )}

                {profileSuccess && (
                  <p
                    style={{
                      color: "#218838",
                      fontSize: "14px",
                    }}
                  >
                    ✓ {profileSuccess}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={profileSaving}
                  style={{
                    width: "100%",
                    padding: "14px",
                    background: "#ef793d",
                    color: "#fff",
                    border: "none",
                    borderRadius: "12px",
                    fontWeight: 700,
                    fontSize: "15px",
                    cursor: profileSaving ? "wait" : "pointer",
                  }}
                >
                  {profileSaving ? "Saving..." : "Save Profile"}
                </button>
              </form>
            )}
          </section>
        </div>
      )}

      {/* Footer */}
      <footer className="footer">
        <span>✦ TWIGGY GENIE</span>
        <span>Good food. Smart choices. Happy moments.</span>
      </footer>
    </div>
  );
}

export default App;
