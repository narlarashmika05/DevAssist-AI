import { NavLink, Outlet, useNavigate } from "react-router";
import { BarChart3, Code2, FileText, LogOut, MessageSquare, Sparkles, User } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const NAV = [
  { to: "/chat", label: "Chat", icon: MessageSquare },
  { to: "/code", label: "Code tools", icon: Code2 },
  { to: "/documents", label: "Documents", icon: FileText },
  { to: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { to: "/profile", label: "Profile", icon: User },
];

function NavItem({ to, label, icon: Icon }) {
  return (
    <NavLink
      to={to}
      title={label}
      className={({ isActive }) =>
        `flex flex-col items-center gap-1 rounded-lg px-2 py-2 text-[11px] font-medium transition md:w-16 ${
          isActive ? "bg-indigo-600/20 text-indigo-300" : "text-slate-400 hover:bg-slate-800 hover:text-slate-100"
        }`
      }
    >
      <Icon className="h-5 w-5" aria-hidden="true" />
      <span>{label.split(" ")[0]}</span>
    </NavLink>
  );
}

// App shell: icon rail on desktop, bottom tab bar on mobile.
export default function AppLayout() {
  const { logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="flex h-dvh flex-col bg-slate-950 text-slate-100 md:flex-row">
      <nav
        aria-label="Main"
        className="order-last flex shrink-0 items-center justify-around border-t border-slate-800 bg-slate-900 px-1 py-1 md:order-first md:w-20 md:flex-col md:justify-start md:gap-2 md:border-r md:border-t-0 md:py-4"
      >
        <div className="mb-4 hidden h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 md:flex" title="DevAssist">
          <Sparkles className="h-5 w-5" aria-hidden="true" />
        </div>
        {NAV.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
        <button
          onClick={handleLogout}
          title="Log out"
          className="flex flex-col items-center gap-1 rounded-lg px-2 py-2 text-[11px] font-medium text-slate-400 hover:bg-slate-800 hover:text-red-300 md:mt-auto md:w-16"
        >
          <LogOut className="h-5 w-5" aria-hidden="true" />
          <span>Logout</span>
        </button>
      </nav>
      <main className="min-h-0 min-w-0 flex-1 overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
}
