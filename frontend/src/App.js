import { useEffect } from "react";
import "@/App.css";

function App() {
  useEffect(() => {
    // Redirect to the standalone CostWise Pro HTML app
    window.location.replace("/costwise.html");
  }, []);

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        height: "100vh",
        background: "#0a0d14",
        color: "#f1f5f9",
        fontFamily: "system-ui, sans-serif",
      }}
      data-testid="app-loading"
    >
      <div style={{ textAlign: "center" }}>
        <div
          style={{
            fontSize: "1.5rem",
            color: "#2563eb",
            marginBottom: "1rem",
          }}
        >
          Loading CostWise Pro...
        </div>
        <a
          href="/costwise.html"
          style={{ color: "#f59e0b" }}
          data-testid="costwise-link"
        >
          Click here if not redirected automatically
        </a>
      </div>
    </div>
  );
}

export default App;
