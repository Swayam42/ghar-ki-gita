import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import DotField from "./components/DotField.jsx";
import { applyPrefs } from "./lib/prefs";
import "./styles/app.css";

applyPrefs();
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyPrefs);

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <DotField />
      <App />
    </BrowserRouter>
  </React.StrictMode>
);
