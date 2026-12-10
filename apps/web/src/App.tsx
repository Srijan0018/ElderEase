import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { ReactElement } from "react";
import { useAuth } from "./auth/AuthContext";
import { AppLayout } from "./components/Shell";
import { Spinner } from "./components/ui";
import Landing from "./pages/Landing";
import SignIn from "./pages/SignIn";
import Register from "./pages/Register";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import Profile from "./pages/Profile";
import Documents from "./pages/Documents";
import Settings from "./pages/Settings";
import Activity from "./pages/Activity";
import ExtensionGuide from "./pages/ExtensionGuide";
import Help from "./pages/Help";
import Account from "./pages/Account";
import NotFound from "./pages/NotFound";

function Protected({ children }: { children: ReactElement }) {
  const { status } = useAuth();
  const location = useLocation();
  if (status === "loading") {
    return (
      <div className="page container">
        <Spinner label="Loading your ElderEase account…" />
      </div>
    );
  }
  if (status === "signed-out") {
    return <Navigate to="/signin" state={{ from: location.pathname }} replace />;
  }
  return <AppLayout>{children}</AppLayout>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/signin" element={<SignIn />} />
      <Route path="/register" element={<Register />} />
      <Route
        path="/onboarding"
        element={
          <Protected>
            <Onboarding />
          </Protected>
        }
      />
      <Route
        path="/app"
        element={
          <Protected>
            <Dashboard />
          </Protected>
        }
      />
      <Route
        path="/app/profile"
        element={
          <Protected>
            <Profile />
          </Protected>
        }
      />
      <Route
        path="/app/documents"
        element={
          <Protected>
            <Documents />
          </Protected>
        }
      />
      <Route
        path="/app/settings"
        element={
          <Protected>
            <Settings />
          </Protected>
        }
      />
      <Route
        path="/app/activity"
        element={
          <Protected>
            <Activity />
          </Protected>
        }
      />
      <Route
        path="/app/extension"
        element={
          <Protected>
            <ExtensionGuide />
          </Protected>
        }
      />
      <Route
        path="/app/account"
        element={
          <Protected>
            <Account />
          </Protected>
        }
      />
      <Route
        path="/app/help"
        element={
          <Protected>
            <Help />
          </Protected>
        }
      />
      <Route path="/help" element={<Help publicPage />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
