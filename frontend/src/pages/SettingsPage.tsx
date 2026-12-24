import React, { useState } from 'react';
import { Lock, Save, Settings as SettingsIcon, Shield, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { authApi, getApiErrorMessage } from '../services/api';

export const SettingsPage: React.FC = () => {
  const { user, setSession, updateUserState } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone_number || '');
  const [preferredLang, setPreferredLang] = useState<'en' | 'hi' | 'kn'>(user?.preferred_language || 'en');
  const [notifyHighRisk, setNotifyHighRisk] = useState(user?.notify_high_risk ?? true);
  const [notifyReportUpdates, setNotifyReportUpdates] = useState(user?.notify_report_updates ?? true);
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [savingPw, setSavingPw] = useState(false);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const updated = await authApi.updateProfile({
        full_name: fullName.trim(),
        phone_number: phone.trim() || undefined,
        preferred_language: preferredLang,
        notify_high_risk: notifyHighRisk,
        notify_report_updates: notifyReportUpdates,
      });
      updateUserState(updated);
      showToast('Profile settings saved.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPw(true);
    try {
      const data = await authApi.changePassword(currentPassword, newPassword);
      setSession(data.access_token, data.user);
      setCurrentPassword('');
      setNewPassword('');
      showToast('Password updated and previous sessions revoked.', 'success');
    } catch (err) {
      showToast(getApiErrorMessage(err), 'error');
    } finally {
      setSavingPw(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-4xl">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
          <SettingsIcon className="w-3.5 h-3.5" />
          <span>Account Settings</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">Profile & Security Settings</h1>
      </div>

      <form onSubmit={handleSaveProfile} className="cyber-card p-6 space-y-5">
        <div className="flex items-center gap-2 border-b border-[#1B3158] pb-3">
          <UserIcon className="w-4 h-4 text-sky-400" />
          <h2 className="font-bold text-white text-sm">Profile Preferences</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="st-email" className="fintech-label">Email Address (Read-Only)</label>
            <input id="st-email" type="email" value={user?.email || ''} disabled className="fintech-input opacity-60 cursor-not-allowed" />
          </div>
          <div>
            <label htmlFor="st-role" className="fintech-label">Account Role</label>
            <input id="st-role" type="text" value={(user?.role || 'user').toUpperCase()} disabled className="fintech-input opacity-60 font-mono cursor-not-allowed" />
          </div>
          <div>
            <label htmlFor="st-name" className="fintech-label">Full Name</label>
            <input id="st-name" type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} required className="fintech-input" />
          </div>
          <div>
            <label htmlFor="st-phone" className="fintech-label">Phone Number</label>
            <input id="st-phone" type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} className="fintech-input" />
          </div>
          <div>
            <label htmlFor="st-lang" className="fintech-label">Preferred Assistant Language</label>
            <select id="st-lang" value={preferredLang} onChange={(e) => setPreferredLang(e.target.value as any)} className="fintech-input">
              <option value="en">English</option>
              <option value="hi">Hindi (हिंदी)</option>
              <option value="kn">Kannada (ಕನ್ನಡ)</option>
            </select>
          </div>
        </div>

        <div className="space-y-2.5 text-xs">
          <label className="flex items-center gap-2.5 p-3 rounded-xl bg-[#091326] border border-[#1B3158] cursor-pointer">
            <input type="checkbox" checked={notifyHighRisk} onChange={(e) => setNotifyHighRisk(e.target.checked)} className="accent-sky-500" />
            <span>Notify me in-app when a scan returns a High-Risk verdict</span>
          </label>
          <label className="flex items-center gap-2.5 p-3 rounded-xl bg-[#091326] border border-[#1B3158] cursor-pointer">
            <input type="checkbox" checked={notifyReportUpdates} onChange={(e) => setNotifyReportUpdates(e.target.checked)} className="accent-sky-500" />
            <span>Notify me when administrators review my fraud reports</span>
          </label>
        </div>

        <button type="submit" disabled={savingProfile} className="cyber-button-primary">
          <Save className="w-4 h-4" />
          <span>{savingProfile ? 'Saving...' : 'Save Changes'}</span>
        </button>
      </form>

      <form onSubmit={handleChangePassword} className="cyber-card p-6 space-y-4">
        <div className="flex items-center gap-2 border-b border-[#1B3158] pb-3">
          <Lock className="w-4 h-4 text-sky-400" />
          <h2 className="font-bold text-white text-sm">Change Password</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="pw-curr" className="fintech-label">Current Password</label>
            <input id="pw-curr" type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required className="fintech-input" />
          </div>
          <div>
            <label htmlFor="pw-new" className="fintech-label">New Password</label>
            <input id="pw-new" type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required minLength={8} maxLength={72} className="fintech-input" placeholder="Min 8 chars, upper, lower & digit" />
          </div>
        </div>

        <button type="submit" disabled={savingPw} className="cyber-button-secondary">
          <Shield className="w-4 h-4 text-sky-400" />
          <span>{savingPw ? 'Updating...' : 'Update Password & Revoke Old Sessions'}</span>
        </button>
      </form>
    </div>
  );
};
