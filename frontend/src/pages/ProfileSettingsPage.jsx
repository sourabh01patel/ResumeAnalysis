import { useState } from "react";
import { User, Lock, Palette } from "lucide-react";
import { authApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";

export default function ProfileSettingsPage() {
  const { user, refreshUser } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const { addToast } = useToast();

  const [name, setName] = useState(user?.name || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = { name };
      if (newPassword) {
        payload.current_password = currentPassword;
        payload.new_password = newPassword;
      }
      await authApi.updateProfile(payload);
      await refreshUser();
      setCurrentPassword("");
      setNewPassword("");
      addToast("Profile settings updated!");
    } catch (err) {
      addToast(err.response?.data?.detail || "Failed to update settings.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Profile & Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your account details, password, and appearance preferences.
        </p>
      </div>

      <form onSubmit={handleSave} className="card-surface p-6 space-y-5">
        <div className="flex items-center gap-2 font-bold text-base">
          <User className="w-4 h-4 text-brand-600" /> Account Information
        </div>

        <div>
          <label className="block text-sm font-medium mb-1.5">Full Name</label>
          <input
            type="text"
            required
            minLength={2}
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1.5">Email Address</label>
          <input
            type="email"
            disabled
            value={user?.email || ""}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900 text-slate-500 cursor-not-allowed"
          />
        </div>

        <hr className="border-slate-200 dark:border-slate-800" />

        <div className="flex items-center gap-2 font-bold text-base">
          <Lock className="w-4 h-4 text-brand-600" /> Change Password (Optional)
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1.5">Current Password</label>
            <input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1.5">New Password</label>
            <input
              type="password"
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="Min 8 characters"
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm font-semibold transition"
        >
          {saving ? "Saving..." : "Save Changes"}
        </button>
      </form>

      <div className="card-surface p-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Palette className="w-5 h-5 text-brand-600" />
          <div>
            <p className="font-semibold text-sm">Appearance Theme</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Currently using {dark ? "Dark" : "Light"} mode
            </p>
          </div>
        </div>
        <button
          onClick={toggleTheme}
          className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 transition"
        >
          Switch to {dark ? "Light" : "Dark"}
        </button>
      </div>
    </div>
  );
}
