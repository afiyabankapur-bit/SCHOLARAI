import React, { useState } from 'react';
import {
  Eye,
  EyeOff,
  ArrowLeft,
  Lock,
  Mail,
  User,
  Phone,
  MapPin,
  Tag,
  AlertCircle,
  CheckCircle2,
  ShieldCheck,
} from 'lucide-react';
import BrandLogo from './BrandLogo';
import { INDIAN_STATES, STUDENT_CATEGORIES } from '../data/indiaData';
import { useAuth } from '../context/AuthContext';
import { authAPI } from '../services/api';

export default function AuthPages({ initialMode = 'login', onBackHome }) {
  const [mode, setMode] = useState(initialMode); // 'login' | 'register' | 'forgot'
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const { login, register } = useAuth();

  const [loginData, setLoginData] = useState({ email: '', password: '' });
  const [regData, setRegData] = useState({
    full_name: '',
    email: '',
    mobile: '',
    password: '',
    state: 'Karnataka',
    category: 'General',
  });
  const [forgotData, setForgotData] = useState({
    email: '',
    reset_token: '',
    new_password: '',
    step: 1,
  });

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setLoading(true);
    try {
      await login(loginData.email.trim(), loginData.password);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleQuickDemo = async (email, password) => {
    setError('');
    setLoading(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');

    if (!/^[6-9]\d{9}$/.test(regData.mobile.trim())) {
      setError('Please enter a valid 10-digit Indian mobile number.');
      return;
    }
    if (regData.password.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }

    setLoading(true);
    try {
      await register({
        ...regData,
        full_name: regData.full_name.trim(),
        email: regData.email.trim(),
        mobile: regData.mobile.trim(),
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleForgotSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');
    setLoading(true);
    try {
      if (forgotData.step === 1) {
        const res = await authAPI.forgotPassword({ email: forgotData.email.trim() });
        setNotice(res.message);
        setForgotData((prev) => ({ ...prev, step: 2, reset_token: '' }));
      } else {
        const res = await authAPI.resetPassword({
          email: forgotData.email.trim(),
          reset_token: forgotData.reset_token.trim(),
          new_password: forgotData.new_password,
        });
        setNotice(res.message || 'Password reset successful! You can now log in.');
        setForgotData({ email: '', reset_token: '', new_password: '', step: 1 });
        setMode('login');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#E9E5D8] flex flex-col justify-between p-4 sm:p-8">
      <div className="max-w-6xl w-full mx-auto flex items-center justify-between">
        <button
          type="button"
          onClick={onBackHome}
          className="inline-flex items-center gap-2 text-sm font-bold text-[#183D2F] hover:text-[#46533D]"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Home
        </button>
        <BrandLogo size="sm" />
      </div>

      <div className="max-w-5xl w-full mx-auto my-8 grid grid-cols-1 lg:grid-cols-12 rounded-[2rem] overflow-hidden shadow-2xl border border-[#46533D]/20 bg-[#F6F4EC]">
        {/* Left Editorial Panel */}
        <div className="lg:col-span-5 bg-[#183D2F] text-[#E9E5D8] p-8 sm:p-10 flex flex-col justify-between">
          <div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#46533D] text-xs font-bold">
              <ShieldCheck className="w-3.5 h-3.5" /> Encrypted &amp; Role-Protected
            </span>
            <h2 className="mt-6 text-3xl font-extrabold leading-tight">
              {mode === 'register'
                ? 'Start Your Scholarship Journey Today.'
                : mode === 'forgot'
                ? 'Recover Your Account Safely.'
                : 'Welcome Back to SCHOLARAI.'}
            </h2>
            <p className="mt-3 text-sm text-[#E9E5D8]/80 leading-relaxed">
              Access personalized AI eligibility predictions, document verification screening, and ScholarBot support in one unified student portal.
            </p>
          </div>

          {import.meta.env.DEV && import.meta.env.VITE_DEMO_MODE === 'true' && (
            <div className="mt-8 pt-6 border-t border-[#E9E5D8]/15 space-y-3">
              <p className="text-xs font-bold uppercase tracking-wider text-[#E9E5D8]/70">
                Quick Demo Evaluation Accounts
              </p>
              <div className="grid grid-cols-1 gap-2">
                <button
                  type="button"
                  onClick={() => handleQuickDemo('ananya.student@scholarai.in', 'Student@123')}
                  className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[#46533D]/60 hover:bg-[#46533D] border border-[#E9E5D8]/15 transition-colors"
                >
                  <p className="text-xs font-bold">Demo Student: Ananya Nair (OBC · Karnataka)</p>
                  <p className="text-[11px] text-[#E9E5D8]/75">ananya.student@scholarai.in / Student@123</p>
                </button>
                <button
                  type="button"
                  onClick={() => handleQuickDemo('admin@scholarai.in', 'Admin@123')}
                  className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[#E9E5D8]/10 hover:bg-[#E9E5D8]/20 border border-[#E9E5D8]/15 transition-colors"
                >
                  <p className="text-xs font-bold">Demo Admin Panel Account</p>
                  <p className="text-[11px] text-[#E9E5D8]/75">admin@scholarai.in / Admin@123</p>
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Right Form Panel */}
        <div className="lg:col-span-7 p-6 sm:p-10">
          {/* Tabs */}
          <div className="flex gap-2 p-1 rounded-2xl bg-[#E9E5D8] mb-6">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); setNotice(''); }}
              className={`flex-1 py-2.5 rounded-xl text-sm font-bold transition-all ${
                mode === 'login' ? 'bg-[#183D2F] text-[#E9E5D8] shadow-sm' : 'text-[#46533D]'
              }`}
            >
              Student / Admin Login
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); setNotice(''); }}
              className={`flex-1 py-2.5 rounded-xl text-sm font-bold transition-all ${
                mode === 'register' ? 'bg-[#183D2F] text-[#E9E5D8] shadow-sm' : 'text-[#46533D]'
              }`}
            >
              Student Registration
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-semibold flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {notice && (
            <div className="mb-4 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs font-semibold flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{notice}</span>
            </div>
          )}

          {mode === 'login' && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                  <input
                    type="email"
                    required
                    value={loginData.email}
                    onChange={(e) => setLoginData({ ...loginData, email: e.target.value })}
                    placeholder="student@college.edu.in"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={loginData.password}
                    onChange={(e) => setLoginData({ ...loginData, password: e.target.value })}
                    placeholder="Enter your password"
                    className="w-full pl-10 pr-11 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-3 text-[#46533D] hover:text-[#183D2F]"
                    aria-label="Toggle password visibility"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs">
                <span className="text-[#46533D]">Role-based redirect enabled</span>
                <button
                  type="button"
                  onClick={() => { setMode('forgot'); setError(''); setNotice(''); }}
                  className="font-bold text-[#183D2F] hover:underline"
                >
                  Forgot Password?
                </button>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors shadow-md disabled:opacity-60"
              >
                {loading ? 'Signing in...' : 'Sign In to Dashboard'}
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form onSubmit={handleRegister} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Full Name</label>
                  <div className="relative">
                    <User className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                    <input
                      type="text"
                      required
                      value={regData.full_name}
                      onChange={(e) => setRegData({ ...regData, full_name: e.target.value })}
                      placeholder="Rohan Kulkarni"
                      className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Mobile Number</label>
                  <div className="relative">
                    <Phone className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                    <input
                      type="tel"
                      required
                      value={regData.mobile}
                      onChange={(e) => setRegData({ ...regData, mobile: e.target.value })}
                      placeholder="9876543210"
                      className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                    />
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Email Address</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                  <input
                    type="email"
                    required
                    value={regData.email}
                    onChange={(e) => setRegData({ ...regData, email: e.target.value })}
                    placeholder="rohan.k@example.in"
                    className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-[#183D2F] mb-1.5">State</label>
                  <div className="relative">
                    <MapPin className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                    <select
                      value={regData.state}
                      onChange={(e) => setRegData({ ...regData, state: e.target.value })}
                      className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                    >
                      {INDIAN_STATES.filter((s) => s !== 'All India').map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Student Category</label>
                  <div className="relative">
                    <Tag className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                    <select
                      value={regData.category}
                      onChange={(e) => setRegData({ ...regData, category: e.target.value })}
                      className="w-full pl-10 pr-3 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                    >
                      {STUDENT_CATEGORIES.map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Create Password</label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-[#46533D] absolute left-3.5 top-3.5" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={6}
                    value={regData.password}
                    onChange={(e) => setRegData({ ...regData, password: e.target.value })}
                    placeholder="Minimum 6 characters"
                    className="w-full pl-10 pr-11 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-3 text-[#46533D]"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors shadow-md disabled:opacity-60"
              >
                {loading ? 'Creating Account...' : 'Create Student Account'}
              </button>
            </form>
          )}

          {mode === 'forgot' && (
            <form onSubmit={handleForgotSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Registered Email</label>
                <input
                  type="email"
                  required
                  value={forgotData.email}
                  readOnly={loading || forgotData.step === 2}
                  onChange={(e) => setForgotData({ ...forgotData, email: e.target.value })}
                  placeholder="student@college.edu.in"
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                />
              </div>
              {forgotData.step === 2 && (
                <>
                  <div>
                    <label htmlFor="reset-code" className="block text-xs font-bold text-[#183D2F] mb-1.5">Code from email</label>
                    <input
                      id="reset-code"
                      autoComplete="one-time-code"
                      type="text"
                      required
                      value={forgotData.reset_token}
                      onChange={(e) => setForgotData({ ...forgotData, reset_token: e.target.value })}
                      className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                    />
                  </div>
                  <div>
                    <button type="button" disabled={loading} onClick={() => {
                      setForgotData({ ...forgotData, step: 1, reset_token: '', new_password: '' });
                      setError('');
                      setNotice('');
                    }} className="mb-3 text-sm underline">Request another code or change email</button>
                    <label className="block text-xs font-bold text-[#183D2F] mb-1.5">New Password</label>
                    <input
                      type="password"
                      required
                      minLength={6}
                      value={forgotData.new_password}
                      onChange={(e) => setForgotData({ ...forgotData, new_password: e.target.value })}
                      className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm"
                    />
                  </div>
                </>
              )}
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setMode('login')}
                  className="px-4 py-2.5 rounded-xl text-xs font-bold border border-[#46533D]/30 text-[#183D2F]"
                >
                  Back to Login
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 py-2.5 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8]"
                >
                  {forgotData.step === 1 ? 'Request Reset Code' : 'Reset Password'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>

      <p className="text-center text-xs text-[#46533D]">
        SCHOLARAI · Built responsibly for Indian students
      </p>
    </div>
  );
}
